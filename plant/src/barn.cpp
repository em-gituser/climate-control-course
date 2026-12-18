#include "barn/barn.hpp"

#include <algorithm>
#include <cmath>

namespace barn {
namespace {

constexpr double kVolume = 3000.0;                                       // m3
constexpr double kAirDensity = 1.2;                                      // kg/m3
constexpr double kAirHeat = 1005.0;                                      // J/(kg K)
constexpr double kThermalMass = 2.0 * kAirDensity * kAirHeat * kVolume;  // air plus fabric, J/K
constexpr double kEnvelope = 1500.0;   // heat loss through walls, W/K
constexpr double kInfiltration = 0.5;  // m3/s with fans off
constexpr double kFanFlow = 40.0;      // m3/s at full speed

constexpr double kBirdHeat = 130'000.0;  // W, sensible
constexpr double kBirdWater = 0.035;     // kg/s
constexpr double kBirdCo2 = 0.0125;      // m3/s
constexpr double kLitterNh3 = 1.2e-4;    // m3/s

constexpr double kHeaterPower = 200'000.0;  // W, direct-fired gas, so it also adds gas and water
constexpr double kHeaterCo2 = 0.007;        // m3/s at full output
constexpr double kHeaterWater = 0.007;      // kg/s at full output

constexpr double kOutsideCo2 = 420.0;    // ppm
constexpr double kPadEfficiency = 0.75;  // of the gap between dry and wet bulb
constexpr double kLatentHeat = 2.45e6;   // J/kg
constexpr double kPressure = 101'325.0;  // Pa

double saturation_pressure(double temp_c) {  // Magnus formula, Pa
    return 610.94 * std::exp(17.625 * temp_c / (temp_c + 243.04));
}

// Wet-bulb temperature, Stull's approximation (relative humidity 0 to 1).
double wet_bulb(double temp_c, double rh) {
    const double pc = rh * 100.0;
    return temp_c * std::atan(0.151977 * std::sqrt(pc + 8.313659)) + std::atan(temp_c + pc) -
           std::atan(pc - 1.676331) + 0.00391838 * std::pow(pc, 1.5) * std::atan(0.023101 * pc) -
           4.686035;
}

}  // namespace

double relative_humidity(double temp_c, double w) {
    const double vapour = w * kPressure / (0.62198 + w);
    return std::clamp(vapour / saturation_pressure(temp_c), 0.0, 1.0);
}

double humidity_ratio(double temp_c, double rh) {
    const double vapour = rh * saturation_pressure(temp_c);
    return 0.62198 * vapour / (kPressure - vapour);
}

void Barn::step(const Inputs& in, double dt_s) {
    const double heater = std::clamp(in.heater, 0.0, 1.0);
    const double fan = std::clamp(in.fan, 0.0, 1.0);
    const double cooling = std::clamp(in.cooling, 0.0, 1.0);
    const double flow = kInfiltration + fan * kFanFlow;

    // Cooling pads lower the temperature of the incoming air and add water to it
    const double drop = cooling * kPadEfficiency *
                        std::max(0.0, weather_.temp_c - wet_bulb(weather_.temp_c, weather_.rh));
    const double inlet_temp = weather_.temp_c - drop;
    const double inlet_water =
        humidity_ratio(weather_.temp_c, weather_.rh) + kAirHeat * drop / kLatentHeat;

    const State s = state_;
    const double heat = kBirdHeat + heater * kHeaterPower -
                        kAirDensity * kAirHeat * flow * (s.temp_c - inlet_temp) -
                        kEnvelope * (s.temp_c - weather_.temp_c);
    const double water = kBirdWater + water_leak_ + heater * kHeaterWater +
                         kAirDensity * flow * (inlet_water - s.humidity_ratio);
    const double co2 = (kBirdCo2 + heater * kHeaterCo2) * 1e6 + flow * (kOutsideCo2 - s.co2_ppm);
    const double nh3 = kLitterNh3 * 1e6 - flow * s.nh3_ppm;

    state_.temp_c += dt_s * heat / kThermalMass;
    state_.humidity_ratio += dt_s * water / (kAirDensity * kVolume);
    state_.co2_ppm += dt_s * co2 / kVolume;
    state_.nh3_ppm += dt_s * nh3 / kVolume;

    // Water above saturation condenses out
    state_.humidity_ratio = std::min(state_.humidity_ratio, humidity_ratio(state_.temp_c, 1.0));
}

}  // namespace barn
