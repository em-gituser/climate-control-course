#include <gtest/gtest.h>

#include "barn/barn.hpp"

using barn::Barn;
using barn::Inputs;

namespace {

barn::State run(const Inputs& inputs, int seconds) {
    Barn model;
    for (int i = 0; i < seconds; ++i) {
        model.step(inputs, 1.0);
    }
    return model.state();
}

}  // namespace

TEST(Barn, HeatingWarmsTheHouse) {
    EXPECT_GT(run({1.0, 0.15, 0.0}, 600).temp_c, run({0.0, 0.15, 0.0}, 600).temp_c + 5.0);
}

TEST(Barn, VentilationRemovesGasAndHeat) {
    const barn::State low = run({0.0, 0.15, 0.0}, 3600);
    const barn::State high = run({0.0, 0.60, 0.0}, 3600);
    EXPECT_LT(high.co2_ppm, low.co2_ppm);
    EXPECT_LT(high.nh3_ppm, low.nh3_ppm);
    EXPECT_LT(high.temp_c, low.temp_c);
}

TEST(Barn, AWaterLeakRaisesHumidityAndColdWeatherLowersTheTemperature) {
    Barn dry;
    Barn leaking;
    Barn cold;
    leaking.set_water_leak(0.06);
    cold.set_weather({-10.0, 0.8});
    for (int i = 0; i < 3600; ++i) {
        dry.step({0.3, 0.15, 0.0}, 1.0);
        leaking.step({0.3, 0.15, 0.0}, 1.0);
        cold.step({0.3, 0.15, 0.0}, 1.0);
    }
    EXPECT_GT(leaking.state().humidity_ratio, dry.state().humidity_ratio + 0.001);
    EXPECT_LT(cold.state().temp_c, dry.state().temp_c - 5.0);
}

TEST(Barn, HumidityConversionRoundTrips) {
    const double w = barn::humidity_ratio(24.0, 0.6);
    EXPECT_NEAR(barn::relative_humidity(24.0, w), 0.6, 1e-9);
}
