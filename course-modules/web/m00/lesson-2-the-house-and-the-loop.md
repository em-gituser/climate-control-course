---
title: "Lesson 2: The house and the loop"
description: The poultry house model, how the actuators interact, and how chip and model stay in step.
---

A broiler house has four things to keep right: temperature, humidity, carbon dioxide and ammonia.
The model gives you three things to move: a heater, fans and cooling pads. Every one of them changes
more than one measurement.

## The house as a system

The model treats the house as one box of well mixed air, 3000 m³. Birds add heat, water and CO2.
Litter gives off NH3. Outside it is a cold night, 2 °C at 80 % humidity.

Each quantity is a balance: what comes in, minus what leaves.

```
flow Q    = 0.5 + 40 × fan                                                 m³/s

C dT/dt   = birds + heater − 1206 × Q × (T − Tin) − 1500 × (T − Tout)     temperature
V dCO2/dt = (birds + heater) × 10⁶ + Q × (420 − CO2)                      carbon dioxide, ppm
V dNH3/dt = litter × 10⁶ − Q × NH3                                        ammonia, ppm
```

`C` is the heat capacity of the air and building, 7.2 MJ/K. `Tout` is the outside temperature. `Tin`
is the temperature of the incoming air, which equals `Tout` unless the pads are cooling it. Humidity follows the same pattern for water, then is converted to relative humidity at
the house temperature. The full model is about 100 lines in `plant/src/barn.cpp`.

| Source | Value |
| --- | --- |
| Heat from birds | 130 kW |
| Heater at full output | 200 kW, direct fired, so it also adds 0.007 m³/s of CO2, and water |
| Loss through walls | 1500 W/K |
| CO2 from birds | 0.0125 m³/s |
| NH3 from litter | 0.00012 m³/s |

## Every actuator pushes more than one thing

Here the actuators are held still until the house stops changing. Then one of them is raised by 10
points.

| Change | Temperature | Humidity | CO2 | NH3 |
| --- | --- | --- | --- | --- |
| Starting point (heater 32 %, fans 15 %) | 22.8 °C | 48.0 % | 2688 ppm | 18.5 ppm |
| Heater +10 | 24.9 °C | 42.7 % | 2795 ppm | 18.5 ppm |
| Fans +10 | 15.7 °C | 58.3 % | 1824 ppm | 11.4 ppm |
| Cooling pads +10 | 22.7 °C | 48.6 % | 2688 ppm | 18.5 ppm |

Read the fan row. Fresh air removes both gases, and it takes 7 degrees of warmth with it. Relative
humidity rises even though the fans carry water out, because colder air holds less.

Read the pad row. On a cold night the pads do almost nothing. What an actuator can do depends on the
weather.

This is why the course cannot stop at one control loop per measurement. CO2 and NH3 are removed
mainly by the same fans, so they cannot be held at two separate setpoints. They become limits.

## The first controller

`lib/climate/include/climate/controller.hpp` is deliberately simple:

| Output | Rule |
| --- | --- |
| Heater | 25 % for each degree below 24 °C |
| Fans | Never below 15 %, plus the largest demand from heat, CO2, NH3 or humidity |
| Cooling pads | Only more than 4 degrees above setpoint, and not in humid air |
| All three | Move at most 5 % per second |

If three readings in a row are missing, the node stops trusting the last one: heater off, pads off,
fans at 30 %.

## Predict before you run

With fans at 15 %, `Q` is 6.5 m³/s. When the temperature stops changing, heat in equals heat out:

```
130000 + 200000 × 0.25 × (24 − T) = (1206 × 6.5 + 1500) × (T − 2)
T = 22.7 °C
```

The house settles 1.3 degrees below the setpoint. The controller only makes heat when there is an
error, and holding the house warm takes about 32 % heat. So an error of 1.3 degrees has to remain.

The gases work the same way. Ammonia settles where the fans remove as much as the litter adds:
120 / 6.5, about 18.5 ppm, just under its limit of 20.

```sh
bash scripts/sim.sh 1800
```

After 30 simulated minutes you should see 22.7 °C, 2667 ppm CO2 and 18.3 ppm NH3. The gases are
still creeping up: at this fan speed the house takes about 8 minutes to close 63 % of the gap.

## Keeping chip and house in step

The firmware runs on a simulated chip. The house runs as ordinary C++ on your computer. A program,
`sim/lockstep.py`, lets them take turns:

1. Renode runs for exactly one simulated second, then stops.
2. In that second the firmware sends one line of commands on USART3.
3. The model applies the commands and advances one second.
4. The runner types the new readings into the UART while the chip is still stopped.

```
chip to house:  $A,<step>,<heater>,<fan>,<cooling>,<mode>
house to chip:  $S,<step>,<temp_mc>,<rh_permille>,<co2_ppm>,<nh3_ppb>
```

The reply to step 7 is used in step 8. That one second delay is part of the loop, like the delay of a
real sensor bus.

Because time only moves when the runner says so, a slow computer changes nothing. Repeat runs on the
same machine give identical files, and a test proves it by adding random delays to one of two runs.

## Watch it

```sh
docker run --rm -it --init -p 127.0.0.1:8000:8000 -e DASHBOARD_HOST=0.0.0.0 \
    -v "$PWD:/work" -w /work climate-dev bash scripts/dashboard.sh
```

Open <http://localhost:8000>. Watch the heater push hard at first and back off as the house warms,
and watch ammonia climb toward its limit.

## What the model leaves out

- The air is perfectly mixed. A real house has warm and cold corners.
- Sensors are perfect. Noise, lag and drift arrive in Module 4.
- The birds do not grow. Flock growth drives the adaptive control in Module 7.

## Exercise

Do the end of module exercise: `course-modules/exercises/m00-end/README.md`. You are handed a bring-up that builds
cleanly and does not work.
