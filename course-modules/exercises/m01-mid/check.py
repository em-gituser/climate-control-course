"""Module 1, mid-module: temperature and humidity become types of their own."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import (Failed, build, require_compiles, require_rejected, run_host,  # noqa: E402
                    score, simulate, size_budget, unit_tests)

FLASH_BUDGET = 25_600  # the course build is 25440 bytes

TYPES = """
#include <type_traits>
#include "climate/controller.hpp"
using climate::Humidity;
using climate::Temperature;
constexpr auto t = Temperature::from_millicelsius(24'000);
constexpr auto h = Humidity::from_permille(600);
static_assert(t.millicelsius() == 24'000);
static_assert(h.permille() == 600);
static_assert(Temperature::from_millicelsius(1) < Temperature::from_millicelsius(2));
static_assert(Humidity::from_permille(1) < Humidity::from_permille(2));
static_assert((Temperature::from_millicelsius(1) - Temperature::from_millicelsius(3))
                  .millicelsius() == -2);
static_assert(std::is_same_v<decltype(climate::SensorReadings::temperature), Temperature>);
static_assert(std::is_same_v<decltype(climate::SensorReadings::humidity), Humidity>);
static_assert(std::is_same_v<decltype(climate::ControllerConfig::temp_setpoint), Temperature>);
static_assert(std::is_same_v<decltype(climate::ControllerConfig::rh_limit), Humidity>);
"""

MISTAKES = [
    "climate::SensorReadings r{h, t, 1500, 10000}; (void)r;",  # swapped
    "Temperature x = 24000; (void)x;",
    "Temperature x{24000}; (void)x;",  # a bare number with no unit in sight
    "Humidity x = 600; (void)x;",
    "int x = t; (void)x;",
    "int x = h; (void)x;",
    "int x = t - t; (void)x;",
    "Temperature x = t; x = h; (void)x;",
    "bool x = t < h; (void)x;",
    "bool x = t == h; (void)x;",
    "auto x = t - h; (void)x;",
    "auto x = t + t; (void)x;",  # adding two points on a scale means nothing
]

# Every command the controller gives for a fixed list of readings, recorded before the change
BEHAVIOUR = TYPES + """
#include <cstdio>
#include <optional>
using namespace climate;
static void show(const Controller& c, const Commands& o) {
    std::printf("%d %d %d %d;", o.heater.value(), o.fan.value(), o.cooling.value(),
                c.safe() ? 1 : 0);
}
static void hold(Controller& c, std::optional<SensorReadings> r, int steps) {
    Commands o = c.update(r);
    show(c, o);
    for (int i = 1; i < steps; ++i) {
        o = c.update(r);
    }
    show(c, o);
}
static SensorReadings reading(int mc, int rh, int co2, int nh3) {
    return {Temperature::from_millicelsius(mc), Humidity::from_permille(rh), co2, nh3};
}
int main() {
    const int cases[][4] = {
        {20000, 550, 2000, 10000}, {23000, 550, 2000, 10000}, {24000, 550, 2000, 10000},
        {25001, 550, 2000, 10000}, {26000, 550, 2000, 10000}, {30000, 600, 2000, 10000},
        {30000, 800, 2000, 10000}, {30000, 801, 2000, 10000}, {24000, 700, 2000, 10000},
        {24000, 750, 2000, 10000}, {24000, 550, 3200, 10000}, {24000, 550, 2000, 26000}};
    Controller c;
    for (const auto& k : cases) {
        hold(c, reading(k[0], k[1], k[2], k[3]), 25);
    }
    hold(c, std::nullopt, 2);
    hold(c, std::nullopt, 25);
    hold(c, reading(22000, 550, 2000, 10000), 25);
    ControllerConfig config;
    config.temp_setpoint = Temperature::from_millicelsius(20'000);
    config.rh_limit = Humidity::from_permille(500);
    Controller d{config};
    hold(d, reading(19000, 600, 2000, 10000), 25);
}
"""
EXPECTED = (
    "50 50 0 0;1000 150 0 0;950 150 0 0;250 150 0 0;200 150 0 0;0 150 0 0;0 150 0 0;0 150 0 0;"
    "0 200 0 0;0 350 0 0;0 400 50 0;0 1000 500 0;0 1000 500 0;0 1000 500 0;0 1000 450 0;"
    "0 1000 0 0;0 950 0 0;0 150 0 0;0 200 0 0;0 250 0 0;0 300 0 0;0 350 0 0;0 400 0 0;"
    "0 450 0 0;0 450 0 0;0 450 0 0;0 400 0 1;0 300 0 1;50 250 0 0;500 150 0 0;50 50 0 0;"
    "250 350 0 0;"
)
FINAL = (600, 150, 0, 21607)  # heater, fan, cooling and temperature after 120 s


def types_exist():
    require_compiles("types", TYPES + "\nvoid probe() {}\n")


def mistakes_do_not_compile():
    for number, statement in enumerate(MISTAKES):
        require_rejected(f"mistake-{number}", TYPES, statement)


def same_decisions():
    got = run_host("behaviour", BEHAVIOUR).split(";")[:-1]
    want = EXPECTED.split(";")[:-1]
    for number, (now, before) in enumerate(zip(got, want), start=1):
        if now != before:
            raise Failed(f"output {number} is 'heat fan cool safe' = {now}, it used to be {before}")
    if len(got) != len(want):
        raise Failed("the behaviour test printed the wrong number of outputs")


@functools.cache
def firmware():
    build()


def same_firmware():
    firmware()
    size_budget(flash=FLASH_BUDGET)
    rows, _ = simulate("closed-loop", 120)
    got = tuple(rows[-1][key] for key in ("heater", "fan", "cooling", "temp_mc"))
    if got != FINAL:
        raise Failed(f"after 120 s (heat, fan, cool, temp) is {got}, it used to be {FINAL}")


score("Module 1 mid-module", [
    ("Temperature and humidity are types, used in the readings and the settings", types_exist),
    ("Mixing them up, or passing a bare number, does not compile", mistakes_do_not_compile),
    ("The controller decides exactly what it decided before", same_decisions),
    ("The unit tests pass", unit_tests),
    ("The firmware runs the house as before and stays within its flash budget", same_firmware),
])
