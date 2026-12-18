# Solution: temperature comes first

## What was wrong

Two loops share one house. The fan is the only way to get water out, and it also throws heat away.
Each loop was tuned as if it were alone, and on a cold night the heater has nothing left to give.

## The fix: a moving limit

The humidity loop may open the fan only as far as temperature allows:

```cpp
// kelvin below setpoint
const float cold_by = static_cast<float>(-error_mc) / 1000.0F;
const float room = 1.0F - (cold_by - config_.cold_margin_k) / config_.cold_band_k;
humidity_.set_high(std::clamp(room, 0.0F, 1.0F) * 0.85F);
```

with `cold_margin_k = 0.2`, `cold_band_k = 0.5`, and in `Pi`:

```cpp
void set_high(float high) { high_ = high; }
```

Up to 0.2 K below setpoint the humidity loop has all of its range. From there its limit closes, and
at 0.7 K below it is shut and only the other demands move the fan. In between, the house settles where
the heater can just keep up.

This is an **override**: one loop takes authority away from another. The limit goes **into** the
humidity loop, so its anti-windup sees it.

## What it changes

| Leak on the cold night | Before | After |
| --- | --- | --- |
| Coldest | 2.6 °C | 23.3 °C |
| Wettest | 96 % | 67 % |
| Fan five minutes after the leak stops | 79 % | 15 % |

The fix costs 84 bytes of flash and no RAM.

Note what it does not do. On the cold night the humidity stays near 67 %, not 60 %. The house cannot
have both with this heater. The controller now makes that choice on purpose; before, the fan made it.

## Answers that do not pass

| Attempt | What the check shows |
| --- | --- |
| Make both humidity gains ten times smaller | the house still falls to 4 °C |
| Cap the humidity loop's extra fan at a fixed value | even a cap of 15 % lets the house fall to 16 °C |
| Raise the humidity setpoint to 70 % | it never dries the mild house, where there was heat to spare |
| Delete the humidity loop | 72 % on the cold night and 73 % on the mild day |
| Cut the fan **after** the humidity loop, with `min()` | the fan stays at 27 % after the leak stops |

The last one is the interesting one. It passes everything while the leak lasts. But the loop never
learns that it is being overruled, so its integral keeps climbing, and it has to be worked off
afterwards, with the house below its setpoint and the heater flat out while that happens.

## Expected result

7/7.
