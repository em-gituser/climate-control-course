# Module 2 mid-module: get the report out of the control loop

Every fifth step the node writes a status report to a slow device. It does this inside the control
loop, so on those steps the command leaves about 300 ms late. With a slower device it would not leave
in time at all.

## Your task

Move the report writing into a thread of its own, and hand it what it needs through a Zephyr kernel
object.

## What it must do

- Every command leaves within **2 ms** of the start of its second.
- A report still arrives for every fifth step.
- A report shows the readings the controller used and the commands it sent **at that step**, even if
  it is written much later.
- Control stays on time when one report takes **12 seconds**, longer than the time between two
  reports. Control never waits for the reporter.
- The firmware stays within the course budgets.

Leave `workload.hpp` and `report.hpp` as they are. They are the slow device.

## Try it

```sh
bash scripts/sim.sh 60
bash scripts/exercise.sh check m02-mid
```

The check measures, in simulated time, when each command arrives. It also builds the firmware a second
time with `CONFIG_APP_REPORT_COST_MS=12000`, so it takes a few minutes.

<details>
<summary>Hint 1: who should be more urgent?</summary>

A thread made with `K_THREAD_DEFINE` runs when nothing more urgent wants the CPU. In Zephyr a
**smaller** number is more urgent, and `main` runs at 0.
</details>

<details>
<summary>Hint 2: what do you hand over?</summary>

By the time the reporter gets the CPU, or finishes writing, the control loop has moved on. Give it its
own copy of the step. `K_MSGQ_DEFINE` copies each message into a buffer of fixed size.
</details>

<details>
<summary>Hint 3: what if the reporter falls behind?</summary>

A queue fills up. Decide what the control loop does then. `k_msgq_put` takes a timeout.
</details>
