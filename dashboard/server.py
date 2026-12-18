#!/usr/bin/env python3
"""Serve the dashboard and stream the lockstep simulation to it.

  GET  /          the dashboard page
  GET  /events    server-sent events: "reset", "status" and "rows"
  GET  /run.csv   the current run, for saving and replaying later
  POST /control   JSON: {"action": "pause" | "resume" | "restart"} or {"action": "speed", "speed": n}

The simulator is stopped between steps, so pausing or slowing the feed cannot change the results.
"""
import argparse
import json
import sys
import threading
import time
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim"))

import lockstep  # noqa: E402

SPEEDS = (1, 10, 60, 0)  # simulated seconds per real second; 0 means as fast as possible


class Session:
    """Runs the simulation in a background thread and keeps every row for the browsers."""

    def __init__(self, steps, out_dir: Path, speed=60, run=lockstep.run):
        self.changed = threading.Condition()
        self.rows = []
        self.generation = 0
        self.speed = speed
        self.paused = False
        self.closing = False
        self._restart = False
        self._phase = "starting"
        self._error = ""
        self._due = 0.0
        self._steps, self._out_dir, self._run = steps, out_dir, run
        self._thread = threading.Thread(target=self._work, daemon=True)

    def start(self):
        self._thread.start()

    def close(self):
        with self.changed:
            self.closing = True
            self.changed.notify_all()
        if self._thread.is_alive():
            self._thread.join(timeout=30)

    def status(self):
        """Call with self.changed held."""
        state = "paused" if self.paused and self._phase == "running" else self._phase
        return {"state": state, "speed": self.speed, "error": self._error}

    def control(self, action, speed=None):
        with self.changed:
            if action == "pause":
                self.paused = True
            elif action == "resume":
                self.paused = False
            elif action == "restart":
                self.paused = False
                self._restart = True
            elif action == "speed" and type(speed) is int and speed in SPEEDS:
                self.speed = speed
            else:
                raise ValueError("unknown action or speed")
            self._due = 0.0
            self.changed.notify_all()

    def _work(self):
        while not self.closing:
            with self.changed:
                self._restart = False
                self.rows = []
                self.generation += 1
                self._phase, self._error = "starting", ""
                self.changed.notify_all()
            try:
                self._run(self._steps, self._out_dir, on_step=self._on_step)
                phase, error = "finished", ""
            except Exception as problem:  # shown on the page rather than lost in a thread
                phase, error = "error", str(problem)
                print(f"simulation failed: {problem}", file=sys.stderr)
            with self.changed:
                if not self._restart:
                    self._phase, self._error = phase, error
                    self.changed.notify_all()
                    self.changed.wait_for(lambda: self._restart or self.closing)

    def _on_step(self, row):
        with self.changed:
            self.rows.append(row)
            self._phase = "running"
            self.changed.notify_all()
            # Hold the simulator here while paused, or until the next step is due
            while not (self.closing or self._restart):
                if self.paused:
                    self.changed.wait()
                    continue
                if not self.speed:
                    break
                now = time.monotonic()
                if not self._due:
                    self._due = now + 1 / self.speed
                if now >= self._due:
                    self._due = max(self._due + 1 / self.speed, now)
                    break
                self.changed.wait(self._due - now)
            return not (self.closing or self._restart)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, session: Session, **kwargs):
        self.session = session
        super().__init__(*args, directory=str(ROOT / "dashboard/static"), **kwargs)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/events":
            self._stream()
        elif path == "/run.csv":
            self._download()
        else:
            super().do_GET()

    def do_POST(self):
        # Requiring JSON stops other web pages from sending commands without a preflight
        if self.path != "/control":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            self.send_error(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if not 0 < length <= 1000:
                raise ValueError("bad length")
            body = json.loads(self.rfile.read(length))
            self.session.control(body["action"], body.get("speed"))
        except (ValueError, KeyError, TypeError, AttributeError):
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()

    def _download(self):
        with self.session.changed:
            rows = list(self.session.rows)
        lines = [",".join(lockstep.COLUMNS)]
        lines += [",".join(str(row[name]) for name in lockstep.COLUMNS) for row in rows]
        body = ("\n".join(lines) + "\n").encode()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/csv")
        self.send_header("Content-Disposition", 'attachment; filename="run.csv"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _event(self, name, data):
        self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())

    def _stream(self):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        session = self.session
        generation, sent, status = None, 0, None

        def news():
            return (session.closing or session.generation != generation
                    or len(session.rows) > sent or session.status() != status)

        try:
            while not session.closing:
                with session.changed:
                    session.changed.wait_for(news, timeout=10)
                    new_run = session.generation != generation
                    if new_run:
                        generation, sent = session.generation, 0
                    rows = session.rows[sent:]
                    sent += len(rows)
                    current = session.status()
                if new_run:
                    self._event("reset", {"generation": generation})
                if rows:
                    self._event("rows", rows)
                if current != status:
                    status = current
                    self._event("status", status)
                elif not rows and not new_run:
                    self.wfile.write(b": keep-alive\n\n")
                self.wfile.flush()
                time.sleep(0.1)  # send rows in batches when running flat out
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser went away


def make_server(session: Session, host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), partial(Handler, session=session))
    server.daemon_threads = True
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1",
                        help="use 0.0.0.0 only inside a container with a published port")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--steps", type=int, default=3600, help="length of a run in seconds")
    parser.add_argument("--speed", type=int, default=60, choices=SPEEDS)
    args = parser.parse_args()

    session = Session(args.steps, ROOT / "build-sim" / "dashboard", speed=args.speed)
    server = make_server(session, args.host, args.port)
    session.start()
    print(f"dashboard: http://localhost:{server.server_address[1]}   (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        session.close()
        server.server_close()


if __name__ == "__main__":
    main()
