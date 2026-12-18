---
title: "Lesson 3: Beyond the textbook loop"
description: Derivative and noise, bumpless transfer, feedforward, split range, deadband and cascade.
---

A PI loop with anti-windup is a good loop. This lesson is about what else gets added to it, and when
each addition is worth its cost.

## The derivative, and whether you want it

The D term reacts to how fast things are changing. Written well, it works on the **measurement**, not
the error, and goes through a low pass filter:

```cpp
const float raw = -kd * (measured - last_) / dt_s;
d_ += dt_s / (filter_s + dt_s) * (raw - d_);
last_ = measured;
```

On the error, a setpoint step is an enormous rate of change: stepping from 22 to 24 sent the heater
straight to 100 %. On the measurement there is no jump.

The filter is for noise. We added sensor noise of ±0.05 degrees and measured how far the heater
command moved each second, before the slew limiter:

| Loop | Average movement each second |
| --- | --- |
| PI | 1 % of full range |
| PID, no filter | 43 % |
| PID, 10 s filter | 4 % |

And what did D buy? Nothing: the overshoot was 24.13 without it and 24.18 with it. This house responds
like one slow tank of air, and PI is enough for it. **Leave D out until you can show what it does.**
It earns its place where there are several lags or a long delay.

## Bumpless transfer

A person has been running the heater by hand at 19 %, holding 24 degrees. Now the loop takes over. Its
integral is empty, so at zero error it asks for 0 %.

Start the integral where the actuator already is:

```cpp
void take_over(float output, float error) {
    integral_ = std::clamp(output - gains_.kp * error, low_, high_);
}
```

| Take over | Lowest temperature | Back within 0.1 after |
| --- | --- | --- |
| Integral empty | 23.6 °C | 13 minutes |
| Integral preset | 24.0 °C | at once |

The same question applies after safe mode, after a restart and after changing the active controller.
What should this controller's integral be after safe mode has had the heater off for ten minutes?

## Feedforward

Feedback waits for an error. When you know a disturbance is coming, act on it directly.

The controller knows its own fan command, and the fan throws heat away. When the fan goes from 15 % to
31 % on a 6 degree day, holding 24 degrees takes 88 % heat where it took 19 %. That is 4.3 points of
heat for each point of fan:

```cpp
const float feedforward = kHeatPerFan * (fan - min_fan);
const float heater = std::clamp(heat_.update(error) + feedforward, 0.0F, 1.0F);
```

| Fan from 15 % to 31 % and back | Lowest | Highest |
| --- | --- | --- |
| Feedback only | 22.6 °C | 25.5 °C |
| Half the feedforward gain (2.0) | 23.3 °C | 24.8 °C |
| Full feedforward gain (4.3) | 23.9 °C | 24.1 °C |

Two warnings. The right gain changes with the outside temperature, so feedback still has to do the
rest. And the sum can reach a limit that the loop does not know about. Set the loop's limits to what is
left, `-feedforward` to `1 - feedforward`, so anti-windup still works.

## Split range and deadband

One loop can drive two actuators that push in opposite directions. Positive demand heats, negative
demand cools, and a deadband in the middle stops them taking turns every few seconds:

```cpp
struct Split {
    float heater;
    float cooling;
};

constexpr Split split(float demand, float deadband) {
    const float span = 1.0F - deadband;
    return {demand > deadband ? (demand - deadband) / span : 0.0F,
            demand < -deadband ? (-demand - deadband) / span : 0.0F};
}

static_assert(split(0.05F, 0.1F).heater == 0.0F);
static_assert(split(1.0F, 0.1F).heater == 1.0F);
static_assert(split(-1.0F, 0.1F).cooling == 1.0F);
```

A wider deadband means less hunting and a looser hold. The course controller keeps the two further
apart still: its cooling pads start 4 degrees above setpoint.

## Cascade

A cascade puts one loop inside another. The outer loop does not move an actuator. It gives the inner
loop its setpoint:

```cpp
const float water_setpoint = room.update(room_target - room_temp);
const float valve = water.update(water_setpoint - water_temp);
```

It pays when there is a fast measurement in between, such as the temperature of heating water. The
inner loop then deals with a change in water pressure long before the room notices. The inner loop must
be several times faster than the outer one. Our house model commands the heater directly, so there is
nothing here to measure it on.

## Pitfalls

**D added by habit.** It amplifies the noise you have to buy off with a filter.

**Feedforward instead of feedback.** It is a good guess. Keep the loop that checks the answer.

**Switching controllers without handing over.** The new one starts from nothing.
