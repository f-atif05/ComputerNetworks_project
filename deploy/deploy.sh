#!/usr/bin/env bash
# Run from the laptop (Git Bash or WSL), in the repo root:
#   bash deploy/deploy.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VM1_USER="${VM1_USER:-ubuntu}"
VM2_USER="${VM2_USER:-ubuntu}"
VM1_IP="${VM1_IP:-192.168.46.10}"
VM2_IP="${VM2_IP:-192.168.46.20}"
REMOTE_APP="${REMOTE_APP:-/opt/silentbox}"
WEB_ROOT="${WEB_ROOT:-/var/www/app}"

echo "==> npm run build"
cd "$ROOT/frontend"
npm run build

echo "==> copy dist/ to VM1 ${VM1_USER}@${VM1_IP}:${WEB_ROOT}"
ssh "${VM1_USER}@${VM1_IP}" "sudo mkdir -p '${WEB_ROOT}' && sudo chown -R ${VM1_USER}:${VM1_USER} '${WEB_ROOT}'"
rsync -av --delete "$ROOT/frontend/dist/" "${VM1_USER}@${VM1_IP}:${WEB_ROOT}/"
ssh "${VM1_USER}@${VM1_IP}" "sudo chown -R www-data:www-data '${WEB_ROOT}' && sudo chmod -R u=rwX,g=rX,o=rX '${WEB_ROOT}'"

echo "==> rsync backend to VM2 ${VM2_USER}@${VM2_IP}:${REMOTE_APP}"
ssh "${VM2_USER}@${VM2_IP}" "sudo mkdir -p '${REMOTE_APP}' && sudo chown -R ${VM2_USER}:${VM2_USER} '${REMOTE_APP}'"
rsync -av --delete \
  --exclude '.env' \
  --exclude 'venv' \
  --exclude '.venv' \
  --exclude 'node_modules' \
  --exclude '__pycache__' \
  --exclude '.pytest_cache' \
  --exclude '*.pyc' \
  "$ROOT/backend/" "${VM2_USER}@${VM2_IP}:${REMOTE_APP}/backend/"

echo "Done. On VM2: sudo systemctl restart backend"
echo "On VM1: sudo nginx -t && sudo systemctl reload nginx"
