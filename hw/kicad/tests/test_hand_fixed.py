# SPDX-License-Identifier: Apache-2.0
"""The fixed tracks of the hand flow (hand/fixed_tracks.py): angles, widths and drawing."""
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hand"))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))

from hwq.thresholds import DEFAULT  # noqa: E402

try:
    import pcbnew

    import fixed_tracks as F
    from test_hand_flow import net, new_board
except ImportError:
    pcbnew = None


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class FixedTracks(unittest.TestCase):
    def test_every_track_is_at_least_the_preferred_width(self):
        for name, layer, width, _pts in F.TRACKS:
            if layer != "via":
                self.assertGreaterEqual(width, DEFAULT.preferred_track_mm, name)

    def test_long_legs_run_at_45_degree_steps(self):
        for name, layer, _w, pts in F.TRACKS:
            if layer == "via":
                continue
            for a, b in zip(pts, pts[1:]):
                if math.dist(a, b) < 0.3:       # short jog into a pad
                    continue
                off = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 45
                self.assertLess(min(off, 45 - off), 3.0, (name, a, b))

    def test_draw_puts_tracks_and_vias_on_the_named_net(self):
        b = new_board()
        net(b, "S")
        F.draw(b, [("S", "F.Cu", 0.2, [(40, 40), (41, 40), (42, 41)]), ("S", "via", 0, [(42, 41)])])
        items = list(b.GetTracks())
        self.assertEqual(sorted(i.GetClass() for i in items), ["PCB_TRACK", "PCB_TRACK", "PCB_VIA"])
        self.assertEqual({i.GetNetname() for i in items}, {"S"})

    def test_a_net_that_the_board_does_not_have_is_an_error(self):
        with self.assertRaises(ValueError):
            F.draw(new_board(), [("GONE", "F.Cu", 0.2, [(40, 40), (41, 40)])])
