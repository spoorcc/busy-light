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
from unittest import mock
from pathlib import Path

HAND = Path(__file__).resolve().parent.parent / "hand"
sys.path.insert(0, str(HAND))
sys.path.insert(0, str(HAND.parent / "gen"))
from part_pins import U7_OUT  # noqa: E402

try:
    import pcbnew

    import hand_place
    import kit
    import simplify
    import drop_loops
    import pair_match
    import tidy
    import widen
    import repair
    import route_all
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
class InputFields(unittest.TestCase):
    def test_the_flow_takes_the_sourcing_fields_from_the_schematic_of_the_netlist(self):
        """The input board is a snapshot: without this step a rerun brings back a replaced part number (U9, 2026-12-16)."""
        text = (Path(__file__).resolve().parents[1] / "hand" / "run_hand.sh").read_text(encoding="utf-8")
        step = "pcb_sourcing.py ring_src.kicad_pcb \"$(dirname \"$NET\")/full.kicad_sch\""
        self.assertIn(step, text)
        self.assertLess(text.index("ring_src.kicad_pcb          #"), text.index(step))
        self.assertLess(text.index(step), text.index("sync_netlist.py ring_src.kicad_pcb"))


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

    class FakeModel:
        """Gap of a straight path 0.17 mm (above the floor CL, below CL_PREF), of every path with a corner 0.5 mm."""

        @staticmethod
        def path_gap(net, layer, pts, w, stop=None):
            return 0.17 if len(pts) == 2 else 0.5

    def test_best_path_prefers_the_roomy_gap_when_it_costs_little(self):
        got = kit.best_path(self.FakeModel, "A", "F.Cu", (0.0, 0.0), (6.0, 0.0), 0.2, max_legs=3)
        self.assertGreaterEqual(got[1], kit.CL_PREF)
        self.assertLess(kit.length(got[0]), 6.0 * kit.PREF_SLACK + kit.PREF_ADD)

    def test_best_path_keeps_the_tight_path_when_the_roomy_one_is_much_longer(self):
        with mock.patch.object(kit, "PREF_SLACK", 1.0), mock.patch.object(kit, "PREF_ADD", 0.0):
            got = kit.best_path(self.FakeModel, "A", "F.Cu", (0.0, 0.0), (6.0, 0.0), 0.2, max_legs=3)
        self.assertEqual(got[0], [(0.0, 0.0), (6.0, 0.0)])

    def test_pull_need_never_asks_for_more_than_the_old_path_had(self):
        self.assertAlmostEqual(kit.pull_need(self.FakeModel, "A", "F.Cu", [(0, 0), (6, 0)], 0.2), 0.17)
        self.assertEqual(kit.pull_need(self.FakeModel, "A", "F.Cu", [(0, 0), (3, 0), (6, 3)], 0.2), kit.CL_PREF)
        self.assertEqual(kit.pull_need(self.FakeModel, "A", "F.Cu", [(0, 0), (1, 0)], 0.2), 0.17)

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


def tht(b, ref, x, y, name, drill=0.4):
    f = pcbnew.FOOTPRINT(b)
    f.SetReference(ref)
    f.SetPosition(vec(x, y))
    p = pcbnew.PAD(f)
    p.SetNumber("1")
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetLayerSet(pcbnew.LSET.AllCuMask())
    p.SetSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
    p.SetPosition(vec(x, y))
    p.SetNet(net(b, name))
    f.Add(p)
    b.Add(f)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class HoleToHole(unittest.TestCase):
    def test_a_via_keeps_the_hole_to_hole_distance_to_the_drill_of_a_pad(self):
        b = new_board()
        tht(b, "J9", 45, 40, "VBUS", 0.4)
        m = kit.Model(b)
        self.assertEqual(m.via_gap("A", (45.6, 40.0)), -1.0)          # 0.6 - 0.2 - 0.15 = 0.25 mm between the holes, the rule is 0.45
        self.assertGreater(m.via_gap("A", (46.5, 40.0)), 0.0)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class JoinWidth(unittest.TestCase):
    """The width of the repair step's join: the full width for an island on the current path, the branch width only for a true branch."""

    def test_an_island_with_a_main_path_pad_gets_the_full_width(self):
        self.assertEqual(repair.join_width("VBUS", [("TVS1", "1")], []), 0.65)
        self.assertEqual(repair.join_width("VBUS", [("J1", "A9")], []), 0.65)

    def test_an_island_with_a_wide_track_gets_the_full_width(self):
        self.assertEqual(repair.join_width("VBUS_IC", [], [0.65, 0.2]), 0.65)

    def test_a_branch_island_gets_the_branch_width(self):
        self.assertEqual(repair.join_width("VBUS", [("C9", "1")], [0.2]), 0.2)

    def test_a_signal_net_keeps_its_own_width(self):
        self.assertEqual(repair.join_width("/FAULT_N", [("R1", "1")], []), 0.2)     # the preferred width (RQ-08), not the minimum


