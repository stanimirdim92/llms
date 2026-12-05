"""Create one folder per AI Map lesson, so each can be worked through on its own.

    python3 learning/sync_ai_map.py path/to/ai-map.html

The AI Map lives in the harness repo (docs/ai-map.html) and is published as a
claude.ai artifact. This script reads its STAGES and R arrays and writes:

    learning/README.md                         index of every lesson, regenerated each run
    learning/<stage>/README.md                 the stage's goal, project and exit check
    learning/<stage>/core/NN-<name>/README.md  one lesson: link, summary, notes
                                               (also optional/ and alternatives/)

Only the block between the ai-map markers in a README is rewritten. Everything
below it is yours and survives every run, so notes and code in a lesson folder
are never lost. A lesson that moves to another stage on the map is moved with
`git mv`, keeping its history; a lesson removed from the map is reported, not
deleted.

Standard library only, so it runs anywhere Python 3.10+ is installed.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = "<!-- ai-map:start -->"
END = "<!-- ai-map:end -->"
# Roles that are lessons. "ref" (keep open as reference), "skip", "blog" and
# "cert" entries are links to look things up in, not something you work through.
LESSON_ROLES = {"core", "alt", "opt"}
ROLE_LABEL = {
    "core": "Core: do this",
    "alt": "Alternative: same ground as a core item, pick at most one",
    "opt": "Optional depth",
    "skip": "Not on this track",
}
STAGE_DIR = {
    0: "00-orientation",
    1: "01-python-and-math",
    2: "02-build-with-llm-apis",
    3: "03-ml-foundations",
    4: "04-deep-learning",
    5: "05-transformers-and-llm-internals",
    6: "06-fine-tuning-and-alignment",
    7: "07-rag",
    8: "08-agents",
    9: "09-production",
    "A": "A-using-coding-agents",
    "B": "B-software-engineering",
    "C": "C-shaping-the-build",
    "D": "D-leading-ai",
}


def js_literal_to_json(src: str) -> str:
    """Turn the map's JS array literal into JSON.

    The map is hand-written JS: bare keys, /* comments */ and trailing commas.
    A regex over the whole text would also rewrite `word:` inside summaries, so
    this walks the text and only touches what is outside string literals.
    """
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch == '"':
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i : j + 1])
            i = j + 1
        elif src.startswith("/*", i):
            i = src.index("*/", i) + 2
        elif ch.isalpha() or ch == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            k = j
            while k < n and src[k] in " \t\n":
                k += 1
            is_key = k < n and src[k] == ":" and word not in ("true", "false", "null")
            out.append(json.dumps(word) if is_key else word)
            i = j
        elif ch == ",":
            k = i + 1
            while k < n and (src[k] in " \t\n" or src.startswith("/*", k)):
                k = src.index("*/", k) + 2 if src.startswith("/*", k) else k + 1
            if k < n and src[k] in "]}":
                i += 1  # trailing comma
                continue
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def read_array(html: str, name: str) -> list[dict]:
    start = html.index(f"const {name}=[") + len(f"const {name}=")
    end = html.index("\n];", start) + 2
    return json.loads(js_literal_to_json(html[start:end]))


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60].rstrip("-")


def fmt_hours(h) -> str:
    if h is None:
        return "not stated"
    return f"~{h:g} h" if h < 1 or h != int(h) else f"~{int(h)} h"


def role_line(item: dict) -> str:
    full = ROLE_LABEL.get(item["r"], item["r"])
    builder = item.get("b", item["r"])
    if builder == item["r"]:
        return full
    return f"{full} (Full track) · {ROLE_LABEL.get(builder, builder)} (Builder track)"


def write_block(path: Path, block: str, tail: str) -> None:
    """Replace the generated block, keep whatever follows it."""
    generated = f"{START}\n{block.rstrip()}\n{END}\n"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if START in text and END in text:
            before, rest = text.split(START, 1)
            after = rest.split(END, 1)[1]
            new = before + generated + ("\n" + after.lstrip("\n") if after.strip() else "")
        else:  # a README written by hand: keep it all, put the map block on top
            new = generated + "\n" + text
    else:
        new = generated + tail
    if not path.exists() or path.read_text(encoding="utf-8") != new:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")


def lesson_block(item: dict, parent: dict | None, stage: dict) -> str:
    lines = [f"# {item['t']}", ""]
    lines.append(f"**[Open the {item.get('ty', 'resource').lower()}]({item['u']})**")
    lines.append("")
    lines.append(f"- **By:** {item.get('p', 'unknown')}")
    lines.append(f"- **Stage:** {stage_label(stage)}")
    if parent:
        lines.append(f"- **Part of:** {parent['t']} (`{parent['id']}`)")
    lines.append(f"- **Role:** {role_line(item)}")
    lines.append(f"- **Time:** {fmt_hours(item.get('h'))} · **Cost:** {item.get('c', 'not stated')}")
    lines.append(f"- **Map id:** `{item['id']}`")
    lines.append("")
    if item.get("sum"):
        lines += ["## What it covers", "", item["sum"], ""]
    if item.get("note"):
        lines += ["## Why it's on the map", "", item["note"], ""]
    if item.get("links"):
        lines += ["## Also", ""] + [f"- [{t}]({u})" for t, u in item["links"]] + [""]
    lines.append("_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours and survives a re-run._")
    return "\n".join(lines)


LESSON_TAIL = """
## Status

