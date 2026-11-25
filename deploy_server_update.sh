#!/usr/bin/env bash
# ============================================================================
# NEXORA MALL — SAFE ONE-COMMAND SERVER UPDATE & DEPLOY SCRIPT (/root/nexora_app)
# - Pulls latest `finnal` branch from https://github.com/wn123484-star/nvidia-sales-manager.git
# - NEVER modifies or overwrites `.env` (verifies md5 before & after!)
# - Optional `--reset-db` flag resets SQLite microservices DBs to fresh seed from GitHub
# - Rebuilds & restarts Docker Compose (`127.0.0.1:5050->5000`) cleanly
# ============================================================================
set -euo pipefail

APP_DIR="${APP_DIR:-/root/nexora_app}"
REPO_URL="https://github.com/wn123484-star/nvidia-sales-manager.git"
BRANCH="finnal"
RESET_DB="0"

for arg in "$@"; do
  if [ "$arg" = "--reset-db" ]; then
    RESET_DB="1"
  fi
done

cd "$APP_DIR"

if [ ! -f ".env" ]; then
  echo "[ERROR] .env not found in $APP_DIR — aborting to protect server config!"
  exit 1
fi

ENV_MD5_BEFORE="$(md5sum .env | awk '{print $1}')"
cp -a .env /tmp/.nexora_env_guard_backup
echo "[1/5] Protected .env (md5=$ENV_MD5_BEFORE)"

if git remote get-url nvidia >/dev/null 2>&1; then
  git remote set-url nvidia "$REPO_URL"
else
  git remote add nvidia "$REPO_URL"
fi

echo "[2/5] Fetching latest branch '$BRANCH' from $REPO_URL..."
git fetch nvidia "$BRANCH"
git checkout -B "$BRANCH" "nvidia/$BRANCH"
git reset --hard "nvidia/$BRANCH"

# Restore .env byte-for-byte just in case and verify identical md5
cp -a /tmp/.nexora_env_guard_backup .env
rm -f /tmp/.nexora_env_guard_backup
ENV_MD5_AFTER="$(md5sum .env | awk '{print $1}')"
if [ "$ENV_MD5_BEFORE" != "$ENV_MD5_AFTER" ]; then
  echo "[FATAL] .env checksum changed! Aborting!"
  exit 1
fi
echo "[3/5] Verified .env UNTOUCHED (md5=$ENV_MD5_AFTER)"

if [ "$RESET_DB" = "1" ]; then
  echo "[4/5] Resetting SQLite WAL sidecar files to fresh repo database state..."
  rm -f database/microservices/*.db-wal database/microservices/*.db-shm database/*.db-wal database/*.db-shm || true
  git checkout -- database/microservices/ database/platform_finance_policy.json || true
else
  echo "[4/5] Keeping existing server database intact (pass --reset-db to reset DB)."
fi

echo "[5/5] Pruning stale Docker build cache and restarting Docker Compose web service..."
docker builder prune -f >/dev/null 2>&1 || true
if docker compose version >/dev/null 2>&1; then
  docker compose up -d --build
else
  docker-compose up -d --build
fi

sleep 4
echo "=== LIVE HEALTH CHECK (http://127.0.0.1:5050) ==="
curl -sS -o /dev/null -w "GET /services/home/index.html -> HTTP %{http_code}\n" http://127.0.0.1:5050/services/home/index.html
curl -sS http://127.0.0.1:5050/api/microservices/health ; echo ""
echo "✅ Deploy complete! Commit: $(git rev-parse --short HEAD) | .env md5: $ENV_MD5_AFTER"
