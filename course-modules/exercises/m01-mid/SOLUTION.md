# Solution: give quantities their own types

## The approach

Each quantity is a class around one `int`:

```cpp
class Temperature {
public:
    [[nodiscard]] static constexpr Temperature from_millicelsius(int mc) { return Temperature{mc}; }
    [[nodiscard]] constexpr int millicelsius() const { return mc_; }
    constexpr auto operator<=>(const Temperature&) const = default;

    friend constexpr TemperatureDelta operator-(Temperature a, Temperature b) {
        return TemperatureDelta{a.mc_ - b.mc_};
    }

private:
    constexpr explicit Temperature(int mc) : mc_{mc} {}
    int mc_;
};
```

- **A private constructor and a named factory.** The unit is written wherever a number turns into a
  quantity.
- **No conversion operator.** Getting the number back says which unit you want.
- **A separate difference type.** A temperature is a point; the gap between two is a length. The
  controller's `error` is a length, so this is where it gets its unit back.
- **No clamping in `Humidity`.** `Permille` clamps because it is a command we choose. A reading of
  140 % means a broken sensor, and hiding it would be worse than showing it.

Conversion from bare numbers happens in one place, `parse_sensor_line`. That is the boundary.

## Cost

The solution builds to 25 440 bytes of flash, exactly what the `int` version uses. That is a
measurement of this program, not a law: at `-Os` a comparison through a defaulted `<=>` can cost a few
instructions more than comparing two `int`s. Lesson 1 shows how to look.

## Common mistakes

| Mistake | What you see |
| --- | --- |
| `using Temperature = int;` | An alias is not a new type; every mix-up still compiles |
| A public `explicit` constructor | `Temperature{24000}` compiles, and the unit is invisible |
| `operator int()` for convenience | The types convert to `int` and mix again |
| `int` subtraction inside the controller, through two `millicelsius()` calls | It works, and the type system no longer checks that both are temperatures |

## Expected result

5/5. The house behaves as before: after 120 seconds the heater is at 60 %, the fan at 15 % and the
air at 21.6 C.
