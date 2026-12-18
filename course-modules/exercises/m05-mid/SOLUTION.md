# Solution: stop the integral winding up

## What was wrong

The integral adds up the error, and nothing told it that the heater has a largest setting. During the
snap the house is too cold for an hour while the heater is already at full power. The integral keeps
growing until it is nearly 29, when the whole output range is 1. All of that has to be worked off by the
house being too warm. The fan holds the house only a little too warm, so two hours later the integral is
still 21.

## The fix: do not integrate into a limit

```cpp
proportional_ = gains_.kp * error;
const float candidate = integral_ + gains_.ki * dt_s_ * error;
const float wanted = proportional_ + candidate;
// Do not integrate any further into a limit
const bool winding_up = (wanted > high_ && error > 0) || (wanted < low_ && error < 0);
if (!winding_up) {
    integral_ = candidate;
}
return std::clamp(proportional_ + integral_, low_, high_);
```

This is **conditional integration**. The integral stops only when adding to it would push further past
a limit. An error of the other sign is always allowed in, so the loop can never get stuck.

## What it changes

| At the end of the run, two hours after the snap | Before | After |
| --- | --- | --- |
| Heater | 100 % | 19 % |
| Fan | 30 % | 15 % |
| House | 25.8 °C | 24.0 °C |

The fix costs 52 bytes of flash and no RAM.

## Other answers that pass

- **Dynamic clamping.** Each step, limit the integral to what the proportional term leaves of the
  range, but never exclude zero.
- **Back-calculation.** Feed the difference between the wanted and the limited output back into the
  integral. It has a setting of its own, the tracking time.

## Answers that do not

| Attempt | What the check shows |
| --- | --- |
| Limit the integral to 0 to 1 | 1 K too warm after an hour flat out, the output is still 0.70 |
| Back-calculation with the tracking time set to `kp / ki` | the same 0.70 |

The first two are worth a minute. Both are common in real firmware, and both get through the cold snap
looking respectable. The integral is bounded, but it is bounded at its largest value.

## Expected result

6/6.
