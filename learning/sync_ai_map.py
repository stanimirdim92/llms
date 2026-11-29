"""Create one folder per AI Map lesson, so each can be worked through on its own.

    python3 learning/sync_ai_map.py path/to/ai-map.html

The AI Map lives in the harness repo (docs/ai-map.html) and is published as a
claude.ai artifact. This script reads its STAGES and R arrays and writes:

    learning/README.md                         index of every lesson, regenerated each run
    learning/<stage>/README.md                 the stage's goal, project and exit check
    learning/<stage>/<id>-<slug>/README.md     one lesson: link, summary, notes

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


def stage_block(stage: dict, lessons: list[tuple[dict, str]]) -> str:
    lines = [f"# {stage_label(stage)}", "", stage["goal"], ""]
    lines += ["## Build", "", stage["project"], "", "## Move on when", "", stage["check"], ""]
    for role in ("core", "alt", "opt"):
        rows = [(x, rel) for x, rel in lessons if x["r"] == role]
        if rows:
            lines += [f"## {ROLE_LABEL[role]}", ""]
            lines += [f"- [{x['t']}]({rel}/README.md) · {fmt_hours(x.get('h'))}" for x, rel in rows]
            lines.append("")
    lines.append("_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours: put the stage project here or in its own folder._")
    return "\n".join(lines)


def find_existing(root: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for readme in root.rglob("README.md"):
        m = re.match(r"^([A-Z]+[0-9]+[a-z]?)-", readme.parent.name)
        if m:
            found[m.group(1)] = readme.parent
    return found


def git_mv(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["git", "mv", str(src), str(dst)], check=True, capture_output=True, cwd=HERE)
    except (subprocess.CalledProcessError, FileNotFoundError):
        src.rename(dst)


def main(map_path: str) -> int:
    html = Path(map_path).read_text(encoding="utf-8")
    stages = {s["n"]: s for s in read_array(html, "STAGES")}
    items = read_array(html, "R")
    by_id = {x["id"]: x for x in items}
    lessons = [x for x in items if x.get("s") in stages and x["r"] in LESSON_ROLES]
    lesson_ids = {x["id"] for x in lessons}

    existing = find_existing(HERE)
    placed: dict[str, Path] = {}
    moved, created = [], []

    # parents first, so children can be nested inside them
    def depth(x: dict) -> int:
        return 1 if x.get("parent") in lesson_ids else 0

    for x in sorted(lessons, key=depth):
        parent = by_id.get(x.get("parent")) if x.get("parent") in lesson_ids else None
        base = placed[parent["id"]] if parent else HERE / STAGE_DIR[x["s"]]
        target = base / f"{x['id']}-{slug(x['t'])}"
        old = existing.get(x["id"])
        if old and old.resolve() != target.resolve():
            git_mv(old, target)
            moved.append(f"{x['id']}: {old.relative_to(HERE)} -> {target.relative_to(HERE)}")
        elif not old:
            created.append(x["id"])
        placed[x["id"]] = target
        write_block(target / "README.md", lesson_block(x, parent, stages[x["s"]]), LESSON_TAIL)

    index = ["# Learning", "", "One folder per lesson on the [AI Map](https://claude.ai/artifact/5KRkq84PEj5zvbtbBnqmzj).",
             "Open a lesson's folder, follow the link, and keep your notes and code there.", "",
             "Re-run after the map changes: `python3 learning/sync_ai_map.py ../harness/docs/ai-map.html`.",
             "It rewrites only the generated part of each README, so your notes stay.", ""]
    for n, stage in stages.items():
        mine = [x for x in lessons if x["s"] == n]
        rows = []
        for x in mine:
            rel = placed[x["id"]].relative_to(HERE / STAGE_DIR[n]).as_posix()
            rows.append((x, rel))
        write_block(HERE / STAGE_DIR[n] / "README.md", stage_block(stage, rows), "\n")
        core_h = sum(x.get("h") or 0 for x in mine if x["r"] == "core")
        index += [f"## [{stage_label(stage)}]({STAGE_DIR[n]}/README.md)", "",
                  f"{len(mine)} lessons, ~{core_h:g} h of core material.", ""]
        for x, rel in rows:
            mark = {"core": "core", "alt": "alt", "opt": "opt"}[x["r"]]
            indent = "  " if by_id.get(x.get("parent"), {}).get("id") in lesson_ids else ""
            index.append(f"{indent}- [{x['t']}]({STAGE_DIR[n]}/{rel}/README.md) · {mark} · {fmt_hours(x.get('h'))}")
        index.append("")
    write_block(HERE / "README.md", "\n".join(index), "\n")

    gone = sorted(set(existing) - lesson_ids)
    print(f"{len(lessons)} lessons: {len(created)} new, {len(moved)} moved.")
    for line in moved:
        print("  moved", line)
    for i in gone:
        print(f"  no longer a lesson on the map, left in place: {existing[i].relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
