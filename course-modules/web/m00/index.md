---
title: "Module 0: Toolchain and the plant"
description: Get the course toolchain running, then meet the poultry house you will control.
---

This course is a refresher built around one project: a climate controller for a broiler house. The
controller runs on an STM32F407 with Zephyr. The house is simulated, so you need no hardware.

Module 0 gets you from an empty computer to a closed loop you can watch. Plan on about 7 hours. It is
free.

## By the end you can

- build the firmware in a container that gives everyone the same toolchain;
- say what CMake, devicetree and Kconfig each decide in a Zephyr build;
- run the firmware in Renode and read what it prints;
- explain how the simulated chip and the simulated house stay in step;
- predict where the house will settle, and check your prediction against the simulation.

## In order

1. [Self-check](./self-check.md) (20 minutes). Find out whether this course is for you.
2. [Lesson 1: From source to a running chip](./lesson-1-from-source-to-a-running-chip.md), with the
   mid-module exercise.
3. [Lesson 2: The house and the loop](./lesson-2-the-house-and-the-loop.md), with the end of module
   exercise.

## What you need

- A computer with Docker and about 5 GB of free disk, or GitHub Codespaces.
- Git and a Linux command line.

The house model is a teaching model. It is not validated for housing real animals.
