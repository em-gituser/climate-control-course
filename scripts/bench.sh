#!/usr/bin/env bash
# Run the controller against the house model on this computer and draw what happened.
# Usage: scripts/bench.sh [steady|night|leak|mild-leak|snap|step|relay]
set -euo pipefail
cd "$(dirname "$0")/.."
scenario=${1:-steady}
etl="$ZEPHYR_BASE/../modules/lib/etl/include"
mkdir -p build-bench
g++ -std=c++20 -O2 -Wall -Wextra -Werror -Ilib/climate/include -isystem "$etl" -Iplant/include \
    sim/bench/bench.cpp plant/src/barn.cpp plant/src/barn_c.cpp -o build-bench/bench
./build-bench/bench "$scenario" > "build-bench/$scenario.csv"
python3 sim/bench/plot.py "build-bench/$scenario.csv" "build-bench/$scenario.svg"
python3 - "build-bench/$scenario.csv" <<'PYTHON'
import csv
import sys

rows = list(csv.DictReader(open(sys.argv[1], newline="")))
for name, unit in (("temp_c", "C"), ("rh_pct", "%"), ("heater_pct", "%"), ("fan_pct", "%")):
    values = [float(row[name]) for row in rows]
    print(f"{name:11} {min(values):6.1f} to {max(values):6.1f} {unit}   ends at {values[-1]:.1f}")
PYTHON
echo "chart: build-bench/$scenario.svg   every second: build-bench/$scenario.csv"
