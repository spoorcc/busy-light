# SPDX-License-Identifier: Apache-2.0
"""Hand-routing flow of hw/kicad/hand (plan 22 S5): the clearance kit, the candidate paths, the GND patch and return vias of the USB pair
(plan 24, HW-025), the via pruning and the hand placement, on synthetic boards. Needs pcbnew (KiCad Python): skipped without it."""
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HAND = Path(__file__).resolve().parent.parent / "hand"
sys.path.insert(0, str(HAND))
sys.path.insert(0, str(HAND.parent / "gen"))

try:
    import pcbnew

    import hand_place
    import kit
    import simplify
    import usb_gnd_patch as UP
except ImportError:
    pcbnew = None

X0, Y0, W, H = 30.0, 30.0, 40.0, 30.0


def mm(v):
    return pcbnew.FromMM(v)


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def new_board():
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    edge = pcbnew.PCB_SHAPE(b)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(vec(X0, Y0))
    edge.SetEnd(vec(X0 + W, Y0 + H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(0.1))
    b.Add(edge)
    return b


def net(b, name):
    n = b.FindNet(name)
    if n is None or n.GetNetCode() == 0 and name:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def track(b, x0, y0, x1, y1, name, layer, w=0.2):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(vec(x0, y0))
    t.SetEnd(vec(x1, y1))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net(b, name))
    b.Add(t)
    return t


def via(b, x, y, name):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(vec(x, y))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(net(b, name))
    b.Add(v)
    return v


def rule_area(b, name, x0, y0, x1, y1, no_vias=True):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    z.SetDoNotAllowVias(no_vias)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowZoneFills(False)
    z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(mm(x), mm(y))
    b.Add(z)
    return z


