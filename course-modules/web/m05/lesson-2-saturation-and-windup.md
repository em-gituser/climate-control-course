---
title: "Lesson 2: Saturation and windup"
description: What the integral does when the actuator is at its limit, and three cures that are not equally good.
---

A heater cannot give more than 100 %, or less than nothing. A loop that does not know this works
perfectly until the day it matters.

## One cold hour

On the bench, the outside temperature drops to -20 degrees for one hour, then returns to 6.

```sh
bash scripts/bench.sh snap
```

During the hour the heater runs flat out and the house still cools. That is not a control problem. What
happens afterwards is. The weather recovers, and two hours later:

| | Normal | With windup |
| --- | --- | --- |
| Heater | 19 % | 100 % |
| Fan | 15 % | 30 % |
| House | 24.0 °C | 25.8 °C |

The heater burns at full power while the fan throws the heat away.

## Why

Through the whole hour the error was large and positive, so the integral grew. The output could not.
The integral reached **28.8**, when the whole output range is 1. All of that has to be worked off by
error of the other sign, and the fan keeps that error small. Two hours later it still stood at 21.

This is **integral windup**. You get it from any limit between the loop and the world: the ends of a
valve, a speed limit, and the course's own slew limiter, which moves an actuator at most 5 points a
second.

## Three cures

**Clamp the integral.** Never let it leave a fixed range, usually the output range.

**Conditional integration.** Do not add to the integral while doing so would push further into a limit.

**Back-calculation.** Feed the difference between what the loop asked for and what it got back into the
integral. A *tracking time* says how quickly.

They are not equally good. We held a loop 5 kelvin too cold for an hour, then made it 1 kelvin too
warm. A heater that is too warm should back off.

| Cure | Output just after |
| --- | --- |
| None | 100 % |
| Integral clamped to 0 to 1 | 70 % |
| Back-calculation, tracking time 375 s | 70 % |
| Back-calculation, tracking time 30 s | 0 % |
| Conditional integration | 0 % |

The clamp bounds the integral at its largest value, and leaves it there. Back-calculation with a slow
tracking time ends in the same place. Both get through the cold hour looking respectable, which is why
both survive in real firmware.

## Test for it

Windup never shows in a normal run. It needs a test that holds the loop at a limit for a long time and
then changes its mind. That is a few lines, and runs on your computer in no time:

```cpp
climate::Pi pi{{0.3F, 0.0008F}, 1.0F, 0.0F, 1.0F};
for (int i = 0; i < 3600; ++i) {
    pi.update(5.0F);  // an hour, far too cold
}
EXPECT_LE(pi.update(-1.0F), 0.2F);  // now too warm
```

Test both limits.

## Pitfalls

**Resetting the integral when something looks wrong.** It throws away the 19 % the house needs.

**Limits in the wrong place.** If the loop's output is clipped after `update()` returns, the loop does
not know. Give the limit to the loop.

**Only testing the setpoint.** The interesting behavior is at the ends of the range.

## Exercise

Do the mid-module exercise: `course-modules/exercises/m05-mid/README.md`. A cold hour leaves the heater
stuck at full power. Fix it.
