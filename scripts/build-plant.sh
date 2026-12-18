#!/usr/bin/env bash
# Build the poultry house model as a shared library for the simulator runner.
set -euo pipefail
cd "$(dirname "$0")/.."
cmake -S plant -B build-plant -G Ninja > /dev/null
cmake --build build-plant