def smd(b, ref, x, y, pads):
    """A footprint with SMD pads [(number, dx, dy, net)] on F.Cu."""
    f = pcbnew.FOOTPRINT(b)
    f.SetReference(ref)
    f.SetPosition(vec(x, y))
    for num, dx, dy, nm in pads:
        p = pcbnew.PAD(f)
        p.SetNumber(num)
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
        p.SetPosition(vec(x + dx, y + dy))
        p.SetNet(net(b, nm))
        f.Add(p)
    b.Add(f)
    return f


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Geometry(unittest.TestCase):
    def test_a_point_is_rounded_to_a_tenth_of_a_micrometre(self):
        self.assertEqual(kit.r4((1.23456789, 2.00004999)), (1.2346, 2.0))

    def test_distance_of_a_point_to_a_segment(self):
        self.assertAlmostEqual(kit.pt_seg((5, 3), (0, 0), (10, 0)), 3.0)
        self.assertAlmostEqual(kit.pt_seg((-3, 4), (0, 0), (10, 0)), 5.0)          # beyond the end: distance to the end point

    def test_distance_of_two_segments_and_a_crossing(self):
        self.assertAlmostEqual(kit.seg_seg((0, 0), (10, 0), (0, 2), (10, 2)), 2.0)
        self.assertEqual(kit.seg_seg((0, 0), (10, 10), (0, 10), (10, 0)), 0.0)

    def test_a_segment_inside_a_polygon_has_distance_zero(self):
        poly = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertTrue(kit.inside((5, 5), poly))
        self.assertFalse(kit.inside((15, 5), poly))
        self.assertEqual(kit.seg_poly((4, 4), (6, 6), poly), 0.0)
        self.assertAlmostEqual(kit.seg_poly((12, 2), (12, 8), poly), 2.0)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Paths(unittest.TestCase):
    @staticmethod
    def legs_ok(pts):
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            if not (abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6):
                return False
        return True

    def test_every_candidate_has_45_degree_legs_and_turns_of_at_most_90_degrees(self):
        for legs in (1, 2, 3):
            for pts in kit.octi_paths((0, 0), (6.0, 2.5), legs, three_leg_max=2.0, jogs=True):
                self.assertTrue(self.legs_ok(pts), pts)
                self.assertEqual(pts[0], (0, 0))
                self.assertEqual(pts[-1], (6.0, 2.5))
                for p, q, r in zip(pts, pts[1:], pts[2:]):
                    d1, d2 = (q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1])
                    self.assertGreaterEqual(d1[0] * d2[0] + d1[1] * d2[1], -1e-6)

    def test_aligned_points_have_a_one_leg_candidate(self):
        self.assertEqual([[(0, 0), (5, 0)]], kit.octi_paths((0, 0), (5, 0), 1))
        self.assertEqual([], kit.octi_paths((0, 0), (5, 2), 1))

    def test_best_path_takes_the_straight_leg_when_free_and_a_detour_around_a_track(self):
        b = new_board()
        m = kit.Model(b)
        got = kit.best_path(m, "A", "F.Cu", (40.0, 40.0), (46.0, 40.0), 0.2, max_legs=3)
        self.assertEqual(got[0], [(40.0, 40.0), (46.0, 40.0)])
        track(b, 43.0, 39.0, 43.0, 41.0, "B", pcbnew.F_Cu)
        m = kit.Model(b)
        got = kit.best_path(m, "A", "F.Cu", (40.0, 40.0), (46.0, 40.0), 0.2, max_legs=3, reach=3.0)
        self.assertIsNotNone(got)
        self.assertGreaterEqual(m.path_gap("A", "F.Cu", got[0], 0.2), kit.CL)
        self.assertGreater(len(got[0]), 2)

    def test_best_path_returns_none_when_a_wall_blocks_every_candidate(self):
        b = new_board()
        track(b, 43.0, 30.5, 43.0, 59.5, "B", pcbnew.F_Cu)
        m = kit.Model(b)
        self.assertIsNone(kit.best_path(m, "A", "F.Cu", (40.0, 40.0), (46.0, 40.0), 0.2, max_legs=3, reach=2.0))

    def test_string_pulling_removes_a_needless_corner(self):
        b = new_board()
        m = kit.Model(b)
        out = kit.pull(m, "A", "F.Cu", [(40.0, 40.0), (43.0, 40.0), (46.0, 40.0)], 0.2)
        self.assertEqual(out, [(40.0, 40.0), (46.0, 40.0)])


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class ModelGaps(unittest.TestCase):
    def test_gap_between_tracks_of_two_nets_is_the_edge_distance(self):
        b = new_board()
        track(b, 40, 40, 50, 40, "A", pcbnew.F_Cu, 0.2)
        m = kit.Model(b)
        self.assertAlmostEqual(m.track_gap("B", "F.Cu", (40, 41), (50, 41), 0.2), 1.0 - 0.2, places=3)
        self.assertGreaterEqual(m.track_gap("B", "B.Cu", (40, 40.1), (50, 40.1), 0.2), 1.0)       # another layer: the track is not counted

    def test_a_via_keeps_its_gap_to_a_track_of_another_net(self):
        b = new_board()
        track(b, 40, 40, 50, 40, "A", pcbnew.F_Cu, 0.2)
        m = kit.Model(b)
        self.assertLess(m.via_gap("B", (45, 40.4)), kit.CL)
        self.assertGreater(m.via_gap("B", (45, 41.5)), kit.CL)

    def test_a_no_via_area_stops_every_net_but_ground(self):
        b = new_board()
        rule_area(b, "usb_novia_1", 40, 40, 46, 44)
        m = kit.Model(b)
        self.assertEqual(len(m.via_keepouts), 1)
        self.assertLess(m.via_gap("+5V", (43, 42)), kit.CL)
        self.assertGreater(m.via_gap("GND", (43, 42)), kit.CL)           # a ground via is a return via of the patch
        self.assertGreater(m.via_gap("+5V", (50, 42)), kit.CL)
        self.assertEqual(m.keepouts, [])                                  # tracks may cross the area


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class GndPatch(unittest.TestCase):
    def pair_board(self):
        b = new_board()
        smd(b, "J9", 35, 55, [("1", 0, 0, "GND"), ("2", 1, 0, "+5V"), ("3", 2, 0, "/USB_DP"), ("4", 3, 0, "/USB_DN")])
        track(b, 45, 40, 55, 40, "/USB_DP", pcbnew.B_Cu, 0.15)
        track(b, 45, 40.5, 55, 40.5, "/USB_DN", pcbnew.B_Cu, 0.15)
        via(b, 45, 40, "/USB_DP")
        via(b, 45, 40.5, "/USB_DN")
        return b

    @staticmethod
    def step(src, dst, report, *flags):
        code = "import sys; sys.argv = ['usb_gnd_patch.py', %r, %r, %r] + %r; import runpy; runpy.run_path(%r, run_name='__main__')" % (
            src, dst, report, list(flags), str(HAND / "usb_gnd_patch.py"))
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)

    def run_step(self, b, *flags):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep_path = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb"), os.path.join(d, "r.json")
            pcbnew.SaveBoard(src, b)
            r = self.step(src, dst, rep_path, *flags)
            out = pcbnew.LoadBoard(dst) if os.path.exists(dst) else None
            rep = json.load(open(rep_path)) if os.path.exists(rep_path) else None
            return r, out, rep

    def test_the_convex_hull_and_its_area(self):
        hull = UP.convex_hull([(0, 0), (4, 0), (4, 3), (0, 3), (2, 1), (1, 2)])
        self.assertEqual(len(hull), 4)
        self.assertAlmostEqual(UP.poly_area(hull), 12.0)

    def test_the_step_adds_a_gnd_zone_on_in2_a_no_via_area_and_return_vias_within_2_mm(self):
        r, out, rep = self.run_step(self.pair_board())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        zones = [z for z in out.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.In2_Cu)]
        self.assertEqual(len(zones), 1)
        self.assertTrue(any(z.GetIsRuleArea() and z.GetZoneName().startswith("usb_novia") for z in out.Zones()))
        self.assertEqual(rep["pair_vias"], 2)
        gvias = [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)) for v in out.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
        self.assertEqual(len(gvias), 2)
        for gv in gvias:
            self.assertLessEqual(min(math.hypot(gv[0] - px, gv[1] - py) for px, py in ((45, 40), (45, 40.5))), UP.RETURN_MAX)

    def test_the_patch_covers_the_b_cu_tracks_with_its_margin(self):
        r, out, rep = self.run_step(self.pair_board())
        z = [z for z in out.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In2_Cu)][0]
        ol = z.Outline().COutline(0)
        xs = [pcbnew.ToMM(ol.CPoint(i).x) for i in range(ol.PointCount())]
        ys = [pcbnew.ToMM(ol.CPoint(i).y) for i in range(ol.PointCount())]
        self.assertLessEqual(min(xs), 45 - UP.MARGIN + 0.01)
        self.assertGreaterEqual(max(xs), 55 + UP.MARGIN - 0.01)
        self.assertLessEqual(min(ys), 40 - UP.MARGIN + 0.01)
        self.assertGreaterEqual(max(ys), 40.5 + UP.MARGIN - 0.01)

    def test_a_board_without_a_b_cu_pair_track_is_refused(self):
        b = new_board()
        net(b, "/USB_DP")
        track(b, 45, 40, 55, 40, "/USB_DP", pcbnew.F_Cu)
        r, out, rep = self.run_step(b)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nothing to cover", r.stdout)

    def test_the_final_step_removes_the_no_via_areas_and_keeps_zone_and_vias(self):
        with tempfile.TemporaryDirectory() as d:
            src, mid, fin = (os.path.join(d, n) for n in ("in.kicad_pcb", "mid.kicad_pcb", "fin.kicad_pcb"))
            pcbnew.SaveBoard(src, self.pair_board())
            r1 = self.step(src, mid, os.path.join(d, "r1.json"))
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            r2 = self.step(mid, fin, os.path.join(d, "r2.json"), "--final")
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            out2 = pcbnew.LoadBoard(fin)
            self.assertFalse(any(z.GetIsRuleArea() and z.GetZoneName().startswith("usb_novia") for z in out2.Zones()))
            self.assertTrue(any(not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.In2_Cu) for z in out2.Zones()))
            self.assertEqual(len([v for v in out2.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]), 2)    # none added twice

    def test_the_reserve_step_writes_a_no_via_area(self):
        b = new_board()
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb")
            pcbnew.SaveBoard(src, b)
            code = "import sys; sys.argv = ['x', %r, %r, '40,40,46,44', '--reserve']; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, str(HAND / "usb_gnd_patch.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = pcbnew.LoadBoard(dst)
        areas = [z for z in out.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "usb_novia_reserve"]
        self.assertEqual(len(areas), 1)
        self.assertTrue(areas[0].GetDoNotAllowVias())
        self.assertFalse(areas[0].GetDoNotAllowTracks())


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PruneAndPlace(unittest.TestCase):
    def test_a_via_used_by_one_layer_only_is_removed_and_a_via_between_two_layers_stays(self):
        b = new_board()
        track(b, 40, 40, 45, 40, "S", pcbnew.F_Cu)
        via(b, 45, 40, "S")                                    # one layer only: needless
        track(b, 40, 50, 45, 50, "T", pcbnew.F_Cu)
        via(b, 45, 50, "T")
        track(b, 45, 50, 50, 50, "T", pcbnew.B_Cu)             # two layers: needed
        self.assertEqual(simplify.prune_vias(b), 1)
        left = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
        self.assertEqual([v.GetNetname() for v in left], ["T"])

    def test_plane_vias_are_never_pruned(self):
        b = new_board()
        via(b, 45, 40, "GND")
        via(b, 46, 40, "+5V")
        self.assertEqual(simplify.prune_vias(b), 0)

    def test_hand_placement_moves_and_turns_the_listed_parts_and_the_followers(self):
        b = new_board()
        smd(b, "U16", 40, 40, [("1", 0, 0, "A")])
        smd(b, "C4", 42, 40, [("1", 0, 0, "B")])
        smd(b, "U7", 50, 50, [("1", 0, 0, "C")])
        hand_place.apply(b, {"U16": (45.0, 42.0, 90.0), "U7": (51.0, 52.0, 0.0)})
        u16 = b.FindFootprintByReference("U16")
        self.assertAlmostEqual(pcbnew.ToMM(u16.GetPosition().x), 45.0, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(u16.GetPosition().y), 42.0, places=3)
        self.assertAlmostEqual(u16.GetOrientationDegrees(), 90.0, places=3)
        c4 = b.FindFootprintByReference("C4")                  # follows U7 (FOLLOW): moved by the same shift (+1, +2)
        self.assertAlmostEqual(pcbnew.ToMM(c4.GetPosition().x), 43.0, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(c4.GetPosition().y), 42.0, places=3)


if __name__ == "__main__":
    unittest.main()
