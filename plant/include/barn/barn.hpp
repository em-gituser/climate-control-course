// A broiler house as one well-mixed volume of air. This is a teaching model with round-number
// parameters. It is not validated for housing real animals.
#pragma once

namespace barn {

struct Inputs {  // actuator positions, 0 to 1
    double heater;
    double fan;
    double cooling;
};

struct Weather {
    double temp_c = 2.0;  // a cold night
    double rh = 0.80;     // 0 to 1
};

struct State {
    double temp_c = 20.0;
    double humidity_ratio = 0.0087;  // kg of water per kg of dry air
    double co2_ppm = 1500.0;
    double nh3_ppm = 10.0;
};

// Relative humidity (0 to 1) from temperature and humidity ratio.
double relative_humidity(double temp_c, double humidity_ratio);
double humidity_ratio(double temp_c, double relative_humidity);

class Barn {
public:
    explicit Barn(const Weather& weather = {}, const State& initial = {})
        : weather_{weather}, state_{initial} {}

    // Advance by dt_s seconds with the actuators held still (forward Euler).
    void step(const Inputs& inputs, double dt_s);

    // Disturbances, for scenarios such as a cold night or a leaking drinker line
    void set_weather(const Weather& weather) { weather_ = weather; }
    void set_water_leak(double kg_per_s) { water_leak_ = kg_per_s; }  // evaporating into the air

    [[nodiscard]] const State& state() const { return state_; }

private:
    Weather weather_;
    State state_;
    double water_leak_ = 0.0;
};

}  // namespace barn
