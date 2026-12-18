---
title: "Lesson 1: PID in discrete time"
description: Why proportional control stops short, what the integral does, and how to run it on a microcontroller.
---

On a 2 degree night, the controller you have been running settles at **22.7 degrees** and stays there.
The setpoint is 24.

## Why it stops short

It asks for 25 % heat for each degree of error. Holding 24 degrees on that night takes 38 % heat. But a
proportional loop can only ask for heat while there is an error. So it settles where the two meet: 1.3
degrees low, asking for 32 %. More gain makes the gap smaller and never closes it.

## The integral

Add up the error over time, and let that sum drive the output too:

```cpp
float update(float error) {
    proportional_ = gains_.kp * error;
    integral_ += gains_.ki * dt_s_ * error;
    return std::clamp(proportional_ + integral_, low_, high_);
}
```

While any error remains, the integral keeps moving. It comes to rest only when the error is zero, and
by then it holds the 38 % the house needs. The same night ends at 24.0.

This version has a serious fault. Lesson 2 is about it.

## Gains have units

Here the output is a fraction, 0 to 1, and the error is in kelvin.

| Gain | Value | Meaning |
| --- | --- | --- |
| `kp` | 0.3 | 30 % heat for each kelvin of error |
| `ki` | 0.0008 | each second, 0.08 % more heat for each kelvin |
| `kp / ki` | 375 s | the integral time: how long the integral takes to add as much as P |

Store `ki` times the error in the integral, not the bare sum of errors. The stored number is then in
output units, and changing `ki` while running does not move the output.

## The time step is part of the controller

`dt_s_` says how long it has been since the last call. The loop cannot check that. We stepped the
setpoint from 22 to 24, with the loop believing that one second passes between calls:

| Time that really passes | Reaches 23.9 after | Highest |
| --- | --- | --- |
| 1 s (correct) | 4 minutes | 24.14 |
| 0.1 s | under 2 minutes | 24.64 |
| 10 s | 53 minutes | 24.00 |

Called too often, the integral is ten times too strong. Called too rarely, it is ten times too weak.
Run the loop from a timer that does not drift, as in Module 2, and take `dt_s` from the same constant.

With a one second step and a house that takes minutes to respond, the finer points of numerical
integration make no practical difference. A wrong time step does.

## Single precision

The STM32F407 has a floating point unit, and `prj.conf` already switches it on. It handles `float`.
A `double` is worked out in software. We built the same loop both ways: the `double` arithmetic cost
2160 more bytes of flash, about 8 % of the whole image.

The mistake is usually one missing letter. `error / 1000.0` is a `double` division. The course build
stops on it:

```
error: implicit conversion from 'float' to 'double' to match other operand of binary expression
```

Write `1000.0F`.

## Portable, so testable

`climate::Pi` has no Zephyr header and no hardware header. The same class runs in the firmware, in the
unit tests and on the bench. The starting point of the mid-module exercise wires it into the
controller.

## Pitfalls

**Raising `kp` to close the gap.** It shrinks the gap and makes the loop nervous.

**A time step taken from hope.** A loop that sometimes runs late has a gain that sometimes changes.

**Integers for the integral.** A small error times a small gain rounds to zero, and the gap stays.
