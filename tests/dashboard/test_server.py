"""Dashboard server tests. The browser side is not tested here: the container has no browser."""
import http.client
import json
import re
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "sim")]

import lockstep  # noqa: E402
import server  # noqa: E402

OUT = ROOT / "build-robot" / "dashboard"
JSON = {"Content-Type": "application/json"}


def fake_run(steps, out_dir, *, on_step):
    for step in range(1, steps + 1):
        row = dict.fromkeys(lockstep.COLUMNS, step)
        row["mode"] = "auto"
        if on_step(row) is False:
            break


class Served(unittest.TestCase):
    """Starts a real HTTP server on a free port around one Session."""

    def serve(self, steps=5, speed=0, run=fake_run, out_dir=OUT):
        self.session = server.Session(steps, out_dir, speed=speed, run=run)
        self.httpd = server.make_server(self.session, port=0)
        thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        thread.start()
        self.session.start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)
        self.addCleanup(self.session.close)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection(*self.httpd.server_address, timeout=60)
        self.addCleanup(conn.close)
        conn.request(method, path, body, headers or {})
        response = conn.getresponse()
        return response.status, response.read()

    def control(self, **command):
        status, _ = self.request("POST", "/control", json.dumps(command), JSON)
        self.assertEqual(status, 204, command)

    def wait_for(self, condition):
        with self.session.changed:
            self.assertTrue(self.session.changed.wait_for(condition, timeout=90),
                            self.session.status())

    def wait_until_finished(self, count):
        self.wait_for(lambda: self.session.status()["state"] == "finished"
                      and len(self.session.rows) == count)

    def events(self, until_state):
        """Reads /events until the given state is announced."""
        conn = http.client.HTTPConnection(*self.httpd.server_address, timeout=60)
        self.addCleanup(conn.close)
        conn.request("GET", "/events")
        response = conn.getresponse()
        self.assertEqual(response.headers["Content-Type"], "text/event-stream")
        seen = []
        for line in response:
            field, _, value = line.decode().strip().partition(": ")
            if field == "event":
                name = value
            elif field == "data":
                seen.append((name, json.loads(value)))
                if name == "status" and seen[-1][1]["state"] == until_state:
                    return seen


class Dashboard(Served):
    def test_serves_the_page_and_the_chart_library(self):
        self.serve()
        for path in ("/", "/app.js", "/style.css", "/vendor/uPlot.iife.min.js",
                     "/vendor/uPlot.min.css"):
            status, body = self.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertTrue(body, path)

    def test_does_not_serve_files_outside_the_page_folder(self):
        self.serve()
        for path in ("/../server.py", "/%2e%2e/server.py", "/vendor/../../server.py"):
            self.assertEqual(self.request("GET", path)[0], 404, path)

    def test_streams_every_row_and_offers_the_same_rows_as_csv(self):
        self.serve(steps=5)
        seen = self.events(until_state="finished")
        self.assertEqual(seen[0][0], "reset")
        rows = [row for name, data in seen if name == "rows" for row in data]
        self.assertEqual([row["step"] for row in rows], [1, 2, 3, 4, 5])
        status, body = self.request("GET", "/run.csv")
        lines = body.decode().splitlines()
        self.assertEqual(status, 200)
        self.assertEqual(lines[0], ",".join(lockstep.COLUMNS))
        self.assertEqual(len(lines), 6)

    def test_pause_holds_the_run_and_resume_finishes_it(self):
        self.serve(steps=50, speed=10)  # 5 s unpaused, so there is time to pause
        self.wait_for(lambda: self.session.rows)
        self.control(action="pause")
        held = len(self.session.rows)
        with self.session.changed:
            self.session.changed.wait(0.5)
        self.assertEqual(len(self.session.rows), held)
        self.assertEqual(self.session.status()["state"], "paused")
        self.control(action="speed", speed=0)
        self.control(action="resume")
        self.wait_until_finished(50)

    def test_restart_begins_a_new_run(self):
        self.serve(steps=5)
        self.wait_until_finished(5)
        first = self.session.generation
        self.control(action="restart")
        self.wait_for(lambda: self.session.generation > first)
        self.wait_until_finished(5)

    def test_rejects_requests_it_does_not_understand(self):
        self.serve()
        post = lambda body, headers=JSON, path="/control": self.request("POST", path, body, headers)[0]
        self.assertEqual(post('{"action": "pause"}', {"Content-Type": "text/plain"}), 415)
        self.assertEqual(post('{"action": "pause"}', path="/other"), 404)
        for body in ("", "not json", "[]", "{}", '{"action": "explode"}',
                     '{"action": "speed", "speed": 7}', '{"action": "speed", "speed": "60"}',
                     '{"action": "speed", "speed": true}', " " * 2000):
            self.assertEqual(post(body), 400, body[:40])

    def test_a_failed_simulation_is_reported_to_the_browser(self):
        def broken(steps, out_dir, *, on_step):
            raise RuntimeError("no simulator here")

        self.serve(run=broken)
        seen = self.events(until_state="error")
        self.assertEqual(seen[-1][1]["error"], "no simulator here")


class WithTheSimulator(Served):
    def test_pausing_and_restarting_do_not_change_the_results(self):
        self.serve(steps=30, speed=60, run=lockstep.run, out_dir=OUT)
        self.wait_for(lambda: self.session.rows)
        self.control(action="pause")
        self.control(action="resume")
        self.wait_until_finished(30)
        first = list(self.session.rows)
        self.control(action="speed", speed=0)
        self.control(action="restart")
        self.wait_for(lambda: self.session.generation == 2)
        self.wait_until_finished(30)
        self.assertEqual(first, self.session.rows)
        self.assertEqual(self.request("GET", "/run.csv")[1], (OUT / "run.csv").read_bytes().replace(b"\r\n", b"\n"))


class PageMatchesFirmware(unittest.TestCase):
    def test_limits_on_the_page_are_the_controller_defaults(self):
        page = (ROOT / "dashboard/static/app.js").read_text()
        header = (ROOT / "lib/climate/include/climate/controller.hpp").read_text()
        for name in ("temp_setpoint_mc", "rh_limit_permille", "co2_limit_ppm", "nh3_limit_ppb"):
            shown = int(re.search(rf"\b{name}: (\d+)", page)[1])
            used = int(re.search(rf"\b{name} = ([\d']+);", header)[1].replace("'", ""))
            self.assertEqual(shown, used, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
