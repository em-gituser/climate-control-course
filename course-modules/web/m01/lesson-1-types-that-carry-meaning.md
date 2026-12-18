---
title: "Lesson 1: Types that carry meaning"
description: Strong unit types, constexpr, concepts, and what they compile to.
---

Here is a line that builds without a warning with `-Wall -Wextra -Werror`:

```cpp
const bool humid = r.temp_mc > config.rh_limit_permille;
```

It compares thousandths of a degree with per mille. Both are `int`, so the compiler has nothing to
say. The house would simply think it is very humid all the time.

## A type per quantity

Take the two gas readings. CO2 arrives in parts per million and NH3 in parts per billion. A thousand
fold difference, and the same `int`.

```cpp
class Ppm {
public:
    constexpr explicit Ppm(int value) : value_{value} {}
    [[nodiscard]] constexpr int value() const { return value_; }
    constexpr auto operator<=>(const Ppm&) const = default;

private:
    int value_;
};
```

`Ppb` is the same with another name. That is enough to change what compiles:

| Expression | Result |
| --- | --- |
| `Ppm{3000} < Ppm{3200}` | Compiles |
| `Ppm{3000} < Ppb{20000}` | Error: no such comparison |
| `Ppm limit = 3000;` | Error: the constructor is `explicit` |
| `int n = limit;` | Error: there is no conversion back |

`explicit` stops a number turning into a quantity by accident. Leaving out a conversion operator
stops it turning back. The only conversion between the two units is the one you write:

```cpp
constexpr Ppb to_ppb(Ppm p) { return Ppb{p.value() * 1000}; }
```

`climate::Permille` in `lib/climate/include/climate/types.hpp` already works this way, and it also
clamps to 0..1000. Clamp what you command. Do not clamp what you measure: an impossible reading is
information.

## Do the work at compile time

A `constexpr` function can run while the code compiles. `static_assert` then turns a rule into a
build error:

```cpp
static_assert(to_ppb(Ppm{20}) == Ppb{20'000});
```

`consteval` goes further: the function can **only** run at compile time. It suits literals:

```cpp
consteval Ppm operator""_ppm(unsigned long long value) {
    return Ppm{static_cast<int>(value)};
}

constexpr Ppm kCo2Limit = 3'000_ppm;
```

## Concepts: say what a template needs

This function should work for any quantity, and never for a bare number:

```cpp
template <typename T>
concept Quantity = std::totally_ordered<T> && std::is_trivially_copyable_v<T> && requires(T q) {
    { q.value() } -> std::same_as<int>;
};

// How far a reading is above its limit, never below zero
template <Quantity Q>
constexpr int excess(Q reading, Q limit) {
    return reading > limit ? reading.value() - limit.value() : 0;
}
```

Both arguments are `Q`, so `excess(Ppm, Ppb)` does not compile. `excess(3200, 3000)` does not either,
and the compiler says why:

```
note: constraints not satisfied
  required for the satisfaction of 'Quantity<Q>' [with Q = int]
note: the required expression 'q.value()' is invalid
```

Without the concept, a template error points somewhere inside the body. With it, the error points at
the promise you broke.

## What does it compile to?

"Zero cost" is a claim. Check it. These are the instructions from the course compiler
(`arm-zephyr-eabi-g++` 14.3, Cortex-M4, `-Os`, as the firmware is built).

Arithmetic first. `to_ppb(a).value()` against `a * 1000` on an `int`:

```
mov   r3, #1000
muls  r0, r3, r0
bx    lr
```

Both give exactly this. The class is gone.

Now comparison. `a > b` on two `int`s:

```
cmp   r0, r1
ite   le
movle r0, #0
movgt r0, #1
bx    lr
```

The same on two `Ppm`, through the defaulted `<=>`:

```
cmp   r0, r1
beq   .L8
ite   ge
movge r0, #1
movlt r0, #-1
.L6:
subs  r3, r0, #1
rsbs  r0, r3, #0
adcs  r0, r0, r3
bx    lr
.L8:
movs  r0, #0
b     .L6
```

`a > b` is rewritten as `(a <=> b) > 0`, and at `-Os` this compiler builds the three way result and
then tests it. At `-O2` the two are identical. In a hot path, add the operator you use:

```cpp
friend constexpr bool operator>(Ppm a, Ppm b) { return a.value_ > b.value_; }
```

It is preferred over the rewritten form, and the four instructions come back. A few bytes rarely
matter. Knowing how to look always does:

```sh
arm-zephyr-eabi-g++ -std=c++20 -Os -mcpu=cortex-m4 -mthumb -S -o - file.cpp
```

The compiler is under `$ZEPHYR_SDK_INSTALL_DIR/gnu/arm-zephyr-eabi/bin/`.

## Pitfalls

**An alias is not a type.** `using Ppm = int;` documents and checks nothing.

**A public constructor hides the unit.** `Ppm{limit}` reads fine even when `limit` is in ppb. A named
factory such as `from_ppm(limit)` puts the unit where the number is.

**Points and differences.** You can subtract two temperatures. Adding them means nothing. Define only
the operators that have a meaning.

## Exercise

Do the mid-module exercise: `course-modules/exercises/m01-mid/README.md`. You will give temperature
and humidity their own types, and the compiler will check the controller for you.
