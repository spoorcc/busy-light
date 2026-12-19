# SPDX-License-Identifier: Apache-2.0
"""Plan 30 section 4.6 (D111): the hand-plan pose of the sensor follows the ring axis."""

import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "mech" / "analysis"))
import orientation_sensor_axis as axis  # noqa: E402

RING_RADIUS_MM = 15.0  # the sensor sits well inside the ring (about 29 mm radius)
PLAN = ROOT / "hw" / "kicad" / "hand" / "plan.json"
SENSOR_REFS = ("U17", "R30", "R31", "C61", "C62", "C63", "TP15", "TP16", "TP17")


class SensorAxis(unittest.TestCase):
    def test_rotation_is_the_ring_direction(self):
        self.assertAlmostEqual(axis.sensor_rotation_deg(), -24.5, places=1)

    def test_plan_pose_of_u17_matches_the_axis(self):
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        x, y, rot = plan["U17"]
        self.assertAlmostEqual(rot, axis.sensor_rotation_deg(), places=1)
        self.assertTrue(
            math.hypot(x - 40.0, y - 40.0) < RING_RADIUS_MM, "sensor is inside the ring"
        )

    def test_every_sensor_part_has_a_pose(self):
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        for ref in SENSOR_REFS:
            self.assertIn(ref, plan)


if __name__ == "__main__":
    unittest.main()
