#!/usr/bin/env bash
# Fail when the firmware outgrows its flash or RAM budget (bytes).
set -euo pipefail
cd "$(dirname "$0")/.."
FLASH_BUDGET=${FLASH_BUDGET:-32768}
RAM_BUDGET=${RAM_BUDGET:-12288}

size_tool=$(find "$ZEPHYR_SDK_INSTALL_DIR" -name arm-zephyr-eabi-size -print -quit)
read -r text data bss _ < <("$size_tool" build/zephyr/zephyr.elf | tail -n 1)
flash=$((text + data))
ram=$((data + bss))

echo "flash ${flash}/${FLASH_BUDGET} bytes, RAM ${ram}/${RAM_BUDGET} bytes"
(( flash <= FLASH_BUDGET )) || { echo "flash budget exceeded" >&2; exit 1; }
(( ram <= RAM_BUDGET )) || { echo "RAM budget exceeded" >&2; exit 1; }
