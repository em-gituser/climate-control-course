"""Closed loop tests: the real firmware image in Renode against the poultry house model."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))

import lockstep  # noqa: E402

OUT = ROOT / "build-robot" / "lockstep"  # CI keeps this folder when a run fails
STEPS = 900


class ClosedLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = lockstep.run(STEPS, OUT / "first")
        cls.slow_rows = lockstep.run(STEPS, OUT / "slow-host", host_delay_ms=10)

    def test_repeat_runs_are_identical_even_on_a_slow_host(self):
        first = (OUT / "first" / "run.csv").read_bytes()
        self.assertEqual(first, (OUT / "slow-host" / "run.csv").read_bytes())

    def test_controller_uses_the_readings_from_the_second_step_on(self):
        self.assertEqual(self.rows[0]["mode"], "safe")
        self.assertEqual({row["mode"] for row in self.rows[1:]}, {"auto"})

    def test_house_warms_towards_the_setpoint_and_gas_stays_within_limits(self):
        end = self.rows[-1]
        # Proportional control settles below the 24 C setpoint
        self.assertTrue(22_000 < end["temp_mc"] < 24_000, end)
        self.assertLess(max(row["co2_ppm"] for row in self.rows), 3_500)
        self.assertLess(max(row["nh3_ppb"] for row in self.rows), 25_000)

    def test_losing_the_sensor_link_puts_the_node_in_safe_mode(self):
        rows = lockstep.run(80, OUT / "unplugged", unplug_after=20)
        modes = {row["step"]: row["mode"] for row in rows}
        self.assertEqual(modes[23], "auto")  # holds the last commands through two missed readings
        self.assertEqual(modes[24], "safe")  # the third miss
        self.assertEqual((rows[-1]["heater"], rows[-1]["fan"], rows[-1]["cooling"]), (0, 300, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
