---
title: "Module 2: RTOS I, concurrency and timing"
description: Threads, interrupts, queues, locks, priority inversion and response-time analysis in Zephyr.
---

A controller that decides correctly and decides late is still wrong. This module is about when things
happen: which thread gets the CPU, what an urgent thread ends up waiting for, and how to say in advance
whether every task will finish in time.

Plan on about 10 hours. It is free.

## By the end you can

- choose priorities, and say what preemptive, cooperative and time sliced threads will do;
- run periodic work that does not drift, and notice when it overruns;
- hand work from an interrupt to a thread, and between threads, without waiting where you must not;
- recognise priority inversion in a trace, and fix it;
- work out the worst response time of a set of periodic tasks, and know how far to trust it.

## In order

1. [Lesson 1: Threads and the scheduler](./lesson-1-threads-and-the-scheduler.md)
2. [Lesson 2: Interrupts and handing work over](./lesson-2-interrupts-and-handing-work-over.md), with
   the mid-module exercise.
3. [Lesson 3: Locks and priority inversion](./lesson-3-locks-and-priority-inversion.md)
4. [Lesson 4: Will it meet its deadline?](./lesson-4-will-it-meet-its-deadline.md), with the end of
   module exercise.

## Before you start

Finish Module 1. The dev container does not need rebuilding for this module.

All the timings in these lessons come from the simulated STM32F4 in Renode. They are repeatable, which
makes them good for learning. A real board will give somewhat different numbers, so measure again there.
