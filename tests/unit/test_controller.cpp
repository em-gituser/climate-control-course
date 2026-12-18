#include <gtest/gtest.h>

#include <optional>

#include "climate/controller.hpp"

using climate::Commands;
using climate::Controller;
using climate::SensorReadings;

namespace {

constexpr SensorReadings kComfortable{24'000, 550, 2000, 10'000};

Commands settle(Controller& controller, const SensorReadings& readings) {
    Commands out;
    for (int i = 0; i < 30; ++i) {
        out = controller.update(readings);
    }
    return out;
}

}  // namespace

TEST(Controller, StartsSafeAndRampsToTheSafeFanSpeed) {
    Controller controller;
    EXPECT_TRUE(controller.safe());
    EXPECT_EQ(controller.update(std::nullopt).fan.value(), 50);
}

TEST(Controller, KeepsTheVentilationFloorWhenAllIsWell) {
    Controller controller;
    const Commands out = settle(controller, kComfortable);
    EXPECT_FALSE(controller.safe());
    EXPECT_EQ(out.heater.value(), 0);
    EXPECT_EQ(out.fan.value(), 150);
    EXPECT_EQ(out.cooling.value(), 0);
}

TEST(Controller, HeatsInProportionWhenCold) {
    Controller controller;
    EXPECT_EQ(settle(controller, {22'000, 550, 2000, 10'000}).heater.value(), 500);
}

TEST(Controller, VentilatesWhenAGasLimitIsExceeded) {
    Controller controller;
    EXPECT_EQ(settle(controller, {24'000, 550, 3200, 10'000}).fan.value(), 350);
    EXPECT_EQ(settle(controller, {24'000, 550, 2000, 26'000}).fan.value(), 450);
}

TEST(Controller, HoldsThroughAShortGapThenGoesSafe) {
    Controller controller;
    settle(controller, {22'000, 550, 2000, 10'000});
    controller.update(std::nullopt);
    controller.update(std::nullopt);
    EXPECT_FALSE(controller.safe());
    EXPECT_EQ(controller.update(std::nullopt).heater.value(), 450);  // third miss: ramping off
    EXPECT_TRUE(controller.safe());
}