- [ ] Started
- [ ] Finished

## Notes

"""


def stage_label(stage: dict) -> str:
    n = stage["n"]
    return f"Track {n}: {stage['title']}" if stage.get("side") else f"Stage {n}: {stage['title']}"


def stage_block(stage: dict, lessons: list[tuple[dict, str]], targets: dict, lesson_ids: set) -> str:
    lines = [f"# {stage_label(stage)}", "", stage["goal"], ""]
    lines += ["## Build", "", stage["project"], "", "## Move on when", "", stage["check"], ""]
    for role in ROLE_ORDER:
        rows = [(x, rel) for x, rel in lessons if x["r"] == role and x.get("parent") not in lesson_ids]
        if not rows:
            continue
        lines += [f"## {ROLE_LABEL[role]} (`{ROLE_DIR[role]}/`)", ""]
        for x, rel in rows:
            lines.append(f"- {MARK[status_of(targets[x['id']])]}[{x['t']}]({rel}/README.md) · {fmt_hours(x.get('h'))}")
            for k, krel in lessons:
                if k.get("parent") == x["id"]:
                    tag = "" if k["r"] == role else f" · {k['r']}"
                    lines.append(f"  - {MARK[status_of(targets[k['id']])]}[{k['t']}]({krel}/README.md) · {fmt_hours(k.get('h'))}{tag}")
        lines.append("")
    lines.append("_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours: put the stage project here or in its own folder._")
    return "\n".join(lines)


ROLE_DIR = {"core": "core", "opt": "optional", "alt": "alternatives"}
ROLE_ORDER = ("core", "opt", "alt")
STOP = {"a", "an", "the", "and", "of", "for", "to", "with", "in", "on", "by", "your"}


def short_slug(title: str) -> str:
    """A short folder name: "1 · Supervised ML: Regression and ..." -> "supervised-ml-regression"."""
    t = re.sub(r"^\d+\s*·\s*", "", title)
    t = re.sub(r"\(.*?\)", "", t).split(":")[0] if len(t.split(":")[0]) > 12 else re.sub(r"\(.*?\)", "", t)
    words = [w for w in slug(t).split("-") if w and w not in STOP]
    out = ""
    for w in words:
        if len(out) + len(w) + 1 > 32:
            break
        out = f"{out}-{w}" if out else w
    return out or slug(title)[:32]


MAP_ID = re.compile(r"\*\*Map id:\*\* `([A-Za-z0-9]+)`")


def find_existing(root: Path) -> dict[str, Path]:
    """Lesson id -> folder, read from the "Map id" line of each README (folder names may change)."""
    found: dict[str, Path] = {}
    for readme in root.rglob("README.md"):
        m = MAP_ID.search(readme.read_text(encoding="utf-8"))
        if m:
            found[m.group(1)] = readme.parent
    return found


def status_of(folder: Path) -> str:
    """"done", "doing" or "" from the Status checkboxes in a lesson README."""
    readme = folder / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.exists() else ""
    if re.search(r"^- \[[xX]\] Finished", text, re.M):
        return "done"
    if re.search(r"^- \[[xX]\] Started", text, re.M):
        return "doing"
    return ""


MARK = {"done": "✅ ", "doing": "▶️ ", "": ""}


def git_mv(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["git", "mv", str(src), str(dst)], check=True, capture_output=True, cwd=HERE)
    except (subprocess.CalledProcessError, FileNotFoundError):
        src.rename(dst)


def prune_empty(root: Path) -> None:
    for d in sorted((p for p in root.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
        if not any(d.iterdir()):
            d.rmdir()


def plan(lessons: list[dict], lesson_ids: set[str]) -> dict[str, Path]:
    """Where each lesson goes: <stage>/<core|optional|alternatives>/NN-name, children inside their parent."""
    targets: dict[str, Path] = {}
    top = [x for x in lessons if x.get("parent") not in lesson_ids]
    for n, d in STAGE_DIR.items():
        for role in ROLE_ORDER:
            rows = [x for x in top if x["s"] == n and x["r"] == role]
            for i, x in enumerate(rows, 1):
                targets[x["id"]] = HERE / d / ROLE_DIR[role] / f"{i:02d}-{short_slug(x['t'])}"
    for x in top:
        kids = [k for k in lessons if k.get("parent") == x["id"]]
        for i, k in enumerate(kids, 1):
            targets[k["id"]] = targets[x["id"]] / f"{i:02d}-{short_slug(k['t'])}"
    return targets


def main(map_path: str) -> int:
    html = Path(map_path).read_text(encoding="utf-8")
    stages = {s["n"]: s for s in read_array(html, "STAGES")}
    items = read_array(html, "R")
    by_id = {x["id"]: x for x in items}
    lessons = [x for x in items if x.get("s") in stages and x["r"] in LESSON_ROLES]
    lesson_ids = {x["id"] for x in lessons}
    targets = plan(lessons, lesson_ids)

    moved, created = [], []
    first = set(find_existing(HERE))
    # parents first: moving a parent carries its children along, so look again after each move
    for x in sorted(lessons, key=lambda x: x.get("parent") in lesson_ids):
        old, target = find_existing(HERE).get(x["id"]), targets[x["id"]]
        if old and old.resolve() != target.resolve():
            if target.exists():
                raise SystemExit(f"{target} already exists; move it aside and run again")
            git_mv(old, target)
            moved.append(f"{x['id']}: {old.relative_to(HERE)} -> {target.relative_to(HERE)}")
        elif not old:
            created.append(x["id"])
    for x in lessons:
        parent = by_id.get(x.get("parent")) if x.get("parent") in lesson_ids else None
        write_block(targets[x["id"]] / "README.md", lesson_block(x, parent, stages[x["s"]]), LESSON_TAIL)
    prune_empty(HERE)

    index = ["# Learning", "", "One folder per lesson on the [AI Map](https://claude.ai/artifact/5KRkq84PEj5zvbtbBnqmzj).",
             "Each stage has `core/` (do these, in order), `optional/` (extra depth) and `alternatives/`",
             "(same ground as a core lesson, pick at most one). Folders are numbered in route order.", "",
             "✅ finished · ▶️ started, read from the Status checkboxes in each lesson's README.", "",
             "Re-run after the map changes: `python3 learning/sync_ai_map.py ../harness/docs/ai-map.html`.",
             "It rewrites only the generated part of each README, so your notes stay.", ""]
    doing = [x for x in lessons if status_of(targets[x["id"]]) == "doing"]
    if doing:
        index += ["## In progress", ""]
        index += [f"- [{x['t']}]({targets[x['id']].relative_to(HERE).as_posix()}/README.md)" for x in doing]
        index.append("")
    for n, stage in stages.items():
        d = HERE / STAGE_DIR[n]
        mine = [x for x in lessons if x["s"] == n]
        rows = [(x, targets[x["id"]].relative_to(d).as_posix()) for x in mine]
        write_block(d / "README.md", stage_block(stage, rows, targets, lesson_ids), "\n")
        core_h = sum(x.get("h") or 0 for x in mine if x["r"] == "core" and x.get("parent") not in lesson_ids)
        done = sum(status_of(targets[x["id"]]) == "done" for x in mine)
        index += [f"## [{stage_label(stage)}]({STAGE_DIR[n]}/README.md)", "",
                  f"{len(mine)} lessons ({done} done), ~{core_h:g} h of core material.", ""]
    write_block(HERE / "README.md", "\n".join(index), "\n")

    gone = sorted(first - lesson_ids)
    print(f"{len(lessons)} lessons: {len(created)} new, {len(moved)} moved.")
    for line in moved:
        print("  moved", line)
    now = find_existing(HERE)
    for i in gone:
        print(f"  no longer a lesson on the map, left in place: {now[i].relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
