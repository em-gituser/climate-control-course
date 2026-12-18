# Module 5 end of module: temperature comes first

The controller now has a second PI loop, which opens the fan to hold the humidity at 60 %. On the
bench it copes with steady weather, a dry cold night and a leak on a mild day. Then a drinker line
starts to leak on a night that falls to -4 degrees, and the house drops from 24 degrees to under 3.

The humidity loop opens the fan to get rid of the water. The cold air cools the house. The heating
loop turns the heater up, and it is already not enough. Cold air holds little water, so the house
stays wet, so the fan opens further. Both loops end up at their limits, each doing exactly what it was
told.

## Your task

See the fight, then stop it. Temperature matters more than humidity: drying should use only the
capacity that heating can spare.

```sh
bash scripts/bench.sh leak        # then open build-bench/leak.svg
bash scripts/bench.sh mild-leak   # the same leak on a mild day
```

## What it must do

| Situation | Requirement |
| --- | --- |
| Dry cold night | Within 0.5 degrees of 24 |
| Leak on the cold night | Never below 23 degrees, humidity never above 70 % |
| Leak on a mild day | Humidity back to 62 % or less within an hour |
| Five minutes after a leak stops | Fan back to 16 % or less |

The unit tests must still pass, the firmware must still hold 24 degrees in the simulator, and it must
fit the course budgets. Keep `update()` and `heat_loop()` as they are.

```sh
bash scripts/exercise.sh check m05-end
```

<details>
<summary>Hint 1: can tuning fix it?</summary>

Try it: make both humidity gains ten times smaller. The house gets cold about half an hour later, and
ends at 4 degrees instead of under 3. The two loops are not fighting because one is too quick.
</details>

<details>
<summary>Hint 2: who gives way, and how does it know?</summary>

The heating loop needs no change. The humidity loop needs to be allowed less fan the further the house
is below its setpoint.
</details>

<details>
<summary>Hint 3: where does the limit go?</summary>

You learned in the middle of this module what an integral does when its output cannot go where it
asks. If you cut the fan down after the loop has run, the loop does not know.
</details>
