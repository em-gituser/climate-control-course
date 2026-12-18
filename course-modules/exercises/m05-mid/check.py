"""Module 5, mid-module: stop the integral winding up."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import Failed, bench, build, run_host, score, simulate, size_budget  # noqa: E402

LIMIT_STEPS = 5  # how soon the output must leave a limit once the error changes sign
BACKED_OFF = 0.2  # the most heat allowed when 1 K too warm after an hour flat out
SNAP_START, SNAP_END = 3600, 7200  # seconds, as in sim/bench
SETTLED_BY = SNAP_END + 1800

PROGRAM = r"""
#include <cstdio>
#include "climate/pi.hpp"

int steps_to_leave(float first, float then, float limit) {
    climate::Pi pi{{0.3F, 0.0008F}, 1.0F, 0.0F, 1.0F};
    for (int i = 0; i < 3600; ++i) {
        pi.update(first);
    }
    for (int step = 1; step <= 4000; ++step) {
        if (pi.update(then) != limit) {
            return step;
        }
    }
    return -1;
}

float after_an_hour(float first, float then) {
    climate::Pi pi{{0.3F, 0.0008F}, 1.0F, 0.0F, 1.0F};
    for (int i = 0; i < 3600; ++i) {
        pi.update(first);
    }
    return pi.update(then);
}

int main() {
    std::printf("%d\n%d\n", steps_to_leave(5.0F, -1.0F, 1.0F), steps_to_leave(-5.0F, 1.0F, 0.0F));
    std::printf("%.4f\n", static_cast<double>(after_an_hour(5.0F, -1.0F)));
    climate::Pi pi{{0.3F, 0.0008F}, 1.0F, 0.0F, 1.0F};
    float first = pi.update(0.5F);
    float last = first;
    for (int i = 1; i < 100; ++i) {
        last = pi.update(0.5F);
    }
    std::printf("%.4f\n%.4f\n", static_cast<double>(first), static_cast<double>(last));
}
"""


@functools.cache
def firmware():
    build()


def temperatures(scenario, start=0, end=None):
    return [row["temp_c"] for row in bench(scenario)[start:end]]


def removes_the_offset():
    end = temperatures("steady")[-1]
    if not 23.8 <= end <= 24.2:
        raise Failed(f"after an hour of steady weather the house is at {end:.2f} C, not 24")


@functools.cache
def pi_results():
    return run_host("pi", PROGRAM).split()


def leaves_the_limit():
    high, low, _, first, last = pi_results()
    if abs(float(first) - 0.15) > 0.01 or float(last) < float(first) + 0.03:
        raise Failed(f"inside its limits, an error of 0.5 K gave {first} at first and {last} after "
                     "100 steps; expected about 0.15, then rising")
    for name, steps in (("upper", int(high)), ("lower", int(low))):
        if steps < 0 or steps > LIMIT_STEPS:
            took = "more than 4000" if steps < 0 else steps
            raise Failed(f"after an hour at the {name} limit, the output took {took} steps to leave "
                         f"it once the error changed sign; the limit is {LIMIT_STEPS}")


def backs_off():
    output = float(pi_results()[2])
    if output > BACKED_OFF:
        raise Failed(f"1 K too warm, straight after an hour of being 5 K too cold, the output is "
                     f"still {output:.2f}; the limit is {BACKED_OFF}")


def survives_a_cold_snap():
    hottest = max(temperatures("snap", SNAP_END))
    if hottest > 25.5:
        raise Failed(f"after the cold snap the house reaches {hottest:.2f} C; the limit is 25.5")
    settled = temperatures("snap", SETTLED_BY)
    if not (23.5 <= min(settled) and max(settled) <= 24.5):
        raise Failed(f"half an hour after the snap the house is between {min(settled):.2f} and "
                     f"{max(settled):.2f} C, not within 0.5 of 24")


def holds_in_the_simulator():
    firmware()
    rows, _ = simulate("steady", 900)
    temp = rows[-1]["temp_mc"] / 1000
    if rows[-1]["mode"] != "auto" or not 23.8 <= temp <= 24.2:
        raise Failed(f"after 900 s in the simulator: mode={rows[-1]['mode']}, temp {temp:.2f} C")
    host = bench("steady")[899]["temp_c"]
    if abs(temp - host) > 0.1:
        raise Failed(f"the firmware reached {temp:.2f} C and the bench {host:.2f} C: "
                     "they should run the same controller")


def within_budget():
    firmware()
    size_budget()


score("Module 5 mid-module", [
    ("The integral still removes the offset", removes_the_offset),
    ("The output leaves its limit as soon as the error changes sign", leaves_the_limit),
    ("One kelvin too warm after an hour flat out, the heater backs right off", backs_off),
    ("After a one hour cold snap the house does not stay hot", survives_a_cold_snap),
    ("The firmware holds the setpoint in the simulator", holds_in_the_simulator),
    ("The firmware stays within the course budgets", within_budget),
])
