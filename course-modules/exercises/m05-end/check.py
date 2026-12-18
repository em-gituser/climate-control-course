"""Module 5, end of module: temperature comes first."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import Failed, bench, build, score, simulate, size_budget, unit_tests  # noqa: E402

COLDEST = 23.0      # the house may not fall below this while the water line leaks
COLD_RH = 70.0      # humidity to stay under on the cold night, while it leaks
MILD_RH = 62.0      # humidity to get back to when the weather is mild
FAN_AFTER = 16.0    # fan, in percent, once the leak is over
LEAK_END = 5 * 3600


@functools.cache
def firmware():
    build()


def column(scenario, name, start_h, end_h=None):
    end = None if end_h is None else int(end_h * 3600)
    return [row[name] for row in bench(scenario)[int(start_h * 3600):end]]


def dry_night():
    temps = column("night", "temp_c", 1)
    if not (23.5 <= min(temps) and max(temps) <= 24.5):
        raise Failed(f"on a cold night with no leak the house is between {min(temps):.2f} and "
                     f"{max(temps):.2f} C, not within 0.5 of 24")


def stays_warm():
    coldest = min(column("leak", "temp_c", 1))
    if coldest < COLDEST:
        raise Failed(f"with the water line leaking on a cold night the house falls to "
                     f"{coldest:.2f} C; the limit is {COLDEST}")


def still_dries_on_a_cold_night():
    wettest = max(column("leak", "rh_pct", 2.5, 5))
    if wettest > COLD_RH:
        raise Failed(f"with the water line leaking on a cold night the humidity reaches "
                     f"{wettest:.1f} %; the limit is {COLD_RH:.0f}")


def dries_when_it_can():
    wettest = max(column("mild-leak", "rh_pct", 3, 5))
    if wettest > MILD_RH:
        raise Failed(f"with the same leak in mild weather the humidity is still {wettest:.1f} % "
                     f"an hour after it starts; the limit is {MILD_RH:.0f}")


def lets_go_after_the_leak():
    fan = max(column("leak", "fan_pct", (LEAK_END + 300) / 3600, 5.5))
    if fan > FAN_AFTER:
        raise Failed(f"more than five minutes after the leak stopped, the fan is still at "
                     f"{fan:.1f} %; the limit is {FAN_AFTER:.0f}")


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


def builds_and_passes():
    unit_tests()
    firmware()
    size_budget()


score("Module 5 end of module", [
    ("A dry cold night is still held at 24 degrees", dry_night),
    ("The house stays warm when the water line leaks on a cold night", stays_warm),
    ("It still dries the air as far as the cold allows", still_dries_on_a_cold_night),
    ("In mild weather the humidity loop does its whole job", dries_when_it_can),
    ("The fan goes back to minimum once the leak is over", lets_go_after_the_leak),
    ("The firmware holds the setpoint in the simulator", holds_in_the_simulator),
    ("Unit tests pass and the firmware is within the course budgets", builds_and_passes),
])
