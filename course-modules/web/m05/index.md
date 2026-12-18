---
title: "Module 5: PID done properly"
description: A PI loop on a real time step, windup, derivative, bumpless transfer, feedforward, tuning, and two loops that fight.
---

The controller from Module 0 never reaches its setpoint. This module fixes that, and then deals with
everything the fix breaks: limits, noise, take-over, tuning, and a second loop that wants the same fan.

Plan on about 10 hours. It is free.

## By the end you can

- write a PI loop with a fixed time step, gains with units, and single precision arithmetic;
- recognize integral windup and choose a cure that works;
- decide whether a derivative term earns its place;
- take over from manual without a bump, and feed a known disturbance forward;
- tune from a step test or a relay test, and know what each result is worth;
- see two control loops fighting, and decide which one gives way.

## In order

1. [Lesson 1: PID in discrete time](./lesson-1-pid-in-discrete-time.md)
2. [Lesson 2: Saturation and windup](./lesson-2-saturation-and-windup.md), with the mid-module
   exercise.
3. [Lesson 3: Beyond the textbook loop](./lesson-3-beyond-the-textbook-loop.md)
4. [Lesson 4: Tuning, and loops that fight](./lesson-4-tuning-and-loops-that-fight.md), with the end
   of module exercise.

## Before you start

Finish Module 2. You do not need Modules 3 and 4: the house model comes ready made. The dev container
does not need rebuilding.

## The bench

Temperature takes minutes to move, and you will want to try things many times. The bench runs the same
controller code against the house model on your computer, without the board simulator. Eight hours of
a cold night take under a second.

```sh
bash scripts/bench.sh            # with no name it runs "steady"
bash scripts/bench.sh night      # writes build-bench/night.csv and night.svg
```

The scenarios are `steady`, `night`, `leak`, `mild-leak`, `snap`, `step` and `relay`. The exercises
still finish with a run of the real firmware in Renode.

All figures in these lessons come from this simulated house. It has no sensor noise and almost no
delay, so real equipment will be harder. Where noise was added for a test, the lesson says so.
