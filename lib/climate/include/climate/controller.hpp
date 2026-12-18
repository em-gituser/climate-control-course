// A deliberately simple proportional controller. It holds a little below the temperature setpoint
// because it has no integral action; Module 5 replaces it with a proper PID.
#pragma once

#include <algorithm>
#include <optional>

#include "climate/slew_limiter.hpp"
#include "climate/types.hpp"

namespace climate {

struct ControllerConfig {
    int temp_setpoint_mc = 24'000;
    int co2_limit_ppm = 3'000;
    int nh3_limit_ppb = 20'000;
    int rh_limit_permille = 700;
    Permille min_fan{150};    // ventilation floor, never lower in normal running
    Permille safe_fan{300};   // used when there is no trustworthy reading
    Permille max_step{50};    // largest actuator move per control step
    unsigned max_missed = 3;  // consecutive missing readings before safe mode
};

class Controller {
public:
    explicit Controller(const ControllerConfig& config = {})
        : config_{config},
          heater_{config.max_step},
          fan_{config.max_step},
          cooling_{config.max_step} {}

    // Call once per control step. Pass nothing when no fresh reading arrived.
    Commands update(const std::optional<SensorReadings>& readings) {
        if (readings) {
            missed_ = 0;
            safe_ = false;
            target_ = demand(*readings);
        } else if (safe_ || ++missed_ >= config_.max_missed) {
            safe_ = true;
            target_ = Commands{Permille{0}, config_.safe_fan, Permille{0}};
        }
        return {heater_.step(target_.heater), fan_.step(target_.fan),
                cooling_.step(target_.cooling)};
    }

    [[nodiscard]] bool safe() const { return safe_; }

private:
    [[nodiscard]] Commands demand(const SensorReadings& r) const {
        const int error_mc = r.temp_mc - config_.temp_setpoint_mc;  // positive when too warm

        // 250 permille of heat for each degree below the setpoint
        const Permille heater{-error_mc / 4};

        // Fresh air removes heat, gas and moisture, so the largest demand wins
        const int for_heat = (error_mc - 1'000) / 5;
        const int for_co2 = r.co2_ppm - config_.co2_limit_ppm;
        const int for_nh3 = (r.nh3_ppb - config_.nh3_limit_ppb) / 20;
        const int for_rh = (r.rh_permille - config_.rh_limit_permille) * 2;
        const int extra = std::max({0, for_heat, for_co2, for_nh3, for_rh});
        const Permille fan{config_.min_fan.value() + extra};

        // Cooling pads only when well above the setpoint and the air is not already humid
        const bool humid = r.rh_permille > 800;
        const Permille cooling{humid ? 0 : (error_mc - 4'000) / 4};

        return {heater, fan, cooling};
    }

    ControllerConfig config_;
    SlewLimiter heater_;
    SlewLimiter fan_;
    SlewLimiter cooling_;
    Commands target_{Permille{0}, config_.safe_fan, Permille{0}};
    unsigned missed_ = 0;
    bool safe_ = true;  // until the first reading arrives
};

}  // namespace climate
