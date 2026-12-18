# Solution: replace the C sensor module

## What was wrong

| Fault | Effect | Why C allowed it |
| --- | --- | --- |
| `next[id] > SENSOR_WINDOW` should be `>=` | The fifth value of one channel lands in the next channel's window, and NH3's lands outside the array | An array index is not checked |
| Always divides by 4 | One reading of 20 000 comes out as 5 000 | "How many are there" lives in the programmer's head |
| `sensor_put`'s result is ignored | A reading of 150 C is dropped silently and the old average is sent on as if fresh | Ignoring a return value is normal C |
| A frame goes in value by value | The good half of a bad frame still moves the averages | Nothing ties the four together |
| Channels are `int`s | `sensor_get(SENSOR_RH)` where temperature was meant compiles | Every `int` is a valid `int` |

The sanitizer finds the first one at once:

```
sensor.c:18:15: runtime error: index 4 out of bounds for type 'int [4]'
```

## The design

```cpp
template <Channel C>
class Sample {
public:
    [[nodiscard]] static etl::expected<Sample, RangeError> make(int raw);
    [[nodiscard]] constexpr int value() const { return value_; }

private:
    constexpr explicit Sample(int value) : value_{value} {}
    int value_;
};
```

- **Parse, do not validate.** The check happens once, and its result is a different type. A filter
  that takes `Sample<C>` cannot be handed an unchecked number.
- **The channel is part of the type**, so `Sample<Channel::humidity>` does not go into a temperature
  filter.
- **Limits are chosen by name** in a `constexpr` `switch`, and `static_assert` checks them as the
  code compiles. No table row can sit against the wrong channel.
- **`MovingAverage` owns a `std::array` and a count.** It divides by the count.
- **`Conditioner` makes all four samples before pushing any.**
- **The error is a value.** `[[nodiscard]]` and `etl::expected` mean the caller has to do something
  with it to get the readings at all. In `main.cpp`, a refused frame becomes "no reading".

## Cost

25 920 bytes of flash against 25 604 for the C version. The difference pays for the refusal message,
the whole-frame check and the error values, inside the 26 112 budget.

## Common mistakes

| Mistake | What you see |
| --- | --- |
| Porting the loop, including the divide by four | The behaviour test fails on the first result |
| Clamping a bad value into range | The node never goes safe |
| Logging a refusal and using the old readings | The node never goes safe |
| A public constructor on `Sample` | The compile check accepts `Sample<...> s{999999}` |
| `static` arrays inside the class | Two conditioners share one history |

## Expected result

6/6, and 17 unit tests if you add the three in the solution's `test_conditioning.cpp`.
