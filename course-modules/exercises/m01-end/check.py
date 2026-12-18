"""Module 1, end of module: replace the C sensor module with type-safe C++."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import (ROOT, Failed, build, require_compiles, require_rejected,  # noqa: E402
                    run_host, score, simulate, size_budget)

FLASH_BUDGET = 26_112  # the C version builds to 25604 bytes

TYPES = """
#include "climate/conditioning.hpp"
using climate::Channel;
using climate::MovingAverage;
using climate::Sample;
MovingAverage<Channel::temperature> filter;
void proper_use() {
    const auto sample = Sample<Channel::temperature>::make(20'000);
    if (sample.has_value()) {
        filter.push(sample.value());
    }
    (void)filter.average();
}
"""

MISTAKES = [
    "filter.push(20000);",  # a number nobody has range checked
    "filter.push({20000});",
    "filter.push(Sample<Channel::humidity>::make(500).value());",  # the wrong channel
    "Sample<Channel::temperature> s{999999}; filter.push(s);",  # skipping the check
    "Sample<Channel::temperature> s = 20000; filter.push(s);",
    "MovingAverage<Channel::co2> gas; gas.push(Sample<Channel::nh3>::make(1).value());",
]

BEHAVIOUR = """
#include <cstdio>
#include "climate/conditioning.hpp"
using namespace climate;
static void frame(Conditioner& c, int temp, int rh, int co2, int nh3) {
    const auto result = c.accept(SensorReadings{temp, rh, co2, nh3});
    if (result.has_value()) {
        const SensorReadings r = result.value();
        std::printf("%d,%d,%d,%d;", r.temp_mc, r.rh_permille, r.co2_ppm, r.nh3_ppb);
    } else {
        std::printf("refused %d;", static_cast<int>(result.error().channel));
    }
}
int main() {
    // A window that fills, then slides
    Conditioner a;
    frame(a, 10000, 100, 1000, 2000);
    frame(a, 20000, 200, 2000, 4000);
    frame(a, 30000, 300, 3000, 6000);
    frame(a, 40000, 400, 4000, 8000);
    frame(a, 50000, 500, 5000, 10000);
    frame(a, 60000, 600, 6000, 12000);
    // Integer division rounds toward zero, also below zero
    Conditioner b;
    frame(b, -1, 0, 0, 0);
    frame(b, -2, 1, 1, 1);
    // Every limit is allowed, one beyond it is not, and the first bad channel is named
    Conditioner c;
    frame(c, -40000, 0, 0, 0);
    Conditioner d;
    frame(d, 80000, 1000, 10000, 100000);
    frame(d, 80001, 1000, 10000, 100000);
    frame(d, -40001, 1000, 10000, 100000);
    frame(d, 80000, 1001, 10000, 100000);
    frame(d, 80000, -1, 10000, 100000);
    frame(d, 80000, 1000, 10001, 100000);
    frame(d, 80000, 1000, -1, 100000);
    frame(d, 80000, 1000, 10000, 100001);
    frame(d, 80000, 1000, 10000, -1);
    frame(d, 80000, 1001, 10001, 100001);
    // A refused frame leaves no trace, even when only its last value was bad
    Conditioner e;
    frame(e, 20000, 500, 1500, 10000);
    frame(e, 70000, 900, 9000, 100001);
    frame(e, 22000, 600, 1700, 12000);
    // A long run, for the sanitizers
    Conditioner f;
    for (int i = 0; i < 1000; ++i) {
        const auto result = f.accept(SensorReadings{i, i % 1000, i, i});
        if (!result.has_value()) {
            return 1;
        }
    }
    frame(f, 1000, 0, 1000, 1000);
    std::printf("%d;", MovingAverage<Channel::nh3>{}.average());
}
"""
EXPECTED = (
    "10000,100,1000,2000;15000,150,1500,3000;20000,200,2000,4000;25000,250,2500,5000;"
    "35000,350,3500,7000;45000,450,4500,9000;-1,0,0,0;-1,0,0,0;-40000,0,0,0;"
    "80000,1000,10000,100000;refused 0;refused 0;refused 1;refused 1;refused 2;refused 2;"
    "refused 3;refused 3;refused 1;20000,500,1500,10000;refused 3;21000,550,1600,11000;"
    "998,748,998,998;0;"
)
# step: heater, fan, cooling, temperature
REFERENCE = {
    2: (50, 100, 0, 20009),
    3: (100, 150, 0, 20006),
    4: (150, 150, 0, 20005),
    10: (450, 150, 0, 20027),
    60: (785, 150, 0, 20897),
    120: (601, 150, 0, 21616),
}


def c_module_is_gone():
    left = sorted(str(path.relative_to(ROOT))
                  for folder in ("app", "lib") for path in (ROOT / folder).rglob("*.c"))
    if left:
        raise Failed(f"there is still C here: {', '.join(left)}")


def misuse_does_not_compile():
    require_compiles("types", TYPES)
    for number, statement in enumerate(MISTAKES):
        require_rejected(f"mistake-{number}", TYPES, statement)


def conditions_as_specified():
    got = run_host("behaviour", BEHAVIOUR).split(";")[:-1]
    want = EXPECTED.split(";")[:-1]
    for number, (now, expected) in enumerate(zip(got, want), start=1):
        if now != expected:
            raise Failed(f"result {number} of the behaviour test is {now}, expected {expected}")
    if len(got) != len(want):
        raise Failed("the behaviour test stopped early: a good frame was refused")


@functools.cache
def firmware():
    build()


def runs_the_house():
    firmware()
    rows, _ = simulate("closed-loop", 120)
    for step, expected in REFERENCE.items():
        row = rows[step - 1]
        got = tuple(row[key] for key in ("heater", "fan", "cooling", "temp_mc"))
        if row["mode"] != "auto" or got != expected:
            raise Failed(f"step {step}: mode={row['mode']} (heat, fan, cool, temp)={got}, "
                         f"expected auto {expected}")


def bad_sensor_goes_safe():
    firmware()

    def stuck_high(step, readings):
        return [150_000, *readings[1:]] if step > 20 else readings

    rows, _ = simulate("bad-sensor", 60, alter=stuck_high)
    if rows[22]["mode"] != "auto":
        raise Failed("with bad readings after step 20, step 23 should still be automatic")
    if rows[23]["mode"] != "safe":
        raise Failed("a temperature of 150 C was accepted: step 24 should be safe mode")
    if (rows[-1]["heater"], rows[-1]["fan"]) != (0, 300):
        raise Failed("safe mode should end with heat=0 fan=300")


def within_budget():
    firmware()
    size_budget(flash=FLASH_BUDGET)


score("Module 1 end of module", [
    ("The C module is gone", c_module_is_gone),
    ("Unchecked or wrong-channel values do not compile", misuse_does_not_compile),
    ("It conditions the readings as specified, with no memory errors", conditions_as_specified),
    ("The node runs the house with it", runs_the_house),
    ("An impossible reading ends in safe mode", bad_sensor_goes_safe),
    (f"Flash stays within {FLASH_BUDGET} bytes", within_budget),
])