class Islands(unittest.TestCase):
    def two_pads(self, gap):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 50, 40, [("1", 0, 0, "S")])
        track(b, 40, 40, 44, 40, "S", pcbnew.F_Cu)
        track(b, 44 + gap, 40, 50, 40, "S", pcbnew.F_Cu)
        return b

    def test_a_gap_in_a_net_gives_two_islands_and_no_gap_one(self):
        self.assertEqual(len(repair.Graph(kit.Model(self.two_pads(2.0)), "S").islands()), 2)
        self.assertEqual(len(repair.Graph(kit.Model(self.two_pads(0.0)), "S").islands()), 1)

    def test_a_track_that_ends_on_the_inside_of_another_belongs_to_its_island(self):
        b = self.two_pads(0.0)
        track(b, 47, 40, 47, 44, "S", pcbnew.F_Cu)                    # a branch that starts on the middle of the run
        self.assertEqual(len(repair.Graph(kit.Model(b), "S").islands()), 1)

    def test_vias_and_through_hole_pads_of_a_plane_net_join_its_plane(self):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "GND")])
        smd(b, "R2", 50, 40, [("1", 0, 0, "GND")])
        via(b, 41, 40, "GND")
        via(b, 51, 40, "GND")
        tht(b, "J9", 60, 40, "GND")
        g = repair.Graph(kit.Model(b), "GND")
        plane = [i for i in g.islands() if ("plane", 0) in i]
        self.assertEqual(len(plane), 1)
        self.assertEqual(sum(1 for x in plane[0] if x[0] == "via"), 2)          # both vias are on the plane
        self.assertEqual(sum(1 for x in plane[0] if x[0] == "pad"), 1)          # and the through-hole pad
        self.assertEqual(len(g.islands()), 3)                                   # the two surface pads are islands of their own

    def test_a_dangling_track_is_removed_and_a_track_between_two_pads_stays(self):
        b = self.two_pads(0.0)
        track(b, 47, 40, 47, 44, "S", pcbnew.F_Cu)                    # starts on the run, ends on nothing
        self.assertEqual(repair.drop_dangling(b), 1)
        self.assertEqual(len([t for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]), 2)

    def test_the_repair_step_joins_two_islands_of_a_signal_net(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = (os.path.join(d, n) for n in ("in.kicad_pcb", "out.kicad_pcb", "r.json"))
            b = self.two_pads(3.0)
            track(b, 44, 40, 44, 41, "S", pcbnew.F_Cu)                # the run ends are given pieces that touch each other's island
            smd(b, "J9", 35, 55, [("1", 0, 0, "GND"), ("2", 1, 0, "+5V")])
            pcbnew.SaveBoard(src, b)
            code = "import sys; sys.argv = ['repair.py', %r, %r, %r]; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, rep, str(HAND / "repair.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            res = json.load(open(rep))
            self.assertEqual(res["failed"], [])
            self.assertTrue(any(j.startswith("S ") for j in res["joined"]))
            out = pcbnew.LoadBoard(dst)
            self.assertEqual(len(repair.Graph(kit.Model(out), "S").islands()), 1)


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
class KinkRemover(unittest.TestCase):
    def run_simplify(self, b, direct_deg=None):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb"), os.path.join(d, "r.json")
            pcbnew.SaveBoard(src, b)
            pre = "" if direct_deg is None else "import sys; sys.path[:0] = [%r, %r]; import kit; kit.DIRECT_DEG = %r; " % (str(HAND), str(HAND.parent / "gen"), direct_deg)
            code = pre + "import sys; sys.argv = ['simplify.py', %r, %r, %r]; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, rep, str(HAND / "simplify.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = pcbnew.LoadBoard(dst)
            return [(round(pcbnew.ToMM(t.GetStart().x), 2), round(pcbnew.ToMM(t.GetStart().y), 2), round(pcbnew.ToMM(t.GetEnd().x), 2), round(pcbnew.ToMM(t.GetEnd().y), 2))
                    for t in out.GetTracks() if t.GetClass() == "PCB_TRACK"]

    def test_a_v_between_two_pads_becomes_one_straight_leg(self):
        """The wedge between two thermal pads of one net (one corner, two segments) is a straight piece when one fits."""
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 40, 42, [("1", 0, 0, "S")])
        track(b, 40, 40, 39, 41, "S", pcbnew.F_Cu)
        track(b, 39, 41, 40, 42, "S", pcbnew.F_Cu)
        tracks = self.run_simplify(b)
        self.assertEqual(len(tracks), 1, tracks)
        (x0, y0, x1, y1), = tracks
        self.assertEqual(sorted([(x0, y0), (x1, y1)]), [(40.0, 40.0), (40.0, 42.0)])

    def test_a_jog_of_a_few_degrees_off_the_grid_becomes_one_straight_track(self):
        """Owner review 2026-12-11: two pads 5 degrees off the 45 degree line are joined by one straight track, not a diagonal with a short jog."""
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 42.05, 41.7, [("1", 0, 0, "S")])
        track(b, 40, 40, 41.7, 41.7, "S", pcbnew.F_Cu)
        track(b, 41.7, 41.7, 42.05, 41.7, "S", pcbnew.F_Cu)
        tracks = self.run_simplify(b, direct_deg=7.0)
        self.assertEqual(len(tracks), 1, tracks)
        (x0, y0, x1, y1), = tracks
        self.assertEqual(sorted([(x0, y0), (x1, y1)]), [(40.0, 40.0), (42.05, 41.7)])
        self.assertEqual(len(self.run_simplify(b)), 2)                    # off by default: RQ-02 allows an off-grid segment of at most 0.3 mm

    def test_direct_links_are_short_and_close_to_the_grid(self):
        with mock.patch.object(kit, "DIRECT_DEG", 7.0):
            self.assertTrue(kit.direct_ok((0, 0), (2.0, 1.7)))         # 40.4 degrees: 4.6 off the diagonal
            self.assertTrue(kit.direct_ok((0, 0), (2.0, 0.1)))         # almost horizontal
            self.assertFalse(kit.direct_ok((0, 0), (2.7, 0.57)))       # 11.9 degrees from horizontal: owner review, looked wrong
        self.assertFalse(kit.direct_ok((0, 0), (2.0, 1.7)))            # off by default
        self.assertFalse(kit.direct_ok((0, 0), (2.0, 1.0)))            # 26.6 degrees: 18 off
        self.assertFalse(kit.direct_ok((0, 0), (5.0, 4.5)))            # too long

    def test_a_corner_that_a_straight_leg_cannot_replace_stays(self):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 43, 42, [("1", 0, 0, "S")])              # not on a straight 45 degree or axis line: needs two legs
        track(b, 40, 40, 41, 40, "S", pcbnew.F_Cu)
        track(b, 41, 40, 43, 42, "S", pcbnew.F_Cu)
        self.assertEqual(len(self.run_simplify(b)), 2)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Widen(unittest.TestCase):
    def test_a_narrow_vbus_chain_gets_the_net_width_as_a_whole_where_it_fits(self):
        b = new_board()
        smd(b, "R3", 45, 52, [("1", 0, 0, "GND")])
        for x in (40, 44, 50):
            via(b, x, 40, "VBUS")
        free_a = track(b, 40, 40, 42, 40, "VBUS", pcbnew.F_Cu, w=0.2)           # one chain of two pieces, via to via
        free_b = track(b, 42, 40, 44, 40, "VBUS", pcbnew.F_Cu, w=0.2)
        near = track(b, 44, 40, 50, 40, "VBUS", pcbnew.F_Cu, w=0.2)
        smd(b, "R4", 47.5, 40.5, [("1", 0, 0, "GND")])                           # 0.2 mm from the chain: the full width does not fit
        sig = track(b, 40, 36, 44, 36, "SIG", pcbnew.F_Cu, w=0.15)
        plane = track(b, 40, 34, 41, 34, "+5V", pcbnew.F_Cu, w=0.25)
        done = widen.widen(b)
        self.assertEqual(done, {"VBUS": 2})
        for t, w in ((free_a, 0.65), (free_b, 0.65), (near, 0.2), (sig, 0.15), (plane, 0.25)):
            self.assertAlmostEqual(pcbnew.ToMM(t.GetWidth()), w)

    def test_a_plane_stub_widens_only_on_a_pad_of_the_power_check_path(self):
        b = new_board()
        smd(b, "U7", 40, 40, [(U7_OUT, 0, 0, "+5V")])
        smd(b, "R9", 40, 46, [("1", 0, 0, "+5V")])
        via(b, 43, 40, "+5V")
        via(b, 43, 46, "+5V")
        main = track(b, 40, 40, 43, 40, "+5V", pcbnew.F_Cu, w=0.25)
        other = track(b, 40, 46, 43, 46, "+5V", pcbnew.F_Cu, w=0.25)
        self.assertEqual(widen.widen(b), {"+5V": 1})
        self.assertAlmostEqual(pcbnew.ToMM(main.GetWidth()), 0.6)
        self.assertAlmostEqual(pcbnew.ToMM(other.GetWidth()), 0.25)

    def test_the_plane_main_pads_are_the_plane_cases_of_the_power_check(self):
        import pcb_power_check as PC

        want = {}
        for net in widen.R.PLANE_NETS:
            case = PC.CASES.get(net)
            if case:
                want[net] = {(case[0][0], case[0][1]), (case[1][0], case[1][1])}
        self.assertEqual(widen.PLANE_MAIN_PADS, want)

    def test_a_chain_that_ends_on_a_pad_narrower_than_the_width_stays(self):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "VBUS")])                              # the pad is 0.6 mm wide
        via(b, 44, 40, "VBUS")
        t = track(b, 40, 40, 44, 40, "VBUS", pcbnew.F_Cu, w=0.2)
        self.assertEqual(widen.widen(b), {})
        self.assertAlmostEqual(pcbnew.ToMM(t.GetWidth()), 0.2)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class MergeExits(unittest.TestCase):
    def run_merge(self, b):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb"), os.path.join(d, "r.json")
            pcbnew.SaveBoard(src, b)
            code = "import sys; sys.argv = ['merge_exits.py', %r, %r, %r]; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, rep, str(HAND / "merge_exits.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = pcbnew.LoadBoard(dst)
            tracks = [(round(pcbnew.ToMM(t.GetStart().x), 2), round(pcbnew.ToMM(t.GetStart().y), 2), round(pcbnew.ToMM(t.GetEnd().x), 2), round(pcbnew.ToMM(t.GetEnd().y), 2))
                      for t in out.GetTracks() if t.GetClass() == "PCB_TRACK"]
            with open(rep) as fh:
                return tracks, json.load(fh)["merged"]

    def two_exits(self, y_x):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 43, 46, [("1", 0, 0, "S")])
        track(b, 40, 40, 40, 43, "S", pcbnew.F_Cu)                       # first exit: down, then a diagonal to R2
        track(b, 40, 43, 43, 46, "S", pcbnew.F_Cu)
        via(b, 38.05, 43.0, "S")
        track(b, y_x, 40, y_x, 42, "S", pcbnew.F_Cu)                      # second exit, beside the first, to a via
        track(b, y_x, 42, y_x - 1.0, 43.0, "S", pcbnew.F_Cu)
        track(b, y_x - 1.0, 43.0, 38.05, 43.0, "S", pcbnew.F_Cu)
        return b

    def test_two_exits_side_by_side_become_a_branch_of_the_first(self):
        tracks, merged = self.run_merge(self.two_exits(40.1))
        self.assertEqual(len(merged), 1, merged)
        self.assertFalse(any(abs(t[0] - 40.1) < 0.01 or abs(t[2] - 40.1) < 0.01 for t in tracks), tracks)       # nothing runs at x = 40.1 any more
        self.assertTrue(any(abs(t[2] - 38.05) < 0.01 or abs(t[0] - 38.05) < 0.01 for t in tracks))             # the via is still reached

    def test_a_short_exit_to_a_via_that_stays_beside_the_first_becomes_a_branch(self):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 43, 46, [("1", 0, 0, "S")])
        track(b, 40, 40, 40.5, 40, "S", pcbnew.F_Cu)                      # first exit: east, then a long way on
        track(b, 40.5, 40, 43, 46, "S", pcbnew.F_Cu)
        via(b, 40.7, 40.4, "S")
        track(b, 40, 40, 40.38, 40.38, "S", pcbnew.F_Cu)                  # second exit: south-east, then east to the via; all of it within 0.45 mm of the first
        track(b, 40.38, 40.38, 40.7, 40.38, "S", pcbnew.F_Cu)
        tracks, merged = self.run_merge(b)
        self.assertEqual(len(merged), 1, merged)
        self.assertFalse(any(abs(t[0] - 40.38) < 0.01 and abs(t[1] - 40.38) < 0.01 for t in tracks), tracks)

    def test_exits_that_part_at_once_are_left_alone(self):
        tracks, merged = self.run_merge(self.two_exits(41.5))
        self.assertEqual(merged, [])


