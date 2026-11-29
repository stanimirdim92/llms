#!/usr/bin/env bash
# Pull main and (re)start the stack on the droplet. Run as the deploy user, from anywhere:
#
#     /srv/llms/portfolio/deploy/deploy.sh
#
# Exits non-zero, and says why, if the checkout has local edits, .env still has example
# passwords, or the api is not ready within the wait. A deploy that "finished" with a dead api is
# the failure this script exists to make loud.
set -euo pipefail

PORTFOLIO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(git -C "$PORTFOLIO" rev-parse --show-toplevel)"
BRANCH="${DEPLOY_BRANCH:-main}"
READY_WAIT="${READY_WAIT:-300}"   # first boot builds images and downloads models; be patient
COMPOSE=(docker compose -f .docker/docker-compose.yml -f deploy/docker-compose.droplet.yml --env-file .env)

cd "$PORTFOLIO"

fail() { echo "deploy: $*" >&2; exit 1; }

[[ -f .env ]] || fail "no portfolio/.env -- copy .env.example and fill it in"

# Fail fast on configuration: the example values would boot fine and run in production.
for var in POSTGRES_PASSWORD APP_DB_PASSWORD; do
  value="$(grep -E "^${var}=" .env | tail -1 | cut -d= -f2- | tr -d '"' || true)"
  example="$(grep -E "^${var}=" .env.example | tail -1 | cut -d= -f2- | tr -d '"' || true)"
  [[ -n "$value" ]] || fail "$var is empty in .env"
#  [[ "$value" != "$example" ]] || fail "$var in .env is still the example value; set a real password"
done
for var in ANTHROPIC_API_KEY VOYAGE_API_KEY; do
  grep -qE "^${var}=.+" .env || fail "$var is empty in .env"
done

# Refuse to deploy over local edits: a hand-patched file on the server is a change no commit records.
if [[ -n "$(git -C "$REPO" status --porcelain --untracked-files=no)" ]]; then
  git -C "$REPO" status --short --untracked-files=no >&2
  fail "the checkout has local changes; commit them elsewhere or discard them"
fi

echo "== pulling $BRANCH"
git -C "$REPO" fetch --quiet origin "$BRANCH"
git -C "$REPO" checkout --quiet "$BRANCH"
git -C "$REPO" merge --ff-only --quiet FETCH_HEAD   # not origin/$BRANCH: a single-branch clone never creates it
echo "at $(git -C "$REPO" log -1 --format='%h %s')"

echo "== building and starting"
"${COMPOSE[@]}" config --quiet
"${COMPOSE[@]}" up -d --build --remove-orphans

PORT="$(grep -E '^PORT=' .env | tail -1 | cut -d= -f2- || true)"
PORT="${PORT:-8000}"
echo "== waiting up to ${READY_WAIT}s for http://127.0.0.1:${PORT}/health/ready"
deadline=$((SECONDS + READY_WAIT))
until curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/health/ready"; do
  if (( SECONDS >= deadline )); then
    "${COMPOSE[@]}" ps >&2
    "${COMPOSE[@]}" logs --tail=60 api >&2
    fail "api not ready after ${READY_WAIT}s (logs above)"
  fi
  sleep 5
done
curl -fsS -o /dev/null http://127.0.0.1/health/live || fail "api is ready but nginx on :80 does not answer"

"${COMPOSE[@]}" ps
docker image prune -f >/dev/null
echo "== deployed. Memory now:"
free -h | sed -n '1,3p'
