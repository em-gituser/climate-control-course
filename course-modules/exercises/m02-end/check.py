"""Module 2, end of module: find a priority inversion, fix it and prove the fix with a trace."""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import (Failed, build, console_lines, fields, require_on_time,  # noqa: E402
                    run_host, score, simulate, size_budget)

STEPS = 20
LIMIT_MS = 5
SLOW_ACCESS_US = 20_000  # one access to the history, slowed to hold the lock for longer
SLOW_LIMIT_MS = 60

ANALYSIS = """
#include <array>
#include <cstdio>
#include "climate/rta.hpp"
using climate::TaskTiming;
static void show(std::span<const TaskTiming> tasks) {
    for (std::size_t i = 0; i < tasks.size(); ++i) {
        const auto response = climate::response_time(tasks, i);
        if (response.has_value()) {
            std::printf("%u,", static_cast<unsigned>(response.value()));
        } else {
            std::printf("x,");
        }
    }
    std::printf(";");
}
constexpr std::array<TaskTiming, 3> kSet{{{1, 4, 0}, {2, 6, 0}, {3, 12, 0}}};
static_assert(climate::response_time(kSet, 2).value() == 10, "usable at compile time");
int main() {
    show(kSet);
    show(std::array<TaskTiming, 3>{{{1, 4, 1}, {2, 6, 1}, {3, 12, 0}}});  // blocking
    show(std::array<TaskTiming, 3>{{{2, 5, 0}, {4, 15, 0}, {5, 30, 0}}});
    show(std::array<TaskTiming, 2>{{{1, 4, 0}, {3, 4, 0}}});  // finishes exactly on time
    show(std::array<TaskTiming, 2>{{{3, 5, 0}, {3, 7, 0}}});  // the second one is too late
    show(std::array<TaskTiming, 1>{{{2, 10, 9}}});            // too late from blocking alone
}
"""
EXPECTED = ["1,3,10,", "2,4,10,", "2,8,15,", "1,4,", "3,x,", "x,"]


def run_node(name, *options):
    build(*options)
    rows, _ = simulate(name, STEPS, timed=True)
    trace = {}
    for line in console_lines(name, "trace: step="):
        event = fields(line)
        if "t" in event:
            trace.setdefault(int(event["step"]), []).append(event)
    return rows, trace


@functools.cache
def normal():
    return run_node("normal")


@functools.cache
def slow_access():
    return run_node("slow-access", f"CONFIG_APP_HISTORY_COST_US={SLOW_ACCESS_US}")


def require_no_inversion(rows, trace):
    """From each release until the command is sent, analytics must never get the CPU."""
    for step in range(2, len(rows) + 1):  # step 1 also holds everything that happened at boot
        events = trace.get(step, [])
        sent = [int(e["t"]) for e in events if e.get("mark") == "sent" and int(e["t"]) >= 0]
        if not sent:
            raise Failed(f"the trace has no 'sent' mark for step {step}")
        ran = [(int(e["t"]), e["thread"]) for e in events
               if "thread" in e and 0 <= int(e["t"]) <= sent[0]]
        names = [thread for _, thread in ran]
        if "control" not in names:
            raise Failed(f"the trace for step {step} never shows control getting the CPU")
        if "analytics" in names:
            story = ", ".join(f"{thread} at {t} us" for t, thread in ran)
            raise Failed(f"step {step}: analytics ran while control was waiting ({story}, "
                         f"command sent at {sent[0]} us)")


def on_time():
    rows, _ = normal()
    require_on_time(rows, LIMIT_MS)


def trace_shows_no_inversion():
    require_no_inversion(*normal())


def survives_slow_access():
    rows, trace = slow_access()
    require_no_inversion(rows, trace)
    require_on_time(rows, SLOW_LIMIT_MS)


def work_still_done():
    _, trace = normal()
    runs = [int(fields(line)["n"]) for line in console_lines("normal", "analytics: ")]
    if runs[:STEPS - 2] != list(range(1, STEPS - 1)):
        raise Failed(f"analytics should finish its work every second, it reported {runs}")
    stored = [int(fields(line)["step"]) for line in console_lines("normal", "store: ")]
    if stored[:STEPS - 2] != list(range(1, STEPS - 1)):
        raise Failed(f"every record should be stored once, in order; got steps {stored}")
    seen = {(e["thread"], e["prio"]) for events in trace.values() for e in events if "thread" in e}
    for thread, priority in (("analytics", "6"), ("recorder", "10")):
        if (thread, priority) not in seen:
            raise Failed(f"the trace never shows {thread} at its own priority, {priority}")


def analysis():
    got = run_host("analysis", ANALYSIS).split(";")[:-1]
    for number, (now, expected) in enumerate(zip(got, EXPECTED), start=1):
        if now != expected:
            raise Failed(f"task set {number} gives {now} expected {expected} (x = deadline missed)")
    if len(got) != len(EXPECTED):
        raise Failed("the analysis test stopped early")


def within_budget():
    normal()
    size_budget()


score("Module 2 end of module", [
    (f"Every command leaves within {LIMIT_MS} ms of its release", on_time),
    ("The trace shows analytics never runs while control is waiting", trace_shows_no_inversion),
    ("The same holds when the shared data is held for 20 ms", survives_slow_access),
    ("Analytics and the recorder still do all their work", work_still_done),
    ("response_time() predicts which tasks meet their deadlines", analysis),
    ("The firmware stays within the course budgets", within_budget),
])
