---
title: "Lesson 1: Threads and the scheduler"
description: Priorities, preemption, time slicing and periodic work that does not drift.
---

In this module's first exercise the climate node writes a status report to a slow device every fifth
second. On those steps its command leaves about 300 ms late. Nothing is broken. One piece of code is simply in the way of another. Threads
are how you say which one matters more.

## A thread

A thread is a function with its own stack and a priority. This one wakes every 10 ms:

```cpp
K_TIMER_DEFINE(sample_tick, nullptr, nullptr);

void sampler(void*, void*, void*) {
    k_timer_start(&sample_tick, K_MSEC(10), K_MSEC(10));
    for (;;) {
        const std::uint32_t expiries = k_timer_status_sync(&sample_tick);
        if (expiries > 1) {
            printk("sampler: missed %u periods\n", expiries - 1);
        }
        take_sample();
    }
}

K_THREAD_DEFINE(sampling, 1024, sampler, nullptr, nullptr, nullptr, 5, 0, 0);
```

The last line creates it at boot: a 1024 byte stack, three unused arguments, priority 5, no options and
no start delay. The stack is RAM you pay for whether the thread uses it or not.

## Priorities

In Zephyr a **smaller number is more urgent**.

| Priority | Kind | Gives up the CPU when |
| --- | --- | --- |
| Negative (-16 to -1) | Cooperative | It waits, sleeps or yields. No thread can take it away |
| 0 to 14 | Preemptible | As above, or a more urgent thread becomes ready |
| 15 | The idle thread | Anything else is ready |

The ranges are the defaults of this build. `main` runs at 0, and the system work queue at -1.

Interrupts are not threads. They run above all of them, cooperative ones included.

## Preemptive and cooperative

We made an interrupt wake an urgent thread 1 ms after a less urgent one started 3 ms of work.

| Background thread | The urgent thread ran, counted from the start of that work |
| --- | --- |
| Preemptible, priority 5 | at 1.1 ms |
| Cooperative, priority -1 | at 3.0 ms |

A cooperative thread is useful for short work that must not be interrupted by other threads. Every
microsecond of it is added to the worst case of everything else.

## Threads of equal priority

Two threads, 30 ms of work each, both ready at the same moment:

| Priority of both | A runs | B runs | What happens |
| --- | --- | --- | --- |
| 5 | 0 to 50 ms | 20 to 60 ms | They take turns in 20 ms slices |
| -2 | 0 to 30 ms | 30 to 60 ms | A finishes, then B starts |

Time slicing is on by default here (`CONFIG_TIMESLICE_SIZE=20`), for priority 0 and every less urgent
one. It is fair, and it is rarely what you want for work with a deadline: A now finishes at 50 ms so
that B can start sooner. Give work with different deadlines different priorities.

## Work that repeats

This looks like a 10 ms loop, and is not:

```cpp
for (;;) {
    do_work();       // 3 ms
    k_msleep(10);    // 10 ms after the work ends
}
```

The sleep starts when the work ends, so the period is the work plus the sleep, and it changes when the
work does. A hundred rounds took 1310 ms. With a `k_timer` the same hundred took 1003 ms, because the
timer keeps its own schedule.

The timer also tells you about overruns. `k_timer_status_sync` returns how many times the timer expired
since you last asked. After 35 ms of work on a 10 ms timer it returns 3. Code that ignores the number
runs late and never says so.

## Pitfalls

**Reading priorities backwards.** Priority 1 beats priority 10.

**Making everything urgent.** Priorities only say anything when they differ.

**A cooperative thread with a long loop.** Nothing else runs until it waits.

**Guessing the stack size.** Too small and the thread writes outside it. Module 3 measures it.