class LoopChains(unittest.TestCase):
    """The graph part of drop_loops.py needs no pcbnew: edges are (node, node, length)."""

    def test_the_longer_of_two_paths_between_two_pads_goes(self):
        edges = {"top1": ("P", "t", 1.0), "top2": ("t", "Q", 1.0), "low1": ("P", "Q", 1.5)}
        self.assertEqual(sorted(drop_loops.redundant(edges, {"P", "Q"})), ["top1", "top2"])

    def test_a_tree_and_a_stub_inside_one_pad_stay(self):
        edges = {"a": ("P", "j", 1.0), "b": ("j", "Q", 1.0), "c": ("j", "V", 1.0), "stub": ("P", "P", 0.3)}
        self.assertEqual(drop_loops.redundant(edges, {"P", "Q", "V"}), [])

    def test_a_branch_point_ends_a_chain_and_the_loop_chain_not_the_trunk_goes(self):
        edges = {"trunk": ("j", "T", 5.0), "l1": ("P", "j", 1.0), "l2": ("P", "m", 1.0), "l3": ("m", "j", 1.0)}
        self.assertEqual(sorted(drop_loops.redundant(edges, {"P", "T"})), ["l2", "l3"])

    def test_nothing_is_disconnected(self):
        edges = {"a": ("P", "Q", 1.0), "b": ("P", "Q", 1.0), "c": ("P", "Q", 2.0), "d": ("Q", "R", 1.0)}
        gone = drop_loops.redundant(edges, {"P", "Q", "R"})
        rest = {k: v for k, v in edges.items() if k not in gone}
        self.assertEqual(len(rest), 2)
        self.assertTrue(drop_loops.connected(rest, set(), "P", "R"))


