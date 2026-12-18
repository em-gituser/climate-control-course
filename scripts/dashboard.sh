#!/usr/bin/env bash
# Build everything, then serve the dashboard with a live simulation. Usage: scripts/dashboard.sh
# Options are passed to dashboard/server.py, for example --steps 7200 --speed 10
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/build.sh
bash scripts/build-plant.sh
exec python3 dashboard/server.py --host "${DASHBOARD_HOST:-127.0.0.1}" \
    --port "${DASHBOARD_PORT:-8000}" "$@"
