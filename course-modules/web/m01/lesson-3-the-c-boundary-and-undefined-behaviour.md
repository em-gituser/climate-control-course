---
title: "Lesson 3: The C boundary and undefined behaviour"
description: extern "C", callbacks, what the compiler may assume, and how to catch it.
---

Your C++ lives in a C world. Zephyr is C, vendor libraries are C, and yesterday's module is C. At that
edge the types stop helping, so keep the edge thin.

## Two directions

**C++ calling C** usually just works, when the header says it is C:

```c
#ifdef __cplusplus
extern "C" {
#endif
int sensor_put(int id, int value);
#ifdef __cplusplus
}
#endif
```

**C calling C++** needs the same promise on your side. The simulator loads the house model from
Python through this interface, in `plant/src/barn_c.cpp`:

```cpp
extern "C" {

barn::Barn* barn_create() { return new barn::Barn{}; }

void barn_destroy(barn::Barn* model) { delete model; }

// step and read follow

}  // extern "C"
```

`extern "C"` turns off name mangling, so there is no overloading and no templates across the line.
Pass plain data and pointers. (This file uses `new` because it runs on your computer, not on the
chip.)

## Callbacks and `void*`

C has no member functions. It takes a function and a `void*` that it hands back to you. A static
member does the translation:

```cpp
class ByteCounter {
public:
    void start(const device* uart) {
        uart_irq_callback_user_data_set(uart, &ByteCounter::on_interrupt, this);
        uart_irq_rx_enable(uart);
    }

private:
    static void on_interrupt(const device* uart, void* self) {
        static_cast<ByteCounter*>(self)->receive(uart);
    }

    void receive(const device* uart) {
        unsigned char byte = 0;
        uart_irq_update(uart);
        while (uart_irq_rx_ready(uart) > 0 && uart_fifo_read(uart, &byte, 1) == 1) {
            ++count_;
        }
    }

    unsigned count_ = 0;
};
```

The cast is safe only because `start` passed `this`. Keep the two together. The object must also live
as long as the callback can fire, so do not put it on a stack that unwinds.

## Turn bare data into types at the door

`parse_sensor_line` takes characters and returns a `SensorFrame` or nothing. Everything after it
works with checked data. That is the pattern: convert and check once, at the edge.

## Undefined behaviour

Some mistakes have no defined result. The compiler is allowed to assume they never happen, and it
uses that to remove code. Here is an overflow check that looks reasonable:

```cpp
bool will_overflow(int total) { return total + 100 < total; }
```

Signed overflow is undefined, so `total + 100 < total` "cannot" be true. The course compiler, at
`-Os`, builds the whole function as:

```
movs r0, #0
bx   lr
```

It always returns false. Ask the question without overflowing:

```cpp
bool will_overflow(int total) { return total > INT_MAX - 100; }
```

This one compiles to a real comparison.

The ones that bite firmware most often:

| Mistake | Typical story | Defence |
| --- | --- | --- |
| Index past the end | `>` where `>=` was meant | `std::array` with a count, range-for, sanitizers |
| Signed overflow | A running sum or a time in milliseconds | Check first, or widen the type |
| Uninitialised value | A new struct member | Default member initialisers |
| Use after its lifetime | A `string_view` of a local `std::string` | Return values, not views |
| Reading one type as another | Casting a byte buffer to a `struct` | `std::bit_cast` or `memcpy` |

## Catch it on your computer

The code in `lib/` has no hardware in it, so it runs under sanitizers on your machine:

```sh
g++ -std=c++20 -g -fsanitize=address,undefined file.cpp && ./a.out
```

They name the line:

```
runtime error: signed integer overflow: 100 + 2147483600 cannot be represented in type 'int'
ERROR: AddressSanitizer: heap-use-after-free
```

The second one came from returning a `std::string_view` of a local string. The compiler gave no
warning for it with `-Wall -Wextra`.

A sanitizer only finds what a test runs. This is why the control code is kept off the hardware, and
why the unit tests in `tests/unit/` are built with both sanitizers.

## Pitfalls

**A clean build proves little.** Warnings catch some mistakes, types more, tests with sanitizers more
again. None of them catches everything.

**"It works on the board."** Undefined behaviour often works until the compiler version or an option
changes.

## Exercise

Do the end of module exercise: `course-modules/exercises/m01-end/README.md`. You inherit a C sensor
module that builds cleanly and is wrong, and you replace it with one where those mistakes cannot be
written.
