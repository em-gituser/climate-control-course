# Module 1 end of module: replace the C sensor module

A colleague brought over `app/src/sensor.c` from an earlier controller. It range checks each reading
and averages the last four before the controller sees them. It builds without a warning, the house
looks fine on the dashboard, and it is wrong in more than one way.

## Your task

Replace it with a C++ module in `lib/climate/include/climate/conditioning.hpp`, so that the same
mistakes cannot be written again.

The check expects these names, all in `namespace climate`:

| Name | Has |
| --- | --- |
| `Channel` | a scoped enum: `temperature`, `humidity`, `co2`, `nh3`, in that order |
| `RangeError` | a member `channel` |
| `Sample<C>` | `static make(int)` returning `etl::expected<Sample<C>, RangeError>`, and `value()` |
| `MovingAverage<C>` | `push(Sample<C>)` and `average()`, which is 0 while empty |
| `Conditioner` | `accept(const SensorReadings&)` returning `etl::expected<SensorReadings, RangeError>` |

## What it must do

| Channel | Lowest | Highest |
| --- | --- | --- |
| Temperature, thousandths of a degree C | -40 000 | 80 000 |
| Humidity, per mille | 0 | 1 000 |
| CO2, ppm | 0 | 10 000 |
| NH3, ppb | 0 | 100 000 |

- The limits themselves are allowed.
- Each output is the average of the last four accepted values, or of as many as there are, in integer
  arithmetic rounding toward zero.
- If any value in a frame is out of range, the whole frame is refused, the error names the first bad
  channel, and no average changes.
- The node treats a refused frame as a missing one, so a broken sensor ends in safe mode.
- `make()` is the only way to get a `Sample`.
- Each `Conditioner` has its own history.
- No C files remain, and the firmware stays within **26 112 bytes** of flash. The C version is 25 604.

## Try it

```sh
bash scripts/sim.sh 60
bash scripts/exercise.sh check m01-end
```

<details>
<summary>Hint 1: find the faults first</summary>

Write a short C program that calls `sensor_put` once with 20000 and prints `sensor_get`. Then call it
five times and look at another channel. Build it with `gcc -g -fsanitize=address,undefined`.
</details>

<details>
<summary>Hint 2: what should the type prove?</summary>

A function that takes `int` has to trust its caller. A function that takes a `Sample` does not, if a
`Sample` can only be made by passing the check.
</details>

<details>
<summary>Hint 3: the whole frame</summary>

Make all four samples first. Touch the filters only when every one of them exists.
</details>
