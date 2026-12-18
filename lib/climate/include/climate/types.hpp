// Values shared by the controller and the serial link.
#pragma once

#include <algorithm>
#include <compare>

namespace climate {

// Actuator command in thousandths of full scale, always within 0..1000.
class Permille {
public:
    constexpr explicit Permille(int value) : value_{std::clamp(value, 0, 1000)} {}
    [[nodiscard]] constexpr int value() const { return value_; }
    constexpr auto operator<=>(const Permille&) const = default;

private:
    int value_;
};

struct SensorReadings {
    int temp_mc;      // air temperature, thousandths of a degree C
    int rh_permille;  // relative humidity
    int co2_ppm;
    int nh3_ppb;
};

struct Commands {
    Permille heater{0};
    Permille fan{0};
    Permille cooling{0};
};

}  // namespace climate
