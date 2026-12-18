# Module 2 end of module: the priority inversion

The node now does more than control. An analytics thread does 300 ms of statistics every second, and a
recorder thread writes the history of each step to storage. Control is the most urgent of the three.
Yet its command leaves about 310 ms late, every second.

| Thread | Priority | Does |
| --- | --- | --- |
| `control` | 2 | the control loop; adds each step to the history |
| `analytics` | 6 | 300 ms of CPU work, shares nothing |
| `recorder` | 10 | takes the waiting records and writes them to storage |

## Your task

1. **See it.** Run the simulation and read the trace in `build-sim/console.log`. Find the step where
   control gets the CPU, gives it up, and who gets it next. `t` is in microseconds from the release of
   the control period.
2. **Fix it.** Change how the history is shared.
3. **Predict it.** Write response-time analysis in `lib/climate/include/climate/rta.hpp`:

```cpp
namespace climate {
struct TaskTiming {
    std::uint32_t cost_us;      // worst-case CPU time of one activation
    std::uint32_t period_us;    // also the deadline
    std::uint32_t blocking_us;  // longest hold up by a lower priority task
};
constexpr std::optional<std::uint32_t> response_time(std::span<const TaskTiming> tasks,
                                                     std::size_t index);
}
```

`tasks` is ordered from the highest priority to the lowest. The result is the longest time from the
release of `tasks[index]` to its completion, or nothing if it can miss its deadline. Finishing exactly
on the deadline counts as meeting it. It must work at compile time. Lesson 4 gives the method.

## What it must do

- Every command leaves within **5 ms** of the start of its second.
- The trace shows that `analytics` never gets the CPU between a release and the moment the command is
  sent.
- That still holds, and commands leave within **60 ms**, when one access to the history takes 20 ms
  (`CONFIG_APP_HISTORY_COST_US=20000`).
- Analytics still finishes its work every second, and every record is stored once, in order.
- `response_time()` is right for the check's task sets.
- The firmware stays within the course budgets.

Keep the three priorities and the three periods. Keep the `trace::` calls. Leave `analytics.cpp`,
`history.hpp`, `trace.hpp`, `trace.cpp` and `workload.hpp` as they are.

## Try it

```sh
bash scripts/sim.sh 10
grep "trace: step=3 " build-sim/console.log
bash scripts/exercise.sh check m02-end
```

<details>
<summary>Hint 1: who is control waiting for?</summary>

Not analytics, directly. Find what control asks for just before the trace shows it losing the CPU, and
who already holds it. Then ask what is stopping that thread from finishing.
</details>

<details>
<summary>Hint 2: two different problems</summary>

How long the lock is held, and what happens to the holder while someone urgent waits, are separate
questions. Fixing only one passes some of the check.
</details>

<details>
<summary>Hint 3: the analysis</summary>

Start with the task's own cost plus its blocking. Add what each more urgent task takes in that time.
Repeat with the new total until it stops changing, or passes the period.
</details>
