# Plan: Ask Karpathy

Upload documents, ask questions, get answers with sources. The first document is a talk transcript.
The code is written by hand, one step at a time.

Work only on the step marked **now**. A step is finished when its "Done when" is true and you can
explain it in your own words.

| Step | What | Status |
|---|---|---|
| 0 | Clean start: `/health` works | **now** |
| 1 | `chat.py` in the terminal | |
| 2 | Chat through FastAPI, saved | |
| 3 | Upload, 20 questions, chunking | |
| 4 | Embeddings and search | |
| 5 | Answers with sources | |
| 6 | Queue and worker | |
| 7 | API keys and rate limit | |
| 8 | Answer eval, tests, CI | |
| 9 | Live on the droplet | |

## Step 0: clean start

- [ ] `app/api/main.py` includes only the health router. Remove the `ask`, `documents` and `keys` routers.
- [ ] Put `app/api/routers/ask.py` and `app/rate_limit.py` aside. They come from the old project.
- [ ] Set `REDIS_PORT` in `.env` if port 6379 is taken on your machine.
- [ ] Try the blocking test: `/slow` with `async def` and `time.sleep(5)`, then with plain `def`.

**Done when:** `uv run fastapi dev app/api/main.py` starts and `/health/live` answers.

## Step 1: `chat.py`

- [ ] Read a question in a loop until `exit`.
- [ ] Send it to `claude-haiku-5-5` and print the answer.
- [ ] Print the input tokens after each answer.
- [ ] Take the text from the block with `type == "text"`. The first block can be thinking.

**Done when:** it knows your name three messages later, forgets it after a restart, and you can say
why the input tokens grow.

## Step 2: chat through FastAPI

- [ ] Decide where chats are stored (see "Open decisions" in `MEMORY.md`).
- [ ] An endpoint that takes a message and returns the answer.
- [ ] The conversation survives a restart.
- [ ] `api` runs in Docker Compose.

**Done when:** you restart the API and the chat still knows your name.

## Step 3: upload, questions, chunking

- [ ] Upload a text file and store it.
- [ ] Write 20 questions by hand. For each one, mark where in the text the answer is.
- [ ] Do this before any chunking, so the questions do not depend on it.
- [ ] Write two ways to cut the text, for example by fixed size and by paragraph.

**Done when:** you have 20 questions with marked answers and two sets of chunks.

## Step 4: embeddings and search

- [ ] Choose the embedding model: Voyage AI or a local one. Anthropic has none.
- [ ] Search with NumPy first, to see what a vector search does.
- [ ] Measure recall@5 for each way of cutting. Change only the chunking, and compare at the same
      total number of tokens.
- [ ] Move the search to Qdrant and check that the results match.
- [ ] Add a reranker: 20 candidates in, 5 out. Measure recall@20 before it, and recall@5 with and
      without it.

**Done when:** you can say which chunk size you use and show the number behind it.

## Step 5: answers with sources

- [ ] Send the best chunks to Claude and ask for an answer from them only.
- [ ] Show the source of each claim.
- [ ] Answer "I don't know" when the text does not have it.

**Done when:** a question outside the documents gets "I don't know".

## Step 6: queue and worker

- [ ] Write a small queue with `LPUSH` and `BLMOVE`, to see how it works. Then delete it.
- [ ] Use RQ. First check that it supports Python 3.14 and the installed `redis` version.
- [ ] Put the `worker` service back in the Dockerfile and in Compose.
- [ ] Change `redis/redis.conf`: today it may drop keys and keeps nothing after a restart.

**Done when:** upload returns at once, and a worker killed halfway does not lose the document.

## Step 7: API keys and rate limit

- [ ] API keys, stored as hashes.
- [ ] Your own limiter with `INCR` and `EXPIRE`, about 10 lines. Find where it breaks.
- [ ] Replace it with the `limits` library. Give Redis calls a short timeout: with a frozen Redis the
      old `rate_limit.py` held each request for 5 seconds.

**Done when:** the 11th request of 10 gets a 429, and you can explain what happens when Redis is down.

## Step 8: answer eval, tests, CI

- [ ] Score the answers to the 20 questions, not only the search.
- [ ] Tests for the parts that broke along the way.
- [ ] CI runs them on every push.

**Done when:** a bad change to the prompt or the chunking makes CI fail.

## Step 9: live

- [ ] A domain and HTTPS.
- [ ] Deploy to the droplet.
- [ ] README: what it does, the measured numbers and what is missing.

**Done when:** it works from your phone.

## Later

A mini GPT in its own repository.
