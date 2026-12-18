# Solution: the priority inversion

## What happened

Step 3 of the starting point:

```
trace: step=3 t=-9992 thread=recorder prio=10
trace: step=3 t=-4992 thread=analytics prio=6
trace: step=3 t=0 mark=release
trace: step=3 t=10 thread=control prio=2
trace: step=3 t=38 thread=analytics prio=6
trace: step=3 t=295061 thread=recorder prio=10
trace: step=3 t=310135 thread=control prio=2
trace: step=3 t=310222 mark=sent
```

1. The recorder takes the semaphore and starts its 20 ms write.
2. Analytics preempts it, 5 ms in.
3. Control is released, asks for the semaphore and has to wait.
4. The CPU goes back to **analytics**, which has nothing to do with the history. It runs for 295 ms.
5. Only then does the recorder finish and give the semaphore back.

The most urgent thread waited for a less urgent one that it shares nothing with. That is priority
inversion, and its length is set by whatever happens to be in the middle.

## The two fixes

**A mutex instead of a semaphore.** A mutex has an owner. When a more urgent thread waits for it, Zephyr
raises the owner to the waiter's priority, so analytics can no longer get in between. This is priority
inheritance.

```cpp
K_MUTEX_DEFINE(lock);
```

**A shorter critical section.** The recorder only needs the lock while it copies the records out:

```cpp
k_mutex_lock(&shared::lock, K_FOREVER);
const std::size_t count = shared::records.take_all(batch);
k_mutex_unlock(&shared::lock);
history::store(batch, count);
```

## The proof

```
trace: step=3 t=0 mark=release
trace: step=3 t=10 thread=control prio=2
trace: step=3 t=115 mark=sent
```

With one access to the history slowed to 20 ms, the lock is held long enough to see inheritance work:

```
trace: step=3 t=10 thread=control prio=2
trace: step=3 t=39 thread=recorder prio=2
trace: step=3 t=15073 thread=control prio=2
trace: step=3 t=35148 mark=sent
```

The recorder runs at priority **2** for the 15 ms it still needs, and analytics stays out.

## The analysis

The response time of a task is the smallest `R` with

```
R = C + B + sum over more urgent tasks j of ceil(R / Tj) * Cj
```

where `C` is its own cost, `B` its blocking, and `T` a period. `solution.patch` has the code: start with
`R = C + B`, put it into the right hand side, and repeat until it stops growing or passes the period.

## Common mistakes

| Mistake | What the check shows |
| --- | --- |
| A mutex, but `store()` still inside the lock | `the command for step 1 left 15.4 ms after its release` |
| A shorter critical section, but still a semaphore | Passes normally, then analytics runs while control waits once an access takes 20 ms |
| Forgetting `blocking_us` in the analysis | `task set 2 gives 1,3,10, expected 2,4,10` |

The second one is the trap. It passes the normal run because the window has become too small to hit in
this test, not because it has gone.

Other designs can also pass, for example handing the records to the recorder through a message queue, so
that nothing is shared at all. If yours passes, it is a valid answer.

## Expected result

6/6. The solution uses 29 276 bytes of flash and 10 099 bytes of RAM.
