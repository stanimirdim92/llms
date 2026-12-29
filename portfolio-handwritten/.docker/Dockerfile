# syntax=docker/dockerfile:1

# Two images from one build: `--target api` and `--target worker`.
FROM python:3.14-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=0

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libssl-dev \
    libffi-dev \
    pkg-config \
    rustc \
    cargo \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-install-project --locked

FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app \
    && useradd --system --gid app --create-home --home-dir /home/appuser appuser

ENV HOME=/home/appuser

ENV XDG_CACHE_HOME=/home/appuser/.cache \
    HF_HOME=/home/appuser/.cache/huggingface \
    TORCH_HOME=/home/appuser/.cache/torch
# Keep .cache empty: api and worker mount one volume here, and files inside make their start race.
RUN mkdir -p /home/appuser/.cache && chown -R appuser:app /home/appuser/.cache

WORKDIR /app
COPY --from=builder --chown=appuser:app /opt/venv /opt/venv
COPY --chown=appuser:app app ./app

USER appuser

FROM runtime AS api
USER appuser
EXPOSE 8000
# /health/ready checks the services the api depends on, so it is not a static answer.
HEALTHCHECK --interval=30s --timeout=16s --start-period=40s --retries=3 \
    CMD curl --fail-with-body --silent --show-error \
        --max-time 15 \
        "http://127.0.0.1:${PORT:-8000}/health/ready" || exit 1

CMD ["bash", "-c", "exec gunicorn app.api.main:app \
    --workers ${GUNICORN_WORKERS:-2} \
    --worker-class uvicorn_worker.UvicornWorker \
    --bind 0.0.0.0:${PORT:-8000} \
    --timeout ${GUNICORN_TIMEOUT:-120} \
    --graceful-timeout ${GUNICORN_GRACEFUL_TIMEOUT:-630} \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 100 \
    --preload"]

FROM runtime AS worker
USER appuser
# Point at tasks.app: importing tasks.py registers the task.
CMD ["bash", "-c", "procrastinate --app=app.worker.tasks.app worker \
    --concurrency ${WORKER_CONCURRENCY:-2} \
    --queues ingest"]
