# Module 0 mid-module: report less, control just as often

The node prints a line every second. On a real serial console that drowns everything else, and the
team wants a report every five seconds. The controller must carry on reading sensors and commanding
actuators every second.

## Your task

1. Make the node report on steps 5, 10, 15 and so on, and on no others.
2. Keep the control period at one second.
3. Make the interval a Kconfig option named `APP_REPORT_PERIOD_S`, in seconds, with a default of 5.
4. Stay within the size budget.

## Try it

```sh
bash scripts/sim.sh 30
cat build-sim/console.log        # what the firmware printed
bash scripts/exercise.sh check m00-mid
```

The check builds your firmware twice: once as it is, and once with
`CONFIG_APP_REPORT_PERIOD_S=2`.

The boot tests in `tests/robot/` expect a line every second, so they are not part of this check.

<details>
<summary>Hint 1</summary>

`kPeriodMs` sets two things today. Which of them do you want to change?
</details>

<details>
<summary>Hint 2</summary>

A Zephyr application can define its own options in a file called `Kconfig` beside its
`CMakeLists.txt`. That file replaces the default one, so it must still pull in Zephyr's options.
</details>
