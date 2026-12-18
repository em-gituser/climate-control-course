"""Module 0, mid-module: report less often without controlling less often."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import Failed, build, score, simulate, size_budget  # noqa: E402

STEPS = 30


@functools.cache
def default_build():
    build()


@functools.cache
def default_run():
    default_build()
    try:
        return simulate("default", STEPS)
    except Failed as problem:
        raise Failed(f"{problem}\n        The node must still send its command every second. "
                     "Only the report should slow down.") from problem


def expect_reports(reports, period):
    wanted = list(range(period, STEPS + 1, period))
    got = sorted(reports)
    if got != wanted:
        raise Failed(f"expected reports for steps {wanted[:4]}..., got {got[:6]}...")


def reports_every_five_seconds():
    expect_reports(default_run()[1], 5)


def controls_every_second():
    rows, _ = default_run()
    if [row["mode"] for row in rows[1:]] != ["auto"] * (STEPS - 1):
        raise Failed("the node did not stay in automatic control from step 2")


def fits_the_budget():
    default_build()
    size_budget()


def interval_is_a_kconfig_option():
    try:
        build("CONFIG_APP_REPORT_PERIOD_S=2")
    except Failed as problem:
        if "undefined symbol" in str(problem):
            raise Failed("there is no Kconfig option called APP_REPORT_PERIOD_S yet") from problem
        raise
    try:
        expect_reports(simulate("period-2", STEPS)[1], 2)
    finally:
        default_build.cache_clear()  # build/ no longer holds the default firmware


score("Module 0 mid-module", [
    ("The node reports every 5 seconds by default", reports_every_five_seconds),
    ("It still reads and controls every second", controls_every_second),
    ("It stays within the size budget", fits_the_budget),
    ("CONFIG_APP_REPORT_PERIOD_S sets the interval", interval_is_a_kconfig_option),
])
