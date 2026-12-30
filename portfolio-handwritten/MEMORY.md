# Memory

What was decided and why. The steps are in `PLAN.md`. This repository is public: no keys, no server
address and no private documents in it.

## How we work

- The owner writes the code. Claude gives the task, hints and a review, and does not write the solution.
- One step at a time.
- `../portfolio` is the old project. Read it for ideas; do not copy files from it.
- No code from work projects. This repository is public.
- Every step ends with breaking it on purpose, not only with the working case.

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-29 | Qdrant for vectors | A real vector database, and the owner will use it again. |
| 2026-12-30 | The project is "Ask a Site", not a chat over uploaded files | The owner has already built Docker, Redis, a queue and a crawler. The new part is search quality, fresh data, several customers and failures. |
| 2026-12-30 | First site: the Qdrant documentation | 367 pages; its `robots.txt` says `ai-input=yes`; the owner is learning Qdrant anyway. |
| 2026-12-30 | Plain HTTP for the pages, no browser | The owner has done Chromium before. |
| 2026-12-29 | No Postgres | One service less. Storage is still open, see below. |
| 2026-12-29 | No LangChain or LangSmith; call the Anthropic SDK | To see what each part does. |
| 2026-12-29 | No Docling | The source is web pages, not PDF. |
| 2026-12-29 | No `procrastinate` | It works only with Postgres. |
| 2026-12-29 | RQ for the queue, at step 3 | It uses Redis, is small, and there is only one kind of job. Celery is too much for that. |
| 2026-12-29 | Chunk size is measured, not guessed | 1000 with 200 overlap is only a common default. |
| 2026-12-29 | Python 3.14.4 or newer, with uv | |
| 2026-12-29 | Only nginx (80, 443) is published; the other ports stay on 127.0.0.1 | Docker opens published ports past `ufw`. The DigitalOcean firewall lets in only the owner. |

## Open decisions

- **Storage for chats, pages and keys (step 1).** Suggested: SQLite with `sqlmodel`, already in
  `pyproject.toml`. Several workers write at once from step 3; if they block each other, go back to
  Postgres.
- **Embedding model (step 4).** Voyage AI or a local model.

## Models

| Use | Model |
|---|---|
| Steps 0 and 1, while building | `claude-haiku-5-5` |
| Answers | `claude-sonnet-5-6` |
| Judging answers | `claude-opus-5-6` |

- IDs use a hyphen: `claude-sonnet-5-6`, not `5.6`.
- They accept only the default `temperature`.
- Thinking cannot be turned off on Sonnet 5.6 and Opus 5.6. Use `effort` to control it.

## Good to know

- `--env-file` goes before `up`:
  `docker compose -f .docker/docker-compose.yml --env-file .env up -d qdrant redis`
- `.env` wins over the defaults in `app/config.py`.
- Keep the major and minor version of the Qdrant image and of `qdrant-client` the same.
- Slow plain code inside `async def` stops every other request. Use `def` for it.
- A reranker only reorders. It cannot bring back a chunk that the search did not find.
- When cutting text, check that nothing is lost. The old project dropped 15 paragraphs that shared a
  chunk with a table.

## State on 2026-12-30

- `api` starts. `/health/live` works, and `POST /v1/ask` repeats the question back; it does not call Claude yet.
- `app/config.py`, `app/logs.py`, `app/rate_limit.py` and most of `app/api/` are copies from the old project.
- Compose has `qdrant`, `redis`, `api` and `nginx`. There is no worker yet.
- `README.md` is empty.
