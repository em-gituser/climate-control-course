"""What every exercise check needs: build the firmware, read the console, print a score."""
import csv
import functools
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))

import lockstep  # noqa: E402

OUT = ROOT / "build-sim" / "exercise"
NOT_PASSED = 10  # exit status for a check that ran and did not pass
ETL_INCLUDE = Path(os.environ["ZEPHYR_BASE"]).parent / "modules/lib/etl/include"
HOST_CXX = ["g++", "-std=c++20", "-Wall", "-Wextra",
            "-I", str(ROOT / "lib/climate/include"), "-isystem", str(ETL_INCLUDE)]


class Failed(Exception):
    pass


def command(args, log_name):
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / log_name
    with log.open("w") as handle:
        result = subprocess.run(args, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    return result.returncode, log


def build(*options):
    """Clean build of the firmware. Options are Kconfig assignments, such as CONFIG_X=2."""
    args = ["west", "build", "--pristine=always", "-b", "stm32f4_disco", "-d", "build", "app"]
    if options:
        args += ["--", *[f"-D{option}" for option in options]]
    status, log = command(args, "build.log")
    if status:
        lines = log.read_text(errors="replace").splitlines()
        errors = [line for line in lines if "error:" in line.lower() or "undefined symbol" in line]
        detail = "\n        ".join(errors[:5] or lines[-5:])
        raise Failed(f"the firmware does not build (full log: {log})\n        {detail}")


def size_budget(flash=None):
    """Fail when the last build is over budget. flash overrides the course budget, in bytes."""
    args = ["bash", "scripts/check-size.sh"]
    if flash is not None:
        args = ["env", f"FLASH_BUDGET={flash}", *args]
    status, log = command(args, "size.log")
    if status:
        raise Failed(log.read_text().strip())


def first_error(log):
    lines = log.read_text(errors="replace").splitlines()
    return next((line for line in lines if "error" in line), lines[-1] if lines else "")


def compile_host(name, source, *options):
    """Compile C++ for this computer against lib/. Returns (succeeded, compiler log)."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.cpp"
    path.write_text(source)
    status, log = command([*HOST_CXX, *options, str(path)], f"{name}.log")
    return status == 0, log


def require_compiles(name, source):
    ok, log = compile_host(name, source, "-fsyntax-only")
    if not ok:
        raise Failed(f"this should compile and does not (full log: {log})\n"
                     f"        {first_error(log)}")


def require_rejected(name, preamble, statement):
    """The preamble must compile on its own, and stop compiling once the statement is added."""
    require_compiles(f"{name}-base", preamble + "\nvoid probe() {}\n")
    ok, _ = compile_host(name, preamble + f"\nvoid probe() {{ {statement} }}\n", "-fsyntax-only")
    if ok:
        raise Failed(f"this compiles, and it should not:  {statement}")


def run_host(name, source):
    """Build a program with the sanitizers, run it and return what it printed."""
    program = OUT / name
    ok, log = compile_host(name, source, "-O1", "-fsanitize=address,undefined",
                           "-fno-sanitize-recover=all", "-o", str(program))
    if not ok:
        raise Failed(f"the test program does not build against your code (full log: {log})\n"
                     f"        {first_error(log)}")
    status, log = command([str(program)], f"{name}-run.log")
    if status:
        raise Failed(f"the test program crashed (full log: {log})\n        {first_error(log)}")
    return log.read_text()


def unit_tests():
    """Build and run the project's own GoogleTest tests."""
    folder = str(OUT / "unit")
    for args, log_name in ((["cmake", "-S", "tests/unit", "-B", folder, "-G", "Ninja"],
                            "unit-configure.log"),
                           (["cmake", "--build", folder], "unit-build.log"),
                           (["ctest", "--test-dir", folder, "--output-on-failure"],
                            "unit-run.log")):
        status, log = command(args, log_name)
        if status:
            raise Failed(f"the unit tests do not pass (full log: {log})\n"
                         f"        {first_error(log)}")


def simulate(name, steps, **options):
    """Run firmware and house model; return the run's rows and the step reports from the console."""
    out = OUT / name
    try:
        rows = lockstep.run(steps, out, **options)
    except RuntimeError as problem:
        raise Failed(str(problem)) from problem
    reports = {}
    for line in (out / "console.log").read_text(errors="replace").splitlines():
        if line.startswith("climate-node: step="):
            fields = dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)
            reports[int(fields["step"])] = fields
    return rows, reports


@functools.cache
def _bench_program():
    OUT.mkdir(parents=True, exist_ok=True)
    program = OUT / "bench"
    status, log = command([*HOST_CXX, "-O2", "-I", "plant/include", "sim/bench/bench.cpp",
                           "plant/src/barn.cpp", "plant/src/barn_c.cpp", "-o", str(program)],
                          "bench-build.log")
    if status:
        raise Failed(f"the bench does not build against your code (full log: {log})\n"
                     f"        {first_error(log)}")
    return program


@functools.cache
def bench(scenario):
    """One scenario of sim/bench on this computer: a row of numbers for every simulated second."""
    status, log = command([str(_bench_program()), scenario], f"bench-{scenario}.csv")
    if status:
        raise Failed(f"the bench run '{scenario}' crashed (full log: {log})")
    with log.open(newline="") as handle:
        return [{key: value if key == "mode" else float(value or "nan")
                 for key, value in row.items()} for row in csv.DictReader(handle)]


def console_lines(name, prefix):
    """The lines of a run's firmware console that start with prefix."""
    text = (OUT / name / "console.log").read_text(errors="replace")
    return [line for line in text.splitlines() if line.startswith(prefix)]


def fields(line):
    """The name=value pairs of a console line, as a dictionary."""
    return dict(part.split("=", 1) for part in line.split() if "=" in part)


def require_on_time(rows, limit_ms):
    """Every command must leave within limit_ms of the start of its second. Needs a timed run."""
    for row in rows:
        late = row["sent_ms"] - 1000 * row["step"]
        if late > limit_ms:
            raise Failed(f"the command for step {row['step']} left {late:.1f} ms after its release; "
                         f"the limit is {limit_ms} ms")


def score(title, criteria):
    """criteria is a list of (description, function). A function raises Failed when it fails."""
    passed = 0
    for description, check in criteria:
        try:
            check()
        except Failed as problem:
            print(f"  FAIL  {description}\n        {problem}", flush=True)
        else:
            print(f"  PASS  {description}", flush=True)
            passed += 1
    print(f"\n{title}: {passed}/{len(criteria)}")
    sys.exit(0 if passed == len(criteria) else NOT_PASSED)
