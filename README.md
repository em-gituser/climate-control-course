# Climate node

Firmware for a simulated climate controller in a poultry house. It runs on an STM32F407 under
Zephyr, inside the Renode simulator. A C++ model of the house supplies the sensor readings, one
simulated second at a time, in lockstep with the chip.

This is the code for the free modules of a project-based course for working embedded engineers:

| Module | Topic |
| --- | --- |
| 0 | Toolchain and the plant |
| 1 | Modern C and C++ for firmware |
| 2 | RTOS I: concurrency and timing |
| 5 | PID done properly |

The course assumes you already know C, C++, microcontrollers and the basics of RTOS and feedback
control. Each module has two exercises, one halfway and one at the end, and each has a solution.

Lessons and videos: <https://learning.elionmax.com>

## Start

**GitHub Codespaces.** Open this repository on GitHub, then choose Code > Codespaces > Create
codespace on main. The first start downloads the prebuilt dev container, which takes a few minutes.

**Local Docker (or VS Code Dev Containers).** The image needs about 4.6 GB of disk and is built for
x86-64 computers. On a Mac with Apple silicon, use Codespaces: the local build has not been tested
there.

```sh
docker pull ghcr.io/em-gituser/climate-dev:latest
docker tag ghcr.io/em-gituser/climate-dev:latest climate-dev
docker run --rm -it -v "$PWD:/work" -w /work climate-dev bash
```

To build the image yourself instead, for example after changing `west.yml`:
`docker build -f .devcontainer/Dockerfile -t climate-dev .`

If your Linux user ID is not 1000, add `--user "$(id -u):$(id -g)" -e HOME=/tmp` to `docker run`.

## Inside the container

| Command | What it does |
| --- | --- |
| `bash scripts/dashboard.sh` | Builds, then serves the live dashboard on port 8000 (see below) |
| `bash scripts/sim.sh 1800` | Runs the firmware and the house model for 30 simulated minutes and prints a reading each minute |
| `bash scripts/build.sh` | Cross-builds the firmware into `build/` |
| `bash scripts/exercise.sh list` | Lists the exercises; see `course-modules/exercises/README.md` |
| `bash scripts/bench.sh night` | Runs the controller against the house on your computer and draws `build-bench/night.svg` |
| `bash scripts/ci.sh` | Runs every check that CI runs |

`sim.sh` also writes every step to `build-sim/run.csv` and the firmware's console to
`build-sim/console.log`.

`ci.sh` checks formatting, runs the host unit tests with AddressSanitizer and
UndefinedBehaviorSanitizer, builds the firmware, checks its size, runs the boot tests in Renode,
runs the closed loop tests, tests the dashboard server and checks that each exercise fails at its
starting point and passes with its solution.

## Dashboard

Run this from your own terminal, not from inside the container:

```sh
docker run --rm -it --init -p 127.0.0.1:8000:8000 -e DASHBOARD_HOST=0.0.0.0 \
    -v "$PWD:/work" -w /work climate-dev bash scripts/dashboard.sh
```

Then open <http://localhost:8000>. Press Ctrl+C in the terminal to stop. In Codespaces or a Dev
Container, run `bash scripts/dashboard.sh` inside it and open the forwarded port 8000.

The page shows each measurement against its setpoint or limit, the three actuator outputs, charts
over time and a table. You can pause, change speed (1x, 10x, 60x or as fast as possible) and restart.
**Save run** downloads `run.csv`; **Open recording** replays any `run.csv`, including one from
`sim.sh`, and also works if you open `dashboard/static/index.html` straight from disk.

`--steps` sets the length of a run in simulated seconds (default 3600), for example
`bash scripts/dashboard.sh --steps 7200`. The server has no password, so keep the `127.0.0.1:` in the
`-p` option.

## Layout

| Path | Contents |
| --- | --- |
| `app/` | Zephyr application |
| `lib/climate/` | Portable control and protocol code with no RTOS or hardware headers |
| `plant/` | Poultry house model |
| `course-modules/exercises/` | Module exercises with checks and solutions |
| `course-modules/web/` | Lesson pages |
| `dashboard/` | Web dashboard: `server.py` and the page in `static/` |
| `sim/` | Simulated board (`renode/`), the lockstep runner (`lockstep.py`) and the host bench (`bench/`) |
| `tests/unit/` | GoogleTest tests for `lib/` and `plant/` |
| `tests/robot/` | Renode tests that boot the real firmware image |
| `tests/sim/` | Closed loop tests: firmware and house model together |
| `tests/dashboard/` | Dashboard server tests |
| `.devcontainer/` | Toolchain: Zephyr 4.5.0, Zephyr SDK 1.0.1 (Arm), Renode 1.17.1, west 1.5.0 |

## How the lockstep works

The simulator runs for exactly one simulated second and stops. In that second the firmware sends one
line on USART3. The model applies it, advances one second and writes the readings back while the
simulator is still stopped.

```
firmware to model:  $A,<step>,<heater>,<fan>,<cooling>,<mode>
model to firmware:  $S,<step>,<temp_mc>,<rh_permille>,<co2_ppm>,<nh3_ppb>
```

Simulated time never depends on the speed of the computer, so repeat runs on the same machine give
identical output. A test proves it by adding random delays to one of two runs. If three readings in a
row go missing, the firmware stops heating and runs the fans at a fixed safe speed.

On a real board the USART3 pins are PD8 (TX) and PD9 (RX).

## Things worth knowing

- **The model is for teaching.** It treats the house as one well-mixed volume with round-number
  parameters. It is not validated for housing real animals. Do not use it to decide how real
  animals are housed.
- **The temperature settles below the setpoint**, at about 22.7 C against 24 C. That is what
  proportional control does, and Module 5 fixes it with a PID.
- **Simulated clock.** Renode's stock Discovery board clocks SysTick at 72 MHz, while Zephyr runs
  the board at 168 MHz. `sim/renode/stm32f4_disco.repl` corrects this, and a test compares firmware
  time with simulated time.
- **Warnings are errors** in the application. `-Wmissing-field-initializers` is off because Zephyr's
  own `K_TIMER_DEFINE` triggers it under C++.
- **Size budget.** 32 KB of flash and 12 KB of RAM, set in `scripts/check-size.sh`. The current image
  uses about 25 KB and 5 KB.

## Not built yet

Static analysis, `native_sim` tests, sensor noise and automated browser tests for the dashboard.
The later modules, which are not part of this repository, cover the Linux gateway and release builds.

## License

- The source code, exercises and solutions are licensed under the Apache License, Version 2.0. See
  [LICENSE](LICENSE) and [NOTICE](NOTICE).
- The lesson text in `course-modules/web/` is copyright ELION MAX UK LIMITED, all rights reserved.
  See [course-modules/web/LICENSE.md](course-modules/web/LICENSE.md).
- The videos and graphics on the course site are all rights reserved.
- The dashboard charts use [uPlot](https://github.com/leeoniya/uPlot) 1.6.32, copied into
  `dashboard/static/vendor/` with its MIT license.

Copyright 2026 ELION MAX UK LIMITED.

Questions and bug reports: open an issue on this repository.
