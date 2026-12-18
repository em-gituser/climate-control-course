#!/usr/bin/env bash
# Run the firmware in Renode against the poultry house model. Usage: scripts/sim.sh [seconds]
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/build.sh
bash scripts/build-plant.sh
python3 sim/lockstep.py --steps "${1:-600}"