class TidyPieces(unittest.TestCase):
    """The geometry of tidy.py needs no pcbnew: pieces are (net, layer, a, b, width)."""

    @staticmethod
    def nothing(net, layer, pt):
        return False

    def test_a_track_that_runs_across_a_via_ends_there(self):
        got = tidy.tidy([("S", "F.Cu", (0.0, 0.0), (3.0, 3.0), 0.2)], self.nothing, [(1.0, 1.0)])
        self.assertEqual(sorted((g[2], g[3]) for g in got), [((0.0, 0.0), (1.0, 1.0)), ((1.0, 1.0), (3.0, 3.0))])

    def test_a_track_drawn_twice_is_one_track(self):
        got = tidy.tidy([("S", "F.Cu", (0.0, 0.0), (2.0, 0.0), 0.2), ("S", "F.Cu", (2.0, 0.0), (0.0, 0.0), 0.2)], self.nothing)
        self.assertEqual(len(got), 1)
        self.assertEqual(sorted([got[0][2], got[0][3]]), [(0.0, 0.0), (2.0, 0.0)])

    def test_two_exits_that_leave_a_pad_in_one_direction_share_their_first_part(self):
        pieces = [("S", "F.Cu", (0.0, 0.0), (1.0, 0.0), 0.2), ("S", "F.Cu", (0.0, 0.0), (3.0, 0.0), 0.2), ("S", "F.Cu", (1.0, 0.0), (1.0, 1.0), 0.2)]
        got = tidy.tidy(pieces, lambda net, layer, pt: pt == (0.0, 0.0))
        self.assertEqual(sum(tidy.dist_to((0, 0), g[2], g[3]) == 0 for g in got), 1)         # one piece starts at the pad
        self.assertEqual(sum(math.hypot(g[3][0] - g[2][0], g[3][1] - g[2][1]) for g in got), 5.0 - 1.0)       # 3 + 1 of the branch, the overlap counted once

    def test_collinear_pieces_in_a_plain_node_join_but_not_at_a_pad_or_a_branch(self):
        flat = [("S", "F.Cu", (0.0, 0.0), (1.0, 0.0), 0.2), ("S", "F.Cu", (1.0, 0.0), (2.0, 0.0), 0.2)]
        self.assertEqual(len(tidy.tidy(flat, self.nothing)), 1)
        self.assertEqual(len(tidy.tidy(flat, lambda net, layer, pt: pt == (1.0, 0.0))), 2)
        self.assertEqual(len(tidy.tidy(flat + [("S", "F.Cu", (1.0, 0.0), (1.0, 1.0), 0.2)], self.nothing)), 3)
        self.assertEqual(len(tidy.tidy([flat[0], ("S", "F.Cu", (1.0, 0.0), (2.0, 0.0), 0.3)], lambda net, layer, pt: pt == (1.0, 0.0))), 2)       # a width step at a pad stays

    def test_a_piece_beside_a_parallel_piece_moves_onto_it(self):
        pieces = [("S", "F.Cu", (0.0, 0.0), (0.0, 3.0), 0.6), ("S", "F.Cu", (-1.0, 0.0), (0.06, 0.0), 0.6), ("S", "F.Cu", (0.06, 0.0), (0.06, 2.0), 0.6),
                  ("S", "F.Cu", (0.06, 2.0), (-1.0, 2.0), 0.6)]
        got = tidy.tidy(pieces, lambda net, layer, pt: pt in ((0.0, 0.0), (-1.0, 0.0), (-1.0, 2.0), (0.0, 3.0)))
        xs = {round(e[0], 3) for g in got for e in (g[2], g[3]) if g[2][0] == g[3][0]}
        self.assertEqual(xs, {0.0})                                  # no vertical piece is left at x = 0.06

    def test_a_plain_node_between_two_widths_takes_the_narrower_width_but_not_on_a_power_net(self):
        pieces = [("S", "F.Cu", (0.0, 0.0), (1.0, 1.0), 0.2), ("S", "F.Cu", (1.0, 1.0), (1.0, 2.0), 0.15)]
        self.assertEqual({g[4] for g in tidy.tidy(pieces, self.nothing)}, {0.15})
        self.assertEqual({g[4] for g in tidy.tidy(pieces, lambda net, layer, pt: pt == (1.0, 1.0))}, {0.15, 0.2})        # a neck-down at a pad stays
        power = [("VBUS", "F.Cu", (0.0, 0.0), (1.0, 1.0), 0.65), ("VBUS", "F.Cu", (1.0, 1.0), (1.0, 2.0), 0.2)]
        self.assertEqual({g[4] for g in tidy.tidy(power, self.nothing, keep={"VBUS"})}, {0.2, 0.65})

    def test_the_end_of_a_track_snaps_to_the_centre_of_its_via(self):
        got = tidy.tidy([("S", "F.Cu", (0.0, 0.0), (1.0000004, 0.0), 0.2)], self.nothing, [(1.0, 0.0)])
        self.assertIn((1.0, 0.0), (got[0][2], got[0][3]))


