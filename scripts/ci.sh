#!/usr/bin/env bash
# Every check CI runs. Run it inside the dev container before pushing.
set -euo pipefail
cd "$(dirname "$0")/.."

# On an exercise branch, CI scores the exercise and nothing else
if [[ -f .exercise ]]; then
    if [[ $(git branch --show-current 2>/dev/null || true) == main ]]; then
        echo "remove the .exercise file: main must run every check" >&2
        exit 1
    fi
    exec bash scripts/exercise.sh check
fi

# Start clean, so that nothing from an earlier build can hide a problem
rm -rf build build-unit build-plant build-bench

echo "== Format"
find app lib plant sim tests -name '*.cpp' -o -name '*.hpp' | xargs clang-format --dry-run --Werror

echo "== Unit tests (host, with sanitizers)"
cmake -S tests/unit -B build-unit -G Ninja
cmake --build build-unit
ctest --test-dir build-unit --output-on-failure

echo "== Host bench"
bash scripts/bench.sh steady > /dev/null

echo "== Firmware build"
bash scripts/build.sh

echo "== Size budget"
bash scripts/check-size.sh

echo "== Boot tests in Renode"
# renode-test always writes its results to the current folder
mkdir -p build-robot
(cd build-robot && renode-test ../tests/robot/boot.robot)

echo "== Closed loop tests (firmware and plant in lockstep)"
bash scripts/build-plant.sh
python3 tests/sim/test_lockstep.py

echo "== Dashboard server tests"
python3 tests/dashboard/test_server.py

echo "== Exercises fail at the start and pass with their solutions"
bash scripts/verify-exercises.sh
