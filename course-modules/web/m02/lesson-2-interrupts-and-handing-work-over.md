---
title: "Lesson 2: Interrupts and handing work over"
description: Deferred work, semaphores, message queues and zbus.
---

An interrupt handler runs the moment something happens, ahead of every thread. That makes it the wrong
place to do anything slow. Its job is to take what cannot wait and hand the rest to a thread.

## Rules for an interrupt handler

- Never wait. Pass `K_NO_WAIT` to anything that takes a timeout.
- Be short. Every thread is stopped while you run.
- Do not use a mutex. An interrupt cannot own one.

A `k_timer` expiry function is an interrupt handler too. The same rules apply to it.

## Wake a thread: the semaphore

A semaphore is a counter with a waiting line. Giving adds one. Taking removes one, or waits until there
is one to remove.

```cpp
K_SEM_DEFINE(data_ready, 0, 1);

void on_data_timer(k_timer*) { k_sem_give(&data_ready); }  // runs in an interrupt
K_TIMER_DEFINE(data_timer, on_data_timer, nullptr);

void consumer(void*, void*, void*) {
    while (k_sem_take(&data_ready, K_FOREVER) == 0) {
        process();
    }
}
```

The last number of `K_SEM_DEFINE` is the limit. A semaphore with a limit of 2 given three times holds 2,
and the third give is lost without an error. Use a semaphore for "something happened", not to count
things you cannot afford to lose.

Taking an empty semaphore returns `-EBUSY` with `K_NO_WAIT`, and `-EAGAIN` when a timeout runs out.

## Borrow a thread: the work queue

For a small job, you do not need a thread of your own:

```cpp
void flush_log(k_work*) { /* ... */ }
K_WORK_DEFINE(flush_work, flush_log);

void on_flush_timer(k_timer*) { k_work_submit(&flush_work); }  // interrupt
```

`flush_log` runs in the system work queue thread. That thread has priority -1, so it is **cooperative**:
while your handler runs, your control thread cannot preempt it. Keep handlers short, or start a work
queue of your own at a priority you choose.

## Pass data: the message queue

```cpp
struct Sample {
    std::uint32_t cycles;
    int value;
};
static_assert(std::is_trivially_copyable_v<Sample>);
K_MSGQ_DEFINE(samples, sizeof(Sample), 8, alignof(Sample));

void on_sample_timer(k_timer*) {  // interrupt
    const Sample sample{k_cycle_get_32(), 1};
    if (k_msgq_put(&samples, &sample, K_NO_WAIT) != 0) {
        ++dropped;
    }
}
```

The queue **copies** the message in and copies it out again, so the sender and the receiver never share
it. It copies bytes, hence the `static_assert`. It holds a fixed number of messages, and putting into a
full queue without waiting returns `-ENOMSG`. Decide what full means before it happens. Here the sample
is counted as dropped.

## Publish to whoever cares: zbus

With zbus the sender names a channel, not a receiver. It needs `CONFIG_ZBUS=y`.

```cpp
struct Air {
    int temp_mc;
};

void on_air(const zbus_channel* chan) {
    const auto* air = static_cast<const Air*>(zbus_chan_const_msg(chan));
    printk("listener: temp=%d\n", air->temp_mc);
}

ZBUS_LISTENER_DEFINE(air_listener, on_air);
ZBUS_SUBSCRIBER_DEFINE(air_subscriber, 4);
ZBUS_CHAN_DEFINE(air_chan, Air, nullptr, nullptr, ZBUS_OBSERVERS(air_listener, air_subscriber),
                 ZBUS_MSG_INIT(0));

void logger(void*, void*, void*) {
    const zbus_channel* chan = nullptr;
    while (zbus_sub_wait(&air_subscriber, &chan, K_FOREVER) == 0) {
        Air air{};
        if (zbus_chan_read(chan, &air, K_MSEC(10)) == 0) {
            printk("logger: temp=%d\n", air.temp_mc);
        }
    }
}

int publish(int temp_mc) {
    const Air air{temp_mc};
    return zbus_chan_pub(&air_chan, &air, K_MSEC(10));
}
```

The two kinds of observer behave very differently:

- A **listener** is a function call inside `zbus_chan_pub`, in the publisher's thread. A slow listener
  makes the publisher slow.
- A **subscriber** is told that the channel changed, and reads it later. It reads the **latest** value.

We published 21000 and then 22000 before the subscriber could run. It was told twice and read 22000 both
times. The first value was gone. That is right for "what is the temperature now" and wrong for a log.
When every message counts, use a message queue, or a zbus message subscriber, which receives its own
copy of each one.

## Which one?

| You want to | Use |
| --- | --- |
| Say that something happened | A semaphore |
| Run a short job later | A work queue |
| Give each item to one receiver, in order | A message queue |
| Share the newest value with several parts of the program | A zbus channel |

## Pitfalls

**Waiting in an interrupt.** It has no thread to put to sleep.

**Sharing a pointer to something that changes.** By the time it is read, it says something else.

**Ignoring the return value.** A full queue and a timeout are both normal events.

## Exercise

Do the mid-module exercise: `course-modules/exercises/m02-mid/README.md`. A slow report is making the
control loop late. Get it out of the way.
