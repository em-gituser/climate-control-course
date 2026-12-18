"""Module 2, mid-module: get the status report out of the control loop."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import (Failed, build, console_lines, fields, require_on_time,  # noqa: E402
                    score, simulate, size_budget)

LIMIT_MS = 2
REPORT_EVERY = 5  # control steps between two reports
SLOW_REPORT_MS = 12_000  # much longer than the five seconds between two reports


def run_node(name, steps, *options):
    build(*options)
    rows, _ = simulate(name, steps, timed=True)
    return rows, [fields(line) for line in console_lines(name, "report: step=")]


@functools.cache
def normal():
    return run_node("normal", 27)


@functools.cache
def slow():
    return run_node("slow-report", 32, f"CONFIG_APP_REPORT_COST_MS={SLOW_REPORT_MS}")


def require_truthful(rows, reports):
    """Each report must show the readings and commands of the step it names."""
    for report in reports:
        step = int(report["step"])
        if step % REPORT_EVERY:
            raise Failed(f"there is a report for step {step}; reports belong to every fifth step")
        if not 2 <= step <= len(rows):
            raise Failed(f"there is a report for step {step}, which control did not reach")
        now, before = rows[step - 1], rows[step - 2]
        want = {"temp": before["temp_mc"], "rh": before["rh_permille"], "co2": before["co2_ppm"],
                "nh3": before["nh3_ppb"], "heat": now["heater"], "fan": now["fan"],
                "cool": now["cooling"], "mode": now["mode"]}
        for key, value in want.items():
            if report.get(key) != str(value):
                raise Failed(f"the report for step {step} says {key}={report.get(key)}, "
                             f"control had {key}={value}")


def on_time():
    rows, _ = normal()
    require_on_time(rows, LIMIT_MS)


def every_report():
    _, reports = normal()
    got = [int(report["step"]) for report in reports]
    if got != [5, 10, 15, 20, 25]:
        raise Failed(f"expected reports for steps 5, 10, 15, 20 and 25, got {got}")


def reports_truthful():
    rows, reports = normal()
    if not reports:
        raise Failed("there are no reports to compare")
    require_truthful(rows, reports)


def slow_report():
    rows, reports = slow()
    require_on_time(rows, LIMIT_MS)
    if not reports or int(reports[0]["step"]) != REPORT_EVERY:
        raise Failed("the first report out of the slow device should be the one for step 5")
    require_truthful(rows, reports)


score("Module 2 mid-module", [
    (f"Every command leaves within {LIMIT_MS} ms of its release", on_time),
    ("A report still arrives every five steps", every_report),
    ("Each report shows what control did at its step", reports_truthful),
    ("Control stays on time when a report takes 12 seconds", slow_report),
    ("The firmware stays within the course budgets", size_budget),
])
