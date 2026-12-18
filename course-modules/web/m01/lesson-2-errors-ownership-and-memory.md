---
title: "Lesson 2: Errors, ownership and memory"
description: No exceptions, no RTTI, no heap, and what to use instead.
---

Firmware has to say what happens when something goes wrong, and it has to still be working a year from
now. That rules some of C++ out, and leaves better tools behind.

## What is switched off

The course build has no exceptions and no RTTI. Both are Zephyr's defaults:

```
error: exception handling disabled, use '-fexceptions' to enable
error: 'dynamic_cast' not permitted with '-fno-rtti'
```

Exceptions need unwind tables and make the time of a failure hard to bound. RTTI stores type
information you rarely need on a controller. Virtual functions still work.

## Errors as values

A function that can fail should return either the result or the reason. `etl::expected` does that.
Here it parses a temperature setpoint typed by an operator:

```cpp
enum class SetpointError { not_a_number, out_of_range };

// A temperature setpoint typed by an operator, in thousandths of a degree C
etl::expected<int, SetpointError> parse_setpoint(std::string_view text) {
    int mc = 0;
    const char* const end = text.data() + text.size();
    const auto [next, error] = std::from_chars(text.data(), end, mc);
    if (error != std::errc{} || next != end) {
        return etl::unexpected<SetpointError>{SetpointError::not_a_number};
    }
    if (mc < 10'000 || mc > 35'000) {
        return etl::unexpected<SetpointError>{SetpointError::out_of_range};
    }
    return mc;
}
```

The caller cannot reach the number without going past the question "did it work?":

```cpp
const auto setpoint = parse_setpoint(text);
if (setpoint) {
    use(setpoint.value());
} else {
    report(setpoint.error());
}
```

`std::optional` says only "nothing". Use it when the reason does not matter, as
`parse_sensor_line` does for a damaged line.

`std::from_chars` needs no heap, no locale and no terminating zero. The check `next != end` matters:
without it, `"24x"` is read as 24.

## Views, not pointer and length

`std::span` carries a pointer and a length together, so they cannot disagree:

```cpp
int mean(std::span<const int> values) {
    if (values.empty()) {
        return 0;
    }
    int sum = 0;
    for (const int value : values) {
        sum += value;
    }
    return sum / static_cast<int>(values.size());
}
```

It accepts a C array, a `std::array` or part of either, and copies nothing. A span does not own its
data. It must not outlive it.

## RAII: release by leaving

Every lock needs an unlock on every path out, including the early `return` added next year. Put the
unlock in a destructor:

```cpp
class MutexLock {
public:
    explicit MutexLock(k_mutex& mutex) : mutex_{mutex} { k_mutex_lock(&mutex_, K_FOREVER); }
    ~MutexLock() { k_mutex_unlock(&mutex_); }
    MutexLock(const MutexLock&) = delete;
    MutexLock& operator=(const MutexLock&) = delete;

private:
    k_mutex& mutex_;
};
```

```cpp
void add(int amount) {
    const MutexLock lock{total_lock};
    total += amount;
}
```

The same shape holds an output active for exactly as long as a scope (this one needs `CONFIG_GPIO=y`):

```cpp
class PinActive {
public:
    explicit PinActive(const gpio_dt_spec& pin) : pin_{pin} { gpio_pin_set_dt(&pin_, 1); }
    ~PinActive() { gpio_pin_set_dt(&pin_, 0); }
    PinActive(const PinActive&) = delete;
    PinActive& operator=(const PinActive&) = delete;

private:
    const gpio_dt_spec& pin_;
};
```

Deleting the copy operations matters. A copied lock unlocks twice.

## No heap, and proving it

A heap that works today can fail after weeks, when it is too broken up to give you one block. The
course rule is simple: no heap.

`CONFIG_HEAP_MEM_POOL_SIZE=0` looks like it does that. It only removes the **kernel** heap. The C
library has its own, and by default it takes all the RAM that is left. With the kernel heap at zero,
`malloc` and `new` still hand out memory. So `app/prj.conf` sets both:

```ini
CONFIG_HEAP_MEM_POOL_SIZE=0
CONFIG_COMMON_LIBC_MALLOC_ARENA_SIZE=0
```

What happens now when something asks? We ran it on the simulated board:

| Call | Result |
| --- | --- |
| `std::malloc(4)` | Returns a null pointer |
| `new int` | `abort()`, then a kernel panic |
| `new (std::nothrow) int` | `abort()` too |

The last line is not what standard C++ leads you to expect. In this toolchain the `nothrow` form calls the ordinary one, and with
no exceptions the ordinary one can only stop the system. Do not count on getting a null pointer back.

Better than failing at run time is not linking an allocator at all. Ask the image:

```sh
$ZEPHYR_SDK_INSTALL_DIR/gnu/arm-zephyr-eabi/bin/arm-zephyr-eabi-nm -C build/zephyr/zephyr.elf \
    | grep -E " (malloc|operator new.*)$"
```

The course firmware prints nothing.

## Containers without a heap

`std::vector` and `std::string` allocate. Use `std::array` for a fixed count, and ETL for a count
that varies up to a limit you choose:

```cpp
etl::vector<int, 8> events;  // room for eight, all inside the object
events.push_back(3);
if (!events.full()) {
    events.push_back(4);
}
```

Decide what a full container means before it happens.

## Pitfalls

**Ignoring the result.** Mark functions that can fail `[[nodiscard]]`, and keep `-Werror`.

**Calling `value()` without looking.** Without exceptions there is nothing to catch.

**A span or `string_view` of something temporary.** It points at memory that has gone. Lesson 3 shows
what that looks like.
