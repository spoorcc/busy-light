# SPDX-License-Identifier: Apache-2.0
"""Legal room for the revision 8 proximity rules (plan 11 S1 test, C2 and C4; HW-018).

Synthetic cases first (they can fail: a closed region, a pinned area, the overlap rule), then the stored board geometry: the
figures are pinned (1 mm2, step 0.1 mm) and the floors of plan 11 fail the test when a part has no legal centre on the 1.0 mm
placer grid or when the three module rules have no joint combination. The room reads one part alone and no part in the land."""
import math
import sys
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
BOARD = HERE.parent / "board-p1" / "busy_light_spike.kicad_pcb"
sys.path.insert(0, str(HERE.parent / "src"))

import rev8_room as R   # noqa: E402  (pure Python, needs mech_outline and pcb_full, which import pcbnew)

try:
    import pcbnew
except ImportError:      # pragma: no cover
    pcbnew = None

OPEN = lambda x0, y0, x1, y1: True    # noqa: E731  (a region with no keep-out)
SHUT = lambda x0, y0, x1, y1: False   # noqa: E731
PART = {"w": 1.0, "h": 0.5}


@unittest.skipIf(pcbnew is None, "pcbnew missing")
class Synthetic(unittest.TestCase):
    def test_rectangle_has_the_placer_margin_and_rotates(self):
        self.assertEqual(R.rect_of(PART, 0, 0, 0, margin=0.27), (-0.77, -0.52, 0.77, 0.52))
        self.assertEqual(R.rect_of(PART, 0, 0, 90, margin=0.27), (-0.52, -0.77, 0.52, 0.77))

    def test_open_region_room_is_a_disc(self):
        a = R.room_mm2(PART, [(0.0, 0.0)], 3.0, OPEN)
        self.assertAlmostEqual(a, math.pi * 9.0, delta=0.3)

    def test_closed_region_has_no_room_and_no_centre(self):
        self.assertEqual(R.room_mm2(PART, [(0.0, 0.0)], 3.0, SHUT), 0.0)
        self.assertEqual(R.grid_states(PART, [(0.0, 0.0)], 3.0, SHUT), [])

    def test_grid_centres_in_an_open_disc(self):
        sts = R.grid_states(PART, [(0.0, 0.0)], 2.0, OPEN)
        self.assertEqual(len(R.centres(sts)), 13)         # integer points within 2.0 of the origin
        self.assertEqual(len(sts), 26)                   # two rotations each

    def test_room_is_the_union_of_rotations(self):
        only_wide = lambda x0, y0, x1, y1: (x1 - x0) >= (y1 - y0)    # noqa: E731  (rotation 90 is refused)
        self.assertEqual({r for _, _, r in R.grid_states(PART, [(0.0, 0.0)], 2.0, only_wide)}, {0})

    def test_overlapping_rectangles_are_not_a_combination(self):
        near = [(0.0, 0.0, 0)]
        self.assertEqual(R.joint_combinations([PART, PART], [near, [(0.5, 0.0, 0)]]), 0)
        self.assertEqual(R.joint_combinations([PART, PART], [near, [(5.0, 0.0, 0)]]), 1)
        self.assertEqual(R.joint_combinations([PART, PART], [near, [(1.0, 0.0, 0), (5.0, 0.0, 0)]]), 1)


@unittest.skipIf(pcbnew is None or not BOARD.exists(), "pcbnew or board-p1 missing")
class StoredBoardRoom(unittest.TestCase):
    """Part extents and fixed pads of the stored board; the keep-outs of profile r58r8 (the module, strip and J1 block are
    the same in both profiles). Measured 2026-12-05 (host KiCad 10.0.8); the reviewer's 15 / 15 / 6 / 9 centres (plan 11 C2) are
    met within one centre for U8 (14 here: not reproduced exactly)."""

    @classmethod
    def setUpClass(cls):
        cls.fig = R.report(pcbnew.LoadBoard(str(BOARD)), "r58r8")

    def test_areas_pinned(self):
        for ref, want in {"U8": 13.4, "C6": 13.3, "C55": 6.4, "U6": 11.5}.items():
            self.assertAlmostEqual(self.fig["area_mm2"][ref], want, delta=1.0, msg=ref)

    def test_grid_centres_pinned(self):
        self.assertEqual(self.fig["centres"], {"U8": 14, "C6": 15, "C55": 6, "U6": 9})

    def test_floor_each_part_has_a_legal_centre(self):
        for ref in ("U8", "C6", "C55", "U6"):
            self.assertGreaterEqual(self.fig["centres"][ref], 1, ref)

    def test_floor_module_rules_have_a_joint_combination(self):
        self.assertGreaterEqual(self.fig["joint_module_rules"], 1)
        self.assertEqual(self.fig["joint_module_rules"], 488)

    def test_two_runs_are_equal(self):
        self.assertEqual(R.report(pcbnew.LoadBoard(str(BOARD)), "r58r8"), self.fig)

    def test_same_figures_under_r58(self):
        """The two profiles differ only in the SW1 courtyard, which is not in these lands."""
        self.assertEqual(R.report(pcbnew.LoadBoard(str(BOARD)), "r58"), self.fig)
