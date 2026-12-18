# Solution: report less, control just as often

## Approach

The control loop and the report are two different things that happen to share a timer. Leave the
timer alone and print on every Nth step. The step counter already counts seconds.

## The code

A new `app/Kconfig`:

```kconfig
menu "Climate node"

config APP_REPORT_PERIOD_S
	int "Seconds between console reports"
	default 5
	range 1 3600

endmenu

source "Kconfig.zephyr"
```

In `app/src/main.cpp`:

```cpp
constexpr unsigned kReportEvery = CONFIG_APP_REPORT_PERIOD_S * 1000 / kPeriodMs;
// ...
if (step % kReportEvery == 0) {
    printk(...);
}
send_commands(step, commands, controller.safe());
```

## Why it works

- `source "Kconfig.zephyr"` keeps every Zephyr option available. Without it the build fails.
- Kconfig turns the option into the macro `CONFIG_APP_REPORT_PERIOD_S`, so the compiler sees a
  constant and there is no run time cost.
- `range 1 3600` stops anyone configuring zero, which would divide by zero.

## Common mistakes

| Mistake | What you see |
| --- | --- |
| Changing `kPeriodMs` to 5000 | `lockstep lost at step 1`: the node no longer commands every second |
| Writing `step % 5` in the code | Three criteria pass, the Kconfig one fails |
| Moving `send_commands` inside the `if` | `lockstep lost at step 1` |
| Forgetting `source "Kconfig.zephyr"` | Configuration fails with many undefined symbols |

## Expected result

4/4, and `build-sim/console.log` after `sim.sh 30`:

```
climate-node: ready period_ms=1000
climate-node: step=5 mode=auto heat=200 fan=150 cool=0
climate-node: step=10 mode=auto heat=450 fan=150 cool=0
climate-node: step=15 mode=auto heat=700 fan=150 cool=0
climate-node: step=20 mode=auto heat=950 fan=150 cool=0
climate-node: step=25 mode=auto heat=935 fan=150 cool=0
climate-node: step=30 mode=auto heat=911 fan=150 cool=0
```

## If you keep this change

The boot tests in `tests/robot/boot.robot` wait for `step=1`, which is no longer printed. A change in
behaviour should update its tests in the same commit.
