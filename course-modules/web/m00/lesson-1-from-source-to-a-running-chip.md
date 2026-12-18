---
title: "Lesson 1: From source to a running chip"
description: The dev container, west, CMake, devicetree, Kconfig, Renode and the first CI run.
---

A firmware project that builds on one laptop and fails on the next costs days. This course pins
every tool, builds in a container and runs the result on a simulated chip. Your machine, your
colleague's machine and CI all run the same steps.

## The toolchain

| Tool | Version | Job |
| --- | --- | --- |
| Zephyr | 4.5.0 | RTOS and build system |
| Zephyr SDK | 1.0.1 | Arm compiler |
| west | 1.5.0 | Zephyr's command line tool |
| Renode | 1.17.1 | Simulates the STM32F407 |

The versions live in `.devcontainer/Dockerfile` and `west.yml`. Change them there and nowhere else.

```sh
docker build -f .devcontainer/Dockerfile -t climate-dev .
docker run --rm -it -v "$PWD:/work" -w /work climate-dev bash
```

In GitHub Codespaces or VS Code Dev Containers the same Dockerfile is used.

## The repository

| Path | Contents |
| --- | --- |
| `app/` | The Zephyr application: what runs on the chip |
| `lib/climate/` | Control and protocol code with no RTOS or hardware headers |
| `plant/` | The poultry house model |
| `sim/` | The simulated board and the program that joins chip and house |
| `tests/` | Unit, boot, closed loop and dashboard tests |
| `scripts/` | One script per task. CI runs the same ones |

The split between `app/` and `lib/climate/` matters. Code in `lib/` compiles on your computer too, so
you can test the controller in milliseconds without a chip.

## From source to ELF

One command builds the firmware:

```sh
bash scripts/build.sh
# runs: west build --pristine=always -b stm32f4_disco -d build app
```

west finds Zephyr and starts CMake. Three inputs decide what you get.

**CMake decides which files are compiled, and how.** From `app/CMakeLists.txt`:

```cmake
target_sources(app PRIVATE src/main.cpp)
target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../lib/climate/include)
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wno-missing-field-initializers)
```

**Devicetree decides what hardware exists.** The board file describes the Discovery board. Our
overlay, `app/boards/stm32f4_disco.overlay`, adds the link to the house:

```dts
/ {
	aliases {
		plant-link = &usart3;
	};
};
```

The application asks for `plant-link` and never names a UART:

```cpp
const device* const plant_uart = DEVICE_DT_GET(DT_ALIAS(plant_link));
```

**Kconfig decides which software is built in.** From `app/prj.conf`:

```ini
CONFIG_CPP=y
CONFIG_STD_CPP20=y
CONFIG_HEAP_MEM_POOL_SIZE=0
CONFIG_SERIAL=y
CONFIG_UART_INTERRUPT_DRIVEN=y
```

When a build does not do what you expect, read the merged results and not your inputs:

| File | Answers |
| --- | --- |
| `build/zephyr/zephyr.dts` | What does the hardware look like after all overlays? |
| `build/zephyr/.config` | What is each option actually set to? |
| `build/zephyr/zephyr.elf` | The image the simulator loads |

The image uses about 25 KB of flash and 5 KB of RAM. `scripts/check-size.sh` fails the build above
32 KB and 12 KB, so growth is noticed on the day it happens.

## Running it in Renode

```sh
bash scripts/sim.sh 60
cat build-sim/console.log
```

This builds the firmware and the house model, runs 60 simulated seconds and saves what the chip
printed. The first lines from the node look like this:

```
climate-node: ready period_ms=1000
climate-node: step=1 mode=safe heat=0 fan=50 cool=0
climate-node: step=2 mode=auto heat=50 fan=100 cool=0
```

Heater, fan and cooling are in thousandths of full scale. `fan=50` is 5 %.

`sim/renode/` holds two files. The `.repl` file describes the chip and board. The `.resc` script
creates the machine and loads the ELF.

## Tests and CI

```sh
bash scripts/ci.sh
```

| Stage | Runs on | Catches |
| --- | --- | --- |
| Format check | Your computer | Style drift |
| Unit tests with sanitizers | Your computer | Logic and memory errors in `lib/` and `plant/` |
| Firmware build and size budget | Cross compiler | Warnings and growth |
| Boot tests | Renode | An image that does not start or keep time |
| Closed loop tests | Renode and the house model | A controller that does not control |
| Dashboard and exercise checks | Both | Broken course material |

A Renode test is written in Robot Framework and reads like a script of what you expect to see:

```robotframework
Firmware Boots And Reports Ready
    Wait For Line On Uart    Booting Zephyr OS    timeout=5
    Wait For Line On Uart    climate-node: ready period_ms=1000    timeout=5
```

On GitHub, `.github/workflows/ci.yml` builds the container and runs `scripts/ci.sh` inside it. There
is no second list of steps to keep in line.

## Pitfalls

**Stale builds.** An incremental build can miss a newly added overlay file. `build.sh` always does a
clean build.

**Simulated time that lies.** Renode's stock Discovery board clocks the system timer at 72 MHz, while
Zephyr runs this board at 168 MHz. Left alone, firmware time runs 2.33 times slow.
`sim/renode/stm32f4_disco.repl` corrects it, and a boot test compares the two clocks.

**An equals sign in a Robot line.** Robot reads `step=10` as a named argument. Keep the
`climate-node:` prefix in the expected text.

## Exercise

Do the mid-module exercise: `course-modules/exercises/m00-mid/README.md`. You will change how often the node reports
without changing how often it controls, and add your first Kconfig option.
