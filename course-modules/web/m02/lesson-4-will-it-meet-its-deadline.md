---
title: "Lesson 4: Will it meet its deadline?"
description: Jitter, rate-monotonic priorities and response-time analysis, checked against measurement.
---

"It has been fine all week" is not a timing argument. The worst case needs several things to happen at
once, and they may not have done so yet. This lesson works it out in advance and then checks the answer
against the simulator.

## Words

- A task is **released** when it becomes due.
- Its **response time** is the time from release to finished.
- Its **deadline** is the time by which it must finish. Here the deadline is the period.
- **Jitter** is how much the timing varies from one period to the next.

## Measure

```cpp
std::uint32_t release_cycles = 0;
std::uint32_t worst_us = 0;

void on_release(k_timer*) { release_cycles = k_cycle_get_32(); }
K_TIMER_DEFINE(control_tick, on_release, nullptr);

// in the control loop, after the work
const std::uint32_t response_us = k_cyc_to_us_floor32(k_cycle_get_32() - release_cycles);
worst_us = std::max(worst_us, response_us);
```

Keep the worst, not the average. A measurement only tells you about the runs you made.

The exercise checks limit the response time of every step. That limits the jitter too: if every command
leaves within 2 ms of its release, no two can differ by more than 2 ms.

What delays a thread: interrupts, more urgent threads, cooperative threads, locks held by less urgent
ones, and code that switches interrupts off.

## Who should be most urgent?

For periodic tasks that do not share anything, with fixed priorities and deadlines equal to periods, the
answer is **rate-monotonic**: the shorter the period, the higher the priority. If any fixed order meets
all the deadlines, this one does.

We ran three tasks both ways:

| Task | Cost | Period | Worst response, shortest period most urgent | Longest period most urgent |
| --- | --- | --- | --- | --- |
| A | 2 ms | 5 ms | 2.1 ms | **11.1 ms, too late** |
| B | 4 ms | 15 ms | 8.2 ms | 9.1 ms |
| C | 5 ms | 30 ms | 23.2 ms | 5.1 ms |

Same code, same work, different numbers in the priority column.

## The quick test

Add up the share of the CPU each task needs: 2/5 + 4/15 + 5/30 = **0.833**. Liu and Layland showed that
under rate-monotonic priorities `n` tasks always meet their deadlines if the total is at most
`n(2^(1/n) - 1)`. For three tasks that is **0.780**.

We are above it, and that proves nothing either way. The test can say yes. It cannot say no, short of a
total above 1.

## The exact test

The worst case is all tasks released together. The response time of a task is then the smallest `R` with

```
R = C + B + sum over more urgent tasks j of ceil(R / Tj) * Cj
```

`C` is its own cost, `B` the longest a less urgent task can block it through a lock, and `ceil(R / Tj)`
the number of times task `j` is released while we are still busy. Start with `R = C + B` and repeat.

For task C, with no blocking:

| Try R | Releases of A | Releases of B | New total |
| --- | --- | --- | --- |
| 5 | 1 | 1 | 5 + 2 + 4 = 11 |
| 11 | 3 | 1 | 5 + 6 + 4 = 15 |
| 15 | 3 | 1 | 5 + 6 + 4 = 15 |

It settles at **15 ms**, half the deadline.

## Then we measured 23.2 ms

The analysis is not wrong. Its input is. It assumes that switching threads and serving the timer cost
nothing, and they cost a few microseconds.

Look at 15 ms. It is the exact moment A is released for the fourth time and B for the second. Finishing
at 15.000 is fine. Finishing a moment later means running both again: 15 + 2 + 4 = 21 ms, which passes
A's release at 20, so 2 more. **23 ms.**

Give the analysis one microsecond more for each task and it says 23.0 ms too.

So:

- Put measured worst case costs into the analysis, with the overheads in them.
- Be suspicious of a result that lands on or just before a release. It has no margin.
- Compare the analysis with a measurement. When they disagree, find out why.

## What the method assumes

One core, fixed priorities, deadlines no longer than periods, a known worst case cost for every task,
and no other delay than the ones in the formula. Break one of these and the number means less.

## Exercise

Do the end of module exercise: `course-modules/exercises/m02-end/README.md`. The most urgent thread on
the node is 310 ms late. Find out why from a trace, fix it, and write the analysis.
