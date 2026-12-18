"""Module 0, end of module: bring up the plant link and watch the readings move."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import Failed, build, score, simulate, size_budget  # noqa: E402

STEPS = 120
FIELDS = ("temp_mc", "rh_permille", "co2_ppm", "nh3_ppb")


@functools.cache
def firmware():
    build()


@functools.cache
def closed_loop():
    firmware()
    return simulate("closed-loop", STEPS)


def controls_the_house():
    rows, _ = closed_loop()
    safe = [row["step"] for row in rows[1:] if row["mode"] != "auto"]
    if safe:
        raise Failed(f"the node is in safe mode at step {safe[0]}, so it has no usable reading")


def fails_safe():
    firmware()
    rows, _ = simulate("unplugged", 60, unplug_after=20)
    by_step = {row["step"]: row for row in rows}
    if by_step[23]["mode"] != "auto":
        raise Failed("with readings stopping after step 20, step 23 should still be automatic")
    if by_step[24]["mode"] != "safe":
        raise Failed("with readings stopping after step 20, step 24 should be safe mode")
    end = rows[-1]  # the outputs ramp to their safe values over a few steps
    if (end["heater"], end["fan"]) != (0, 300):
        raise Failed(f"safe mode should end with heat=0 fan=300, got {end['heater']} {end['fan']}")


def readings_move_on_the_console():
    rows, reports = closed_loop()
    for step in range(2, STEPS + 1):
        report = reports.get(step, {})
        sent = rows[step - 2]  # the readings delivered after the previous step
        for name in FIELDS:
            if report.get(name) != str(sent[name]):
                raise Failed(f"step {step}: expected {name}={sent[name]} on the report line, "
                             f"got {report.get(name, 'nothing')}")
    if reports[2]["temp_mc"] == reports[STEPS]["temp_mc"]:
        raise Failed("the temperature did not move")


def fits_the_budget():
    firmware()
    size_budget()


score("Module 0 end of module", [
    ("The node takes the readings and stays in automatic control", controls_the_house),
    ("It still goes safe when readings stop", fails_safe),
    ("The console shows the four readings, and they move", readings_move_on_the_console),
    ("It stays within the size budget", fits_the_budget),
])
