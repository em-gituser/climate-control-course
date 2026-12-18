---
title: "Lesson 3: Locks and priority inversion"
description: Mutexes, ownership, priority inheritance and reading a scheduler trace.
---

In 1997 the Mars Pathfinder lander kept resetting itself on the surface of Mars. The cause was a high
priority task waiting for a lock held by a low priority one, while other work kept that one off the CPU.
The fix was to switch on priority inheritance for the lock.

## Why lock at all

`sum += value` is a read, an add and a write. A thread preempted between them writes back a stale total.
Whatever two threads change, one lock must guard. The RAII lock from Module 1 does it:

```cpp
K_MUTEX_DEFINE(totals_lock);
Totals totals{};

void add(int value) {
    const MutexLock lock{totals_lock};
    totals.sum += value;
    ++totals.count;
}

void report() {
    Totals copy{};
    {
        const MutexLock lock{totals_lock};
        copy = totals;
    }
    // slow work on the copy, with the lock free
    printk("count=%u sum=%lld\n", copy.count, copy.sum);
}
```

Look at `report()`. The lock covers the copy and nothing else. Whatever you do while holding a lock, you
make everyone else wait for.

## A semaphore is not a mutex

A semaphore with a limit of 1 will also keep two threads apart. The difference is ownership.

| | Semaphore | Mutex |
| --- | --- | --- |
| Has an owner | No, anyone can give it | Yes, only the owner unlocks it |
| Priority inheritance | No | Yes |
| From an interrupt | `give`, and `take` with `K_NO_WAIT` | No |
| Lock it twice in one thread | The second take waits | Allowed, unlock as often |

Use a semaphore to signal and a mutex to protect.

## Priority inversion

Take three threads. High and Low share a lock. Medium shares nothing.

1. Low takes the lock.
2. High becomes ready, preempts Low, asks for the lock and waits.
3. Medium becomes ready. It is more urgent than Low, so it runs.
4. High now waits for Medium, however long Medium takes.

High is waiting for a thread that it has no connection with. Nothing limits how long, because any thread
between the two priorities can join in.

## Priority inheritance

A mutex knows who owns it. While a more urgent thread waits, the kernel runs the owner at the waiter's
priority, so nothing in between can preempt it. We gave a lock to a thread of priority 10 and let one of
priority 2 ask for it:

| Lock | Owner before | While the other waits | After release |
| --- | --- | --- | --- |
| Binary semaphore | 10 | 10 | 10 |
| `k_mutex` | 10 | **2** | 10 |

Inheritance limits the wait to the time the owner still needs. It does not shorten that time. Keep the
locked part small as well.

## See it

Guessing at scheduling problems wastes days. Zephyr can call your code on every context switch:

```ini
CONFIG_TRACING=y
CONFIG_TRACING_USER=y
CONFIG_THREAD_NAME=y
```

```cpp
extern "C" void sys_trace_thread_switched_in_user(void) {
    // note the time and the thread; print it later, not here
}
```

The course's `trace.cpp` records the time, the thread and its priority at that moment, and prints them
after the command has gone:

```
trace: step=3 t=10 thread=control prio=2
trace: step=3 t=38 thread=analytics prio=6
```

`t` is in microseconds from the release of the control period. Here the control thread got the CPU and
had lost it again 28 microseconds later, with its work not done. The priority is the one the thread had
at that moment, so an inherited priority shows.

Printing inside the hook would change the timing you are trying to see. Store first, print later. Zephyr
also has ready made trace formats, CTF and SEGGER SystemView, for a graphical timeline.

## Pitfalls

**A semaphore used as a lock.** It works in testing and inverts in the field.

**Slow work inside the lock.** Printing, flash and displays belong outside.

**Two locks in two orders.** Each thread holds one and waits for the other. Module 3 takes this up.

**Raising priorities until the symptom stops.** The dependency is still there.
