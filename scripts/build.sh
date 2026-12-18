#!/usr/bin/env bash
# Build the firmware for the STM32F4 Discovery board.
set -euo pipefail
cd "$(dirname "$0")/.."
# Always a clean build: an incremental one misses newly added board files
west build --pristine=always -b stm32f4_disco -d build app
