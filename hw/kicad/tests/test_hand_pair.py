# SPDX-License-Identifier: Apache-2.0
"""The hand-drawn coupled USB pair (hand/pair_coupled.py, RQ-09 and RQ-11) and the netlist sync of the hand flow."""
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE.parent / "hand"))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))

import pair_coupled as C  # noqa: E402
from hwq.thresholds import DEFAULT as THRESHOLDS  # noqa: E402

try:
    import pcbnew
    import pcb_rules as R
    import sync_netlist as S
    from test_hand_flow import new_board, smd, track
except ImportError:
    pcbnew = None


def _directions(pts):
    return [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 45 for a, b in zip(pts, pts[1:])]


class CoupledGeometry(unittest.TestCase):
    def test_offset_keeps_the_distance_and_mitres_the_corner(self):
        out = C.offset([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)], 0.2)      # right of travel with y down: +y, then -x
        self.assertEqual(out, [(0.0, 0.2), (9.8, 0.2), (9.8, 10.0)])

    def test_the_two_lines_run_one_gap_apart(self):
        p, n = C.offset(C.CENTRE, C.COUPLE / 2), C.offset(C.CENTRE, -C.COUPLE / 2)
        for (a, b), (c, d) in zip(zip(p, p[1:]), zip(n, n[1:])):
            u = (b[0] - a[0], b[1] - a[1])
            L = math.hypot(*u)
            if L < 1.0:
                continue
            gap = abs((c[0] - a[0]) * u[1] - (c[1] - a[1]) * u[0]) / L - C.WIDTH
            self.assertAlmostEqual(gap, C.GAP, places=3)
        self.assertLessEqual(C.GAP, THRESHOLDS.pair_gap_max_mm)
        self.assertGreaterEqual(C.WIDTH, THRESHOLDS.preferred_track_mm)

    def test_the_connector_tie_runs_midway_between_the_other_two_pads(self):
        pts = C.tie((63.04, 40.425), (64.39, 39.575))
        self.assertEqual(pts, [(63.04, 40.425), (63.29, 40.425), (64.14, 39.575), (64.39, 39.575)])
        for d in _directions(pts):
            self.assertLess(min(d, 45 - d), 0.2)

    def test_lines_start_and_end_on_their_pads_in_45_degree_legs(self):
        for net in ("/USB_DP", "/USB_DN"):
            pts = C.line(net)
            self.assertEqual(pts[0], C.START[net][0])
            self.assertEqual(pts[-1], C.END[net][-1])
            for d in _directions(pts):
                self.assertLess(min(d, 45 - d), 0.2, (net, pts))


@unittest.skipIf(pcbnew is None, "needs pcbnew")
class EsdArrayVias(unittest.TestCase):
    def test_no_via_of_the_connector_side_lies_in_a_pad_of_the_esd_array(self):
        """HW-008: no via in a solder pad. U16 at plan.json pose (59.5, 39.2): the pad row toward the vias is at y 38.648, pads
        0.56 mm high; via 0.6 mm; 0.05 mm growth of the fab check (pcb_rules.VIA_IN_PAD_GROW)."""
        limit = 38.648 - 0.56 / 2 - 0.05 - 0.6 / 2
        for net, (back, front) in C.J1_SIDE.items():
            self.assertEqual(back[-1], front[0], net)          # the via joins the two sides
            self.assertLessEqual(front[0][1], limit, net)


class NearPairs(unittest.TestCase):
    def test_neighbours_are_joined_shortest_first_and_far_pads_are_left_to_the_router(self):
        import route_all as RA
        pads = [("R1", "1", (0.0, 0.0), set()), ("R2", "1", (5.0, 0.0), set()), ("R3", "1", (6.0, 0.0), set()), ("U1", "1", (30.0, 0.0), set())]
        self.assertEqual([(round(d, 1), a[0], b[0]) for d, a, b in RA.near_pairs(pads)], [(1.0, "R2", "R3"), (5.0, "R1", "R2")])


@unittest.skipIf(pcbnew is None, "needs pcbnew")
class NetlistSync(unittest.TestCase):
    def test_removes_and_adds_parts_sets_nets_and_widens_tracks(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        board = pcbnew.BOARD()
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(0, 0))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(1), 0))
        t.SetWidth(pcbnew.FromMM(R.TRACK))
        board.Add(t)
        gone = pcbnew.FOOTPRINT(board)
        gone.SetReference("U99")
        board.Add(gone)
        (tmp / "n.net").write_text(
            '(export (components (comp (ref "TP1") (value "TP_X") (footprint "TestPoint:TestPoint_Pad_D1.5mm")'
            ' (tstamps "379c7f8c-b9ea-559a-b381-566f02ba2b88")))'
            ' (nets (net (code "1") (name "/A") (node (ref "TP1") (pin "1")))))')
        self.assertEqual(S.sync(board, str(tmp / "n.net")), ["TP1"])
        self.assertIsNone(board.FindFootprintByReference("U99"))       # a part that left the netlist
        fp = board.FindFootprintByReference("TP1")
        self.assertEqual([p.GetNetname() for p in fp.Pads()], ["/A"])
        self.assertTrue(fp.IsFlipped())
        self.assertTrue(fp.IsExcludedFromBOM())
        self.assertEqual(pcbnew.ToMM(t.GetWidth()), R.PREF_TRACK)
        self.assertEqual(R.PREF_TRACK, THRESHOLDS.preferred_track_mm)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Widen(unittest.TestCase):
    def test_a_widened_track_moves_off_a_pad_and_keeps_its_angles(self):
        b = new_board()
        smd(b, "R1", 45.0, 40.675, [("1", 0, 0, "OTHER")])            # 0.6 mm pad
        a = track(b, 40, 39, 41, 40, "S", pcbnew.F_Cu, w=0.15)
        m = track(b, 41, 40, 49, 40, "S", pcbnew.F_Cu, w=0.15)        # 0.17 mm from the pad at width 0.15, 0.145 at 0.2
        b.FindFootprintByReference("R1").SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(45.0), pcbnew.FromMM(40.0 + 0.5 + 0.245)))
        S.widen(b)
        self.assertEqual(pcbnew.ToMM(m.GetWidth()), S.PREF_TRACK)
        self.assertFalse(S._close(b, m))
        self.assertEqual(m.GetStart().y, m.GetEnd().y)                # still horizontal
        self.assertEqual(a.GetEnd(), m.GetStart())                    # still joined
        d = a.GetEnd() - a.GetStart()
        self.assertLessEqual(abs(abs(d.x) - abs(d.y)), 2)             # still 45 degrees


if __name__ == "__main__":
    unittest.main()
