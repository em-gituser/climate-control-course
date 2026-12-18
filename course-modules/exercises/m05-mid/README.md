# Module 5 mid-module: stop the integral winding up

The heater now follows a PI loop, and in steady weather it holds 24 degrees exactly. Then the outside
temperature drops to -20 degrees for an hour. The heater runs flat out, which is all it can do. When
the weather recovers, the heater **stays** flat out, for the rest of the run. The fan opens to get rid
of the heat, and the house sits above its setpoint, burning gas and blowing it outside.

## Your task

See it happen, find out why, and fix it in `lib/climate/include/climate/pi.hpp`.

```sh
bash scripts/bench.sh snap      # then open build-bench/snap.svg
```

## What it must do

- Still hold the house at 24 degrees in steady weather.
- Leave a limit within **5 steps** of the error changing sign, at either end of the range.
- One kelvin too warm, straight after an hour at full power, ask for **20 % heat or less**.
- After the cold snap, never pass **25.5 degrees**, and be within 0.5 of 24 half an hour later.
- Give the same behavior in the simulator as on the bench, within the course budgets.

Keep the interface of `climate::Pi`.

```sh
bash scripts/exercise.sh check m05-mid
```

<details>
<summary>Hint 1: what is the integral doing?</summary>

Look at the fourth panel of the chart, or at the `heat_i` column of `build-bench/snap.csv`. The output
cannot go above 1. How large does the integral get, and how long does it take to come back?
</details>

<details>
<summary>Hint 2: when is more integral useless?</summary>

If the output is already at a limit and the error asks for more in the same direction, adding to the
integral changes nothing now and has to be paid back later.
</details>

<details>
<summary>Hint 3: the obvious clamp is not enough</summary>

Limiting the integral to the range 0 to 1 helps a lot. Work out the output when the integral is 1 and
the house is one kelvin too warm.
</details>
