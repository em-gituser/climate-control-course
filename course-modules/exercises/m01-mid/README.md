# Module 1 mid-module: give quantities their own types

`SensorReadings` holds four `int`s. Nothing stops you passing humidity where temperature belongs, or
comparing millidegrees with per mille. Both build without a warning.

## Your task

Make the compiler refuse those mistakes for temperature and humidity. CO2 and NH3 stay as they are.

The check expects these names, all in `namespace climate`:

| Name | Has |
| --- | --- |
| `Temperature` | `static from_millicelsius(int)`, `millicelsius()`, comparison |
| `TemperatureDelta` | `millicelsius()`; it is what `Temperature - Temperature` gives |
| `Humidity` | `static from_permille(int)`, `permille()`, comparison |
| `SensorReadings` | members `temperature` and `humidity`, in that order, then the two gas readings |
| `ControllerConfig` | members `temp_setpoint` (`Temperature`) and `rh_limit` (`Humidity`) |

All the functions and comparisons must work at compile time.

Rules:

- The named factory is the **only** way to make a `Temperature` or `Humidity` from a number.
- Nothing converts back to `int` by itself.
- Adding two temperatures does not compile. 20 degrees plus 20 degrees is not a place on the scale.
- The controller's decisions do not change.
- The firmware stays within 25 600 bytes of flash. The course build is 25 440.

The unit tests use the old names. Update them: a change like this is finished when the tests are.

## Try it

```sh
bash scripts/exercise.sh check m01-mid
```

<details>
<summary>Hint 1: where do the numbers come in?</summary>

Readings enter the program in one place. Find it, and convert there, once.
</details>

<details>
<summary>Hint 2: how do I close the other doors?</summary>

Make the constructor private and `constexpr`. Give no conversion operator. A defaulted `<=>` gives you
all the comparisons between two values of the same type, and none between different types.
</details>

<details>
<summary>Hint 3: subtraction without addition</summary>

Write only `operator-`, returning a different type. What you do not write does not exist.
</details>
