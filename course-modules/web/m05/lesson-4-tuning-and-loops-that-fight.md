---
title: "Lesson 4: Tuning, and loops that fight"
description: Step tests, IMC rules, relay tests, and what happens when two good loops share one actuator.
---

The gains used so far were chosen by hand. There are better ways, and each one rests on a test you can
run on the bench.

## The step test

Hold the heater still, change it once, and watch.

```sh
bash scripts/bench.sh step      # 20 % heat, then 30 % after two hours
```

| Read from the curve | Value |
| --- | --- |
| Gain `K`: change in temperature for each unit of output | 21.4 K (0.21 K for each 1 %) |
| Time constant `T`: from the 28 % and 63 % points, 1.5 × the difference | 775 s |
| Delay: time before anything happens | about one step |

## IMC tuning

Internal model control turns those numbers into gains, with one choice left to you: `tc`, how quickly
the closed loop should respond. For a PI loop:

```
kp = T / (K × (tc + delay))
Ti = the smaller of T and 4 × (tc + delay)
```

We stepped the setpoint from 22 to 24 with each:

| Tuning | `kp` | `Ti` | Settles within 0.1 K after | Highest |
| --- | --- | --- | --- | --- |
| `tc` = 30 s | 1.17 | 124 s | 2 minutes | 24.04 |
| `tc` = 120 s | 0.30 | 484 s | 5 minutes | 24.08 |
| `tc` = 300 s | 0.12 | 775 s | 15 minutes | 24.00 |
| The course gains | 0.30 | 375 s | 12 minutes | 24.14 |

Our hand picked gains are not the best in this table. The quickest tuning wins here, in a model with no
noise and no modeling error. Both punish high gain, so on real equipment start gentle. Keep the course
gains for the exercise.

## The relay test

Switch the heater fully between two values as the temperature crosses the setpoint, with a little
hysteresis. The loop oscillates. Its size `a` and period `Pu` give the **ultimate gain**:

```
Ku = 4 × d / (π × √(a² − h²))       d: half the relay's swing, h: hysteresis
```

Ziegler and Nichols then give `kp = 0.45 × Ku` and `Ti = Pu / 1.2` for PI.

```sh
bash scripts/bench.sh relay     # 0 % or 40 % heat, ±0.1 K
```

Before trusting the result, change the hysteresis and run it again:

| Hysteresis | Period | `Ku` | `Ti` it suggests |
| --- | --- | --- | --- |
| 0.05 K | 39 s | 10.6 | 32 s |
| 0.1 K | 75 s | 7.6 | 62 s |
| 0.2 K | 147 s | 8.0 | 122 s |
| 0.4 K | 292 s | 6.4 | 243 s |

The period follows the hysteresis almost exactly. A relay test measures the delay in a system, and this
model has hardly any, so it measures our own setting instead. The gains it gives at 0.1 K do work here.
That does not make the method sound here. On a plant with real delays, the period comes from the plant.

## Two loops, one fan

Humidity needs a loop too. The fan takes wet air out, so give humidity its own PI loop on the fan. Each
loop is well tuned. Each passes its tests.

The fan also takes heat out. On a cold night with a leaking water line, the humidity loop opens the
fan, the heating loop answers with more heat, the heater reaches its limit, and both loops finish at
100 %. The exercise lets you watch it.

Tuning does not fix this. The two loops want the same thing to do different jobs, and there is not
enough heat for both. Someone has to decide which matters more. An **override** writes that decision
down: the less important loop loses authority as the more important one runs short.

Overrides work, and they pile up. Three or four of them and nobody can say what the controller will do.
Module 6 treats the house as one system with several inputs and outputs, and Module 8 lets the
controller weigh them itself.

## Pitfalls

**Tuning from one test.** Repeat it at another setting. If the answer moves with your setting, you are
measuring the setting.

**Tuning each loop alone.** That is how two good loops come to fight.

**Fixing a shortage with gain.** No tuning makes a heater bigger.

## Exercise

Do the end of module exercise: `course-modules/exercises/m05-end/README.md`. Two loops share a fan on a
cold night. Decide which one gives way.
