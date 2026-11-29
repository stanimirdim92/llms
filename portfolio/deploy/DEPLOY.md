# Deploying to a droplet

How this stack runs on a single Ubuntu VM: built and tested for a DigitalOcean droplet with
8 GB RAM, Ubuntu 26.04, Docker and git. Code moves one way, through GitHub; the server never
edits code.

```
laptop / Claude Code  --push-->  GitHub (llms, main)  --deploy.sh pulls-->  droplet
```

## What is in this folder

| File | Run | Does |
|---|---|---|
| `bootstrap.sh` | once, as root | swap, ufw (22/80/443), security updates, a `deploy` user, `/srv/llms` |
| `deploy.sh` | every deploy, as `deploy` | checks `.env`, pulls `main`, rebuilds, waits for `/health/ready`, checks nginx |
| `docker-compose.droplet.yml` | used by `deploy.sh` | keeps nginx and Streamlit on loopback until there is HTTPS |
| `eval-weekly.sh` | weekly by cron, as `deploy` | live golden-set eval with judges, logged to `~/eval-logs/` |

## First deploy

1. **Bootstrap.** As root on the droplet: `sudo bash bootstrap.sh`. It prints the next three
   steps: a read-only deploy key for the `llms` repo, the clone into `/srv/llms`, and `.env`.
2. **`.env`.** `cp .env.example .env` in `/srv/llms/portfolio`, then fill in
   `ANTHROPIC_API_KEY` and `VOYAGE_API_KEY` and **change `POSTGRES_PASSWORD` and
   `APP_DB_PASSWORD`**: `deploy.sh` refuses to run with the example values. `.env` stays on the
   server only. Keep `QDRANT_HOST_PORT`, `DB_PORT` and `PORT` at their defaults unless you have a
   reason: the weekly eval runs on the host and expects them there.
3. **Size it for 8 GB.** Add these to `.env` (see the comments in `.env.example` for what each
   does). Ingestion runs Docling in three containers, and this keeps them from peaking together:

   ```
   GUNICORN_WORKERS=2
   WORKER_CONCURRENCY=1
   DOCLING_NUM_THREADS=2
   ```

4. **Deploy.** As `deploy`: `/srv/llms/portfolio/deploy/deploy.sh`. The first run builds every
   image and downloads models, so it takes a while. It prints `free -h` at the end.
5. **Create a tenant and an API key**, as the README's Quickstart describes, from
   `/srv/llms/portfolio` on the droplet.

Nothing is public yet. nginx serves plain HTTP, so until there is HTTPS it listens on the
droplet's loopback only, and so does Streamlit. Open both from your laptop through one SSH tunnel:

```bash
ssh -N -L 8080:127.0.0.1:80 -L 8501:127.0.0.1:8501 deploy@<droplet-ip>
# API:       http://localhost:8080/health/ready  (and every other route, with your key)
# Streamlit: http://localhost:8501
```

PyCharm can hold the same tunnel open: an SSH configuration for `deploy@<droplet-ip>` with
two local port forwardings, 8080 to 127.0.0.1:80 and 8501 to 127.0.0.1:8501.

## Every later deploy

Push to `main` from your laptop, then on the droplet:

```bash
/srv/llms/portfolio/deploy/deploy.sh
```

It stops, and says why, if the checkout has local edits, if `.env` is missing a key or still has
an example password, or if the api is not ready within 5 minutes (`READY_WAIT=600` to wait
longer). On that last failure it prints the api's recent logs.

## Weekly eval

CI gates every push with **recorded** provider calls, so it catches code that breaks retrieval but
never a change on the provider's side: a model update, a reranker or embedding change. The weekly
live run is what catches those. It costs real API calls (the judges), which is why it is weekly.

Once, as `deploy` on the droplet, install uv and seed the eval corpus into the running stack. It
goes into a separate eval tenant, never a real one:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
cd /srv/llms/portfolio
uv sync --locked --extra dev --extra eval
uv run python scripts/fetch_eval_corpus.py
uv run python scripts/seed_eval_corpus.py
```

Then add the cron line (`crontab -e`):

```
17 3 * * 1  /srv/llms/portfolio/deploy/eval-weekly.sh
```

Read the result in `~/eval-logs/latest.log`. A failed gate exits non-zero; it means "compare
against the baseline and look", since a live run drifts a little from the recorded one.

## Not done yet

- **TLS, then going public.** nginx serves HTTP only, and `.docker/nginx/conf.d/default.conf`
  describes the steps for HTTPS once there is a domain pointing at the droplet. Only after that,
  set `NGINX_BIND=0.0.0.0` in `.env` and redeploy to make the API public. Setting it earlier
  sends every API key across the internet in clear text.
- **Streamlit behind nginx.** It stays on loopback until nginx proxies it, with WebSocket support.
- **Capacity.** The project's scale target is 8 vCPU / 16 GB (`docs/MEMORY.md`). This droplet is
  half that, so it is for demos and evals, not that target. Watch `docker stats` during the first
  large ingest.
- **Automatic deploys.** Deploys are manual. A GitHub Actions job that runs `deploy.sh` over SSH
  on a push to `main` is the next step once manual deploys are routine.
