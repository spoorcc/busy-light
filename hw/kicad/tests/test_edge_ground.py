# SPDX-License-Identifier: Apache-2.0
"""Ground frame at the board edge (plan 34 L4, L5): the pure functions of hand/edge_ground.py."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hand"))
import edge_ground as E  # noqa: E402


class Row(unittest.TestCase):
    def test_a_free_edge_gives_a_full_row_without_a_gap(self):
        spots = E.row(lambda a: 28.45, 14.0)
        self.assertEqual(E.gaps([a for a, _ in spots], 28.45), [])
        self.assertEqual(len(spots), round(360 / 14.0))

    def test_a_blocked_spot_moves_the_via_to_the_nearest_free_angle(self):
        spots = E.row(lambda a: None if a < 2 or a > 358 else 28.45, 15.0)
        self.assertIn((2.0, 28.45), spots)
        self.assertEqual(E.gaps([a for a, _ in spots], 28.45), [])

    def test_a_blocked_arc_is_reported_as_a_gap(self):
        spots = E.row(lambda a: None if 160 < a < 200 else 28.45, 15.0)
        found = E.gaps([a for a, _ in spots], 28.45)
        self.assertEqual(len(found), 1)
        self.assertGreater(found[0][2], E.GAP_MAX)

    def test_the_frame_keeps_the_edge_clearance(self):
        self.assertLessEqual(E.R_OUT + 0.3, 29.25)
        self.assertGreaterEqual(min(E.R_VIA) - 0.3, E.R_IN)
        self.assertLessEqual(max(E.R_VIA) + 0.3, E.R_OUT)


class Lonely(unittest.TestCase):
    def test_a_signal_via_far_from_ground_is_listed_and_a_supply_via_is_not(self):
        vias = [("GND", (0.0, 0.0)), ("/A", (1.9, 0.0)), ("/B", (2.1, 0.0)), ("+5V", (9.0, 0.0))]
        self.assertEqual(E.lonely(vias), [("/B", 2.1, 0.0, 2.1)])

    def test_a_board_without_ground_vias_lists_each_signal_via(self):
        self.assertEqual(E.lonely([("/A", (0.0, 0.0))]), [("/A", 0.0, 0.0, math.inf)])


if __name__ == "__main__":
    unittest.main()
