#!/usr/bin/env python3
"""Run the firmware in Renode against the poultry house model, one control step at a time.

The simulator runs for exactly one simulated second and stops. The model then applies the commands
the firmware sent, and the new readings are delivered while the simulator is still stopped. Simulated
time therefore never depends on how fast this computer is, and repeat runs give identical results.
"""
import argparse
import csv
import ctypes
import random
import socket
import subprocess
import sys
import time
import xmlrpc.client
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEP_SECONDS = 1.0  # must match kPeriodMs in the firmware
COLUMNS = ["step", "mode", "heater", "fan", "cooling",
           "temp_mc", "rh_permille", "co2_ppm", "nh3_ppb"]


class Barn:
    """The C++ model, loaded as a shared library."""

    def __init__(self, library: Path):
        lib = ctypes.CDLL(str(library))
        lib.barn_create.restype = ctypes.c_void_p
        lib.barn_destroy.argtypes = [ctypes.c_void_p]
        lib.barn_step.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 3 + [ctypes.c_double]
        lib.barn_read.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
        self._lib = lib
        self._model = lib.barn_create()

    def step(self, heater, fan, cooling):
        self._lib.barn_step(self._model, heater, fan, cooling, STEP_SECONDS)

    def read(self):
        out = (ctypes.c_int * 4)()
        self._lib.barn_read(self._model, out)
        return list(out)

    def close(self):
        self._lib.barn_destroy(self._model)


class SerialLog:
    """The lines a simulated UART has sent, read from its file backend."""

    def __init__(self, path: Path):
        self._path = path
        self._offset = 0

    def new_lines(self):
        data = self._path.read_bytes()[self._offset:]
        complete = data.rfind(b"\n") + 1
        self._offset += complete
        return data[:complete].decode("ascii", errors="replace").split()


class Renode:
    """A headless Renode, controlled through its Robot Framework keyword server."""

    def __init__(self, log_path: Path):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self._log = log_path.open("w")
        self._process = subprocess.Popen(
            ["renode", "--disable-xwt", "--plain", "--port", "-1",
             "--robot-server-port", str(port)],
            stdin=subprocess.DEVNULL, stdout=self._log, stderr=subprocess.STDOUT)
        self._server = xmlrpc.client.ServerProxy(f"http://127.0.0.1:{port}/")
        deadline = time.monotonic() + 60
        while True:
            try:
                self._server.get_keyword_names()
                return
            except OSError:
                if self._process.poll() is not None or time.monotonic() > deadline:
                    self.close()
                    raise RuntimeError(f"Renode did not start, see {log_path}")
                time.sleep(0.2)

    def call(self, keyword, *args):
        result = self._server.run_keyword(keyword, [str(a) for a in args])
        if result["status"] != "PASS":
            raise RuntimeError(f"{keyword}: {result.get('error', 'failed')}")
        return result.get("return")

    def monitor(self, command):
        """Run one Renode Monitor command."""
        return self.call("ExecuteCommand", command)

    def close(self):
        self._server("close")()
        self._process.terminate()
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._process.kill()
        self._log.close()


def run(steps, out_dir: Path, *, host_delay_ms=0, unplug_after=None, alter=None, on_step=None,
        timed=False):
    """Run the closed loop and return one row (a dict keyed by COLUMNS) per control step.

    host_delay_ms  sleeps a random time before each reply, to imitate a slow computer
    unplug_after   stops sending readings after this step, to imitate a broken sensor link
    alter          called with (step, readings) and returns what to send, to imitate a bad sensor
    on_step        called with each row while the simulator is stopped; return False to end the run
    timed          adds "sent_ms" to each row: the simulated time at which its command arrived
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    console = out_dir / "console.log"
    link_log = out_dir / "link.log"
    console.unlink(missing_ok=True)
    link_log.unlink(missing_ok=True)

    barn = Barn(ROOT / "build-plant" / "libbarn.so")
    renode = Renode(out_dir / "renode.log")
    rows = []
    sent_ms = []
    try:
        renode.monitor(f"$bin=@{ROOT / 'build/zephyr/zephyr.elf'}")
        renode.call("ExecuteScript", ROOT / "sim/renode/stm32f4_disco.resc")
        renode.monitor('emulation SetGlobalQuantum "0.001"')  # coarser time slices, much faster
        renode.monitor(f"sysbus.usart2 CreateFileBackend @{console} true")
        renode.monitor(f"sysbus.usart3 CreateFileBackend @{link_log} true")
        # Used only to type into the UART. Arguments: UART, timeout, machine.
        link = renode.call("CreateTerminalTester", "sysbus.usart3", 5, "climate-node")
        link_out = SerialLog(link_log)

        # The firmware sends on each whole second, so stop half way between two sends
        renode.monitor('emulation RunFor "00:00:00.5"')
        for expected_step in range(1, steps + 1):
            renode.monitor('emulation RunFor "00:00:01"')
            lines = link_out.new_lines()
            fields = lines[0].split(",") if len(lines) == 1 else []
            if len(fields) != 6 or fields[:2] != ["$A", str(expected_step)]:
                raise RuntimeError(f"lockstep lost at step {expected_step}: received {lines!r}")
            step, heater, fan, cooling, auto = (int(f) for f in fields[1:])

            barn.step(heater, fan, cooling)
            readings = barn.read()
            row = dict(zip(COLUMNS, [step, "auto" if auto else "safe", heater, fan, cooling,
                                     *readings]))
            rows.append(row)
            if on_step and on_step(row) is False:
                break

            if host_delay_ms:
                time.sleep(random.uniform(0, host_delay_ms) / 1000)
            if unplug_after is None or step <= unplug_after:
                sent = readings if alter is None else alter(step, readings)
                reply = ",".join(str(v) for v in ["$S", step, *sent])
                renode.call("WriteLineToUart", reply, link, False)  # False: expect no echo

        if timed:
            # The tester keeps what the UART has sent, with the simulated time of each line
            for row in rows:
                found = renode.call("WaitForLineOnUart", f"$A,{row['step']},", 1, link)
                sent_ms.append(float(found["Timestamp"]))
    finally:
        renode.close()
        barn.close()

    with (out_dir / "run.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    # Added after the file is written, so that run.csv holds the same columns either way
    for row, sent in zip(rows, sent_ms):
        row["sent_ms"] = sent
    return rows


def show(row):
    if row["step"] == 1 or row["step"] % 60 == 0:
        print(f"{row['step']:>5} s  {row['mode']}  "
              f"temp {row['temp_mc'] / 1000:5.1f} C  rh {row['rh_permille'] / 10:4.1f} %  "
              f"co2 {row['co2_ppm']:>4} ppm  nh3 {row['nh3_ppb'] / 1000:4.1f} ppm  |  "
              f"heat {row['heater'] / 10:4.0f} %  fan {row['fan'] / 10:3.0f} %")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--steps", type=int, default=600, help="simulated seconds (default 600)")
    parser.add_argument("--out", type=Path, default=ROOT / "build-sim")
    args = parser.parse_args()
    if args.steps < 1:
        sys.exit("--steps must be at least 1")
    try:
        run(args.steps, args.out.resolve(), on_step=show)
    except RuntimeError as problem:
        sys.exit(f"simulation stopped: {problem}\nfirmware console: {args.out / 'console.log'}")
    print(f"\nevery step: {args.out / 'run.csv'}   firmware console: {args.out / 'console.log'}")


if __name__ == "__main__":
    main()
