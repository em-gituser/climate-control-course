# Solution: get the report out of the control loop

## The approach

```cpp
static_assert(std::is_trivially_copyable_v<report::Report>);
K_MSGQ_DEFINE(reports, sizeof(report::Report), 2, alignof(report::Report));

void report_thread(void*, void*, void*) {
    report::Report next{0, {}, {}, false};
    for (;;) {
        if (k_msgq_get(&reports, &next, K_FOREVER) == 0) {
            report::write(next);
        }
    }
}

K_THREAD_DEFINE(reporter, 1024, report_thread, nullptr, nullptr, nullptr, 7, 0, 0);
```

and in the control loop:

```cpp
if (k_msgq_put(&reports, &next, K_NO_WAIT) != 0) {
    printk("climate-node: report dropped step=%u\n", step);
}
```

- **A lower priority.** 7 is a larger number than `main`'s 0. The control loop preempts the reporter
  the moment its timer releases it.
- **A copy, not a pointer.** The queue holds the whole `Report`. Nothing is shared, so there is nothing
  to lock and nothing that can change while it is being written.
- **`static_assert`.** A message queue copies bytes. The assert stops someone adding a member later
  that cannot be copied that way.
- **`K_NO_WAIT`.** When the queue is full, the report is dropped and said to be dropped. A late command
  is worse than a missing report.

## Cost

The solution builds to 26 364 bytes of flash and 6 874 bytes of RAM. The starting point uses 26 108 and
5 382. Most of the extra RAM is the new thread's stack: a thread is not free.

## Common mistakes

| Mistake | What the check shows |
| --- | --- |
| Send the command first, then write the report, still in one thread | On time with a 300 ms report, then `lockstep lost at step 6` with a 12 s one |
| Wait for room with `K_FOREVER` | `lockstep lost` once the queue has filled up (step 15 with a queue of one) |
| Give the reporter a priority more urgent than `main` | `the command for step 5 left 300.4 ms after its release` |
| Share the live readings and commands instead of copying them | The slow reporter prints a later step than the one it was asked for |

The first one is worth a minute. Reordering the two lines looks like a fix, and every normal run agrees.
It only moves the lateness to the next step, where it stays hidden while the report is shorter than the
time left over.

## Expected result

5/5.
