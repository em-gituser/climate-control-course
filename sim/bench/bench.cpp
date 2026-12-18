// The controller from lib/, run against the house model on this computer: a whole night in well
// under a second. It steps exactly as the simulator does, one control step per second.
//
// Usage: bench <scenario>. Writes one CSV row per second to standard output.
#include <cstdio>
#include <optional>
#include <string_view>

#include "climate/controller.hpp"

namespace barn {
class Barn;
}

extern "C" {  // the same C interface the simulator uses, so that readings are rounded the same way
barn::Barn* barn_create();
void barn_destroy(barn::Barn* model);
void barn_step(barn::Barn* model, int heater, int fan, int cooling, double dt_s);
void barn_read(const barn::Barn* model, int* out);
void barn_weather(barn::Barn* model, double temp_c, double rh, double leak_g_s);
}

namespace {

struct Conditions {
    double outside_c;
    double leak_g_s;  // water from a leaking drinker line
};

// 6 C at dusk, falling to -4 C, and back up by morning
double night(double hours) {
    if (hours < 1) return 6;
    if (hours < 3) return 6 - 5 * (hours - 1);
    if (hours < 4) return -4;
    if (hours < 6) return -4 + 5 * (hours - 4);
    return 6;
}

double leak(double hours) { return hours >= 2 && hours < 5 ? 60 : 0; }

struct Scenario {
    std::string_view name;
    int seconds;
    Conditions (*at)(double hours);
};

constexpr Scenario kScenarios[] = {
    {"steady", 3600, [](double) { return Conditions{2, 0}; }},  // what the simulator uses
    {"night", 8 * 3600, [](double h) { return Conditions{night(h), 0}; }},
    {"leak", 8 * 3600, [](double h) { return Conditions{night(h), leak(h)}; }},
    {"mild-leak", 7 * 3600, [](double h) { return Conditions{6, leak(h)}; }},
    {"snap", 4 * 3600, [](double h) { return Conditions{h >= 1 && h < 2 ? -20.0 : 6.0, 0}; }},
    // Open loop, without the controller, for tuning
    {"step", 4 * 3600, [](double) { return Conditions{6, 0}; }},
    {"relay", 2 * 3600, [](double) { return Conditions{6, 0}; }},
};

// The P and I parts of the heating loop, for controllers that have one
template <typename C>
void print_terms(const C& controller) {
    if constexpr (requires { controller.heat_loop().integral(); }) {
        std::printf(",%.4f,%.4f", static_cast<double>(controller.heat_loop().proportional()),
                    static_cast<double>(controller.heat_loop().integral()));
    } else {
        std::printf(",,");
    }
}

}  // namespace

int main(int argc, char** argv) {
    const std::string_view wanted = argc > 1 ? argv[1] : "steady";
    const Scenario* scenario = nullptr;
    for (const Scenario& each : kScenarios) {
        if (each.name == wanted) scenario = &each;
    }
    if (scenario == nullptr) {
        std::fprintf(stderr, "unknown scenario. Known:");
        for (const Scenario& each : kScenarios) std::fprintf(stderr, " %s", each.name.data());
        std::fprintf(stderr, "\n");
        return 2;
    }

    climate::Controller controller;
    barn::Barn* const house = barn_create();
    std::optional<climate::SensorReadings> readings;  // none before the first step
    int relay_heat = 400;

    std::puts(
        "time_s,outside_c,leak_g_s,temp_c,rh_pct,co2_ppm,nh3_ppm,heater_pct,fan_pct,"
        "cool_pct,mode,heat_p,heat_i");
    for (int second = 1; second <= scenario->seconds; ++second) {
        const double hours = (second - 1) / 3600.0;
        const Conditions now = scenario->at(hours);
        climate::Commands commands = controller.update(readings);
        const bool open_loop = scenario->name == "step" || scenario->name == "relay";
        if (scenario->name == "step") {
            commands = {climate::Permille{hours < 2 ? 200 : 300}, climate::Permille{150},
                        climate::Permille{0}};
        } else if (scenario->name == "relay") {
            // Full on or off around the setpoint, with 0.1 K of hysteresis
            if (readings && readings->temp_mc > 24'100) relay_heat = 0;
            if (readings && readings->temp_mc < 23'900) relay_heat = 400;
            commands = {climate::Permille{relay_heat}, climate::Permille{150},
                        climate::Permille{0}};
        }
        barn_weather(house, now.outside_c, 0.8, now.leak_g_s);
        barn_step(house, commands.heater.value(), commands.fan.value(), commands.cooling.value(),
                  1.0);
        int out[4];
        barn_read(house, out);
        readings = climate::SensorReadings{out[0], out[1], out[2], out[3]};

        std::printf("%d,%.2f,%.0f,%.3f,%.1f,%d,%.2f,%.1f,%.1f,%.1f,%s", second, now.outside_c,
                    now.leak_g_s, out[0] / 1000.0, out[1] / 10.0, out[2], out[3] / 1000.0,
                    commands.heater.value() / 10.0, commands.fan.value() / 10.0,
                    commands.cooling.value() / 10.0,
                    open_loop           ? "open"
                    : controller.safe() ? "safe"
                                        : "auto");
        print_terms(controller);
        std::putchar('\n');
    }
    barn_destroy(house);
    return 0;
}