class PairBumps(unittest.TestCase):
    def test_bumps_add_the_planned_length_and_keep_the_ends_and_the_grid(self):
        n, h = pair_match.bump_plan(2.0)
        pts = pair_match.bump_path((0.0, 0.0), (20.0, 0.0), n, h, 1)
        self.assertEqual((pts[0], pts[-1]), ((0.0, 0.0), (20.0, 0.0)))
        self.assertAlmostEqual(kit.length(pts) - 20.0, 2.0, places=6)
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            self.assertTrue(abs(dx) < 1e-9 or abs(dy) < 1e-9 or abs(abs(dx) - abs(dy)) < 1e-9, (p, q))
        diag = pair_match.bump_path((0.0, 0.0), (14.0, 14.0), n, h, -1)               # a diagonal run works the same way
        self.assertAlmostEqual(kit.length(diag) - 14.0 * 2 ** 0.5, 2.0, places=6)

    def test_collinear_vertices_are_dropped(self):
        self.assertEqual(pair_match.drop_collinear([(0, 0), (1, 0), (2, 0), (2, 1)]), [(0, 0), (2, 0), (2, 1)])
        self.assertEqual(pair_match.drop_collinear([(0, 0), (0, 0), (2, 0), (2, 0)]), [(0, 0), (2, 0)])               # and no zero-length piece (a dangling track)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PairMatch(unittest.TestCase):
    def run_match(self, b):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb"), os.path.join(d, "r.json")
            pcbnew.SaveBoard(src, b)
            code = "import sys; sys.argv = ['pair_match.py', %r, %r, %r]; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, rep, str(HAND / "pair_match.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(rep) as fh:
                return json.load(fh)

    def pair(self, dn_len):
        b = new_board()
        track(b, 35, 40, 65, 40, "/USB_DP", pcbnew.F_Cu, w=0.15)
        track(b, 35, 40.35, 35 + dn_len, 40.35, "/USB_DN", pcbnew.F_Cu, w=0.15)
        return b

    def test_the_shorter_leg_gets_bumps_away_from_the_other_leg(self):
        res = self.run_match(self.pair(27.5))                               # skew 2.5 mm
        self.assertIn("bumps", res["done"])
        self.assertLessEqual(abs(res["after"]["/USB_DP"] - res["after"]["/USB_DN"]), 0.2)

    def test_a_pair_within_the_limit_is_left_alone(self):
        res = self.run_match(self.pair(29.7))
        self.assertIsNone(res["done"])
        self.assertEqual(res["before"], res["after"])


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class DropLoops(unittest.TestCase):
    def test_two_paths_between_two_pads_leave_one(self):
        b = new_board()
        smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
        smd(b, "R2", 44, 40, [("1", 0, 0, "S")])
        track(b, 40, 40, 40, 41, "S", pcbnew.F_Cu)                       # the lower path, with a corner
        track(b, 40, 41, 44, 41, "S", pcbnew.F_Cu)
        track(b, 44, 41, 44, 40, "S", pcbnew.F_Cu)
        track(b, 40, 40, 40, 38, "S", pcbnew.F_Cu)                       # the upper path, longer
        track(b, 40, 38, 44, 38, "S", pcbnew.F_Cu)
        track(b, 44, 38, 44, 40, "S", pcbnew.F_Cu)
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = os.path.join(d, "in.kicad_pcb"), os.path.join(d, "out.kicad_pcb"), os.path.join(d, "r.json")
            pcbnew.SaveBoard(src, b)
            code = "import sys; sys.argv = ['drop_loops.py', %r, %r, %r]; import runpy; runpy.run_path(%r, run_name='__main__')" % (src, dst, rep, str(HAND / "drop_loops.py"))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = pcbnew.LoadBoard(dst)
            ys = sorted({round(pcbnew.ToMM(t.GetStart().y), 1) for t in out.GetTracks() if t.GetClass() == "PCB_TRACK"})
            with open(rep) as fh:
                self.assertEqual(len(json.load(fh)["removed"]), 3)
        self.assertNotIn(38.0, ys)
        self.assertIn(41.0, ys)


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
        smd(b, "TP11", 42, 40, [("1", 0, 0, "B")])
        smd(b, "R22", 50, 50, [("1", 0, 0, "C")])
        hand_place.apply(b, {"U16": (45.0, 42.0, 90.0), "R22": (51.0, 52.0, 0.0)})
        u16 = b.FindFootprintByReference("U16")
        self.assertAlmostEqual(pcbnew.ToMM(u16.GetPosition().x), 45.0, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(u16.GetPosition().y), 42.0, places=3)
        self.assertAlmostEqual(u16.GetOrientationDegrees(), 90.0, places=3)
        tp = b.FindFootprintByReference("TP11")                # follows R22 (FOLLOW): moved by the same shift (+1, +2)
        self.assertAlmostEqual(pcbnew.ToMM(tp.GetPosition().x), 43.0, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(tp.GetPosition().y), 42.0, places=3)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class RouteOrder(unittest.TestCase):
    def test_the_strap_net_goes_before_longer_nets_and_the_rest_stays_longest_first(self):
        others = {"LONG": [(0, 0), (30, 0)], "MID": [(0, 0), (10, 0)], "Net-(U9-GPIO2_(strap))": [(0, 0), (3.8, 0)], "SHORT": [(0, 0), (1, 0)]}
        self.assertEqual(route_all.net_order(others), ["Net-(U9-GPIO2_(strap))", "LONG", "MID", "SHORT"])

    def test_the_polygon_of_a_round_test_pad_contains_the_whole_disc(self):
        c, r = (10.0, 20.0), 0.75
        poly = route_all.round_pad_poly(c, r)
        for k in range(360):                                    # every point of the circle lies inside the polygon (or on its side)
            a = math.radians(k)
            q = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            self.assertLessEqual(kit.seg_poly(q, q, poly), 1e-9, "point at %d degrees is outside" % k)
        self.assertLess(max(math.hypot(x - c[0], y - c[1]) for x, y in poly), r * 1.1)   # and it stays close to the circle

    def test_a_test_point_far_from_every_pad_of_its_net_scores_worse_than_a_near_one(self):
        pads = [(10.0, 10.0), (20.0, 10.0)]
        self.assertEqual(route_all.tp_far_penalty((12.0, 10.0), pads), 0.0)
        self.assertEqual(route_all.tp_far_penalty((17.2, 10.0), pads), 0.0)           # near the second pad
        self.assertGreater(route_all.tp_far_penalty((15.0, 14.0), pads), 0.0)
        self.assertEqual(route_all.tp_far_penalty((15.0, 14.0), []), 0.0)             # a net without a pad is not judged

    def test_the_strap_net_is_a_net_of_the_board_design(self):
        self.assertEqual(route_all.EARLY_NETS, ("Net-(U9-GPIO2_(strap))",))

    def test_a_test_point_stub_is_refused_where_it_would_meet_a_track_end_under_90_degrees(self):
        class R:                                              # the part of the router that acute_join reads
            class model:
                tracks = [("N", "B.Cu", (10.0, 11.0), (10.0, 10.0), 0.15)]   # a track that ends at the anchor (10, 10), coming from the south
        anchor = (10.0, 10.0)
        diag = [(10.9, 10.9), anchor]                         # stub arriving from the south-east: 45 degrees to the track
        right = [(11.0, 10.0), anchor]                        # stub arriving from the east: 90 degrees, allowed
        opposite = [(10.0, 9.0), anchor]                      # stub arriving from the north: 180 degrees
        self.assertTrue(route_all.Router.acute_join(R, "N", diag))
        self.assertFalse(route_all.Router.acute_join(R, "N", right))
        self.assertFalse(route_all.Router.acute_join(R, "N", opposite))
        self.assertFalse(route_all.Router.acute_join(R, "OTHER", diag))     # another net: no join

    def test_hw018_five_vias_at_the_switch_output_pad(self):
        """HW-018 (3): the router adds vias to the output pad of U7 until the wanted number (five on the board, plan 34) is there; each new via hangs off the first one and keeps away from the ones that exist."""
        self.assertIn(("U7", U7_OUT, "+5V", 5), route_all.MULTI_VIA)
        calls = []

        class R:
            class model:
                vias = [("+5V", (10.5, 10.0), 0.6, 0.2), ("+5V", (30.0, 30.0), 0.6, 0.2), ("GND", (10.0, 10.8), 0.6, 0.2)]

                @staticmethod
                def pad(ref, num):
                    return ("+5V", (10.0, 10.0), [])

            def fanout(self, net, ref, num, layer="F.Cu", center=None, apart=()):
                calls.append((list(apart), center))
                return (9.0, 10.0)
        n = route_all.Router.more_vias(R(), "+5V", "U7", U7_OUT, 2)
        self.assertEqual(n, 2)                                 # the far via and the GND via do not count
        self.assertEqual(calls, [([(10.5, 10.0)], (10.5, 10.0))])      # from the first via, keeping away from it
        calls.clear()
        self.assertEqual(route_all.Router.more_vias(R(), "+5V", "U7", U7_OUT, 1), 1)     # one is there already: nothing is added
        self.assertEqual(calls, [])

        class Stuck(R):
            def fanout(self, *a, **k):
                return False
        self.assertEqual(route_all.Router.more_vias(Stuck(), "+5V", "U7", U7_OUT, 3), 1)  # no room: the count is reported, not faked


if __name__ == "__main__":
    unittest.main()
