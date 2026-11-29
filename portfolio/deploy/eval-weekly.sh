#!/usr/bin/env bash
# Run the golden set against the live stack, with the LLM judges, and keep the result.
# Meant for cron on the droplet (see deploy/DEPLOY.md), as the deploy user:
#
#     17 3 * * 1  /srv/llms/portfolio/deploy/eval-weekly.sh
#
# Why weekly and live, when CI already gates every push: CI replays recorded provider calls, so it
# catches a code change that breaks retrieval but can never see a provider-side change -- a model
# update, a reranker drift, a Voyage embedding change. Only a live run sees those. It costs real
# API calls (one judge call per factual or aggregate question), hence weekly, not nightly.
#
# Uses the eval tenant (app/eval/golden.py seed_tenant_id), so it never reads a real tenant's data.
# Needs the eval corpus seeded once into this stack: see DEPLOY.md.
set -euo pipefail

PORTFOLIO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${EVAL_LOG_DIR:-$HOME/eval-logs}"
export PATH="$HOME/.local/bin:$PATH"   # cron's PATH has no uv

mkdir -p "$LOG_DIR"
log="$LOG_DIR/$(date +%F).log"
cd "$PORTFOLIO"

# Not under `set -e`: a failed gate must still leave its log and the latest.log link behind.
set +e
{
  echo "eval at $(git log -1 --format='%h %s') on $(date -Is)"
  # Host-side run from portfolio/, so app/config.py reads this .env and reaches Postgres and Qdrant
  # on the loopback ports the stack publishes (localhost:DB_PORT, localhost:6333).
  uv sync --locked --extra dev --extra eval --quiet &&
  # --gate compares to the committed baseline. A live run drifts a little from the recorded one,
  # so a failure here means "look at it", not "something is certainly broken".
  uv run python scripts/run_eval.py --judges --gate
} >"$log" 2>&1
status=$?
set -e

ln -sf "$log" "$LOG_DIR/latest.log"
find "$LOG_DIR" -name '*.log' -mtime +120 -delete
exit $status
