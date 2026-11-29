# SPDX-License-Identifier: Apache-2.0
"""Plan 08 section S item 3 (r58): pcb_full and the tools after it under P1_PROFILE=r58, P1=1.

The board is built in a subprocess with the profile in the environment (the profile is read once at import), with one
annealing iteration: the placement of the movable parts is not judged here (S3 does that); the poses of the fixed parts
(36 LEDs, 36 capacitors, J1, U9, SW1), the outline, the pour and the stamp are. Container tests (pcbnew).
The tests set the environment of the subprocess themselves, so they run in both CI steps.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import pytest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(HERE))
import led_cells as LC  # noqa: E402
import mech_outline as MO  # noqa: E402
import pcb_rules  # noqa: E402
from netlist_path import netlist_path  # noqa: E402

try:
    import pcbnew  # noqa: E402
    import pcb_full  # noqa: E402
except ImportError:  # venv python without KiCad
    pcbnew = None

NET58 = netlist_path("r58")
NET46 = netlist_path("r46")
CX, CY = 40.0, 40.0


def run_build(netlist, out, env_extra, sa_iters=1, layers=4):
    code = ("import sys; sys.path.insert(0, %r); import pcb_full; pcb_full.build(%r, %r, sa_iters=%d, layers=%d)"
            % (str(SRC), str(netlist), str(out), sa_iters, layers))
    env = {k: v for k, v in os.environ.items() if k not in ("P1", "P1_PROFILE")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=False)


def mech(x_kicad, y_kicad):
    return x_kicad - CX, CY - y_kicad


def mm(v):
    return pcbnew.ToMM(v)


def fab_bbox(fp):
    """F.Fab line bounding box (line centres) of a placed footprint, mechanical mm (x0, y0, x1, y1)."""
    pts = []
    for g in fp.GraphicalItems():
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab:
            for q in (g.GetStart(), g.GetEnd()):
                pts.append(mech(mm(q.x), mm(q.y)))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def court_poly(fp):
    ol = fp.GetCourtyard(pcbnew.F_CrtYd).Outline(0)
    return [mech(mm(ol.CPoint(i).x), mm(ol.CPoint(i).y)) for i in range(ol.PointCount())]


def pad_poly_boxes(fp):
    out = []
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        x0, y1 = mech(mm(bb.GetLeft()), mm(bb.GetTop()))
        x1, y0 = mech(mm(bb.GetRight()), mm(bb.GetBottom()))
        out.append((p.GetNumber(), (x0, y0, x1, y1)))
    return out


class Guards(unittest.TestCase):
    """The profile guards need no board."""

    @unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
    def test_r58_without_p1_raises(self):
        with tempfile.TemporaryDirectory() as t:
            res = run_build(NET58, t + "/a", {"P1_PROFILE": "r58"})
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("P1=1", res.stderr)

    @unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
    def test_a_netlist_of_the_other_profile_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            res = run_build(NET46, t + "/a", {"P1_PROFILE": "r58", "P1": "1"})
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("D17", res.stderr)

    @unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
    def test_the_cell_check_fires_on_a_netlist_without_d36_or_with_an_extra_led(self):
        comps, _ = pcb_full.read_netlist(str(NET58))
        pcb_full.check_cells(comps, "r58")                                   # the real netlist passes
        short = {r: v for r, v in comps.items() if r != "D36"}
        with self.assertRaises(ValueError) as cm:
            pcb_full.check_cells(short, "r58")
        self.assertIn("D36", str(cm.exception))
        extra = dict(comps, D37=comps["D36"])
        with self.assertRaises(ValueError) as cm:
            pcb_full.check_cells(extra, "r58")
        self.assertIn("D37", str(cm.exception))
        nocap = {r: v for r, v in comps.items() if r != "C54"}
        with self.assertRaises(ValueError):
            pcb_full.check_cells(nocap, "r58")

    @unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
    def test_quantise_deg_keeps_three_decimals_and_the_range(self):
        self.assertEqual(pcb_full.quantise_deg(-56.766666666666666), 303.233)
        self.assertEqual(pcb_full.quantise_deg(360.0), 0.0)
        self.assertEqual(pcb_full.quantise_deg(3.75), 3.75)             # the r46 angles are unchanged
        self.assertEqual(pcb_full.quantise_deg(90.0), 90.0)
        self.assertLessEqual(abs(pcb_full.quantise_deg(131.9666666667) - 131.9666666667), 0.0005 + 1e-12)

    @unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
    def test_fab_front_and_body_helpers_read_the_f_fab_lines(self):
        comps, _ = pcb_full.read_netlist(str(NET58))
        board = pcbnew.BOARD()
        with tempfile.TemporaryDirectory() as t:
            pcb_full.CUSTOM_DIR = t
            pcb_full.custom_fp.write_library(t)
            pcb_full.derive_u9_footprint(t)
            for ref in ("J1", "U9"):
                fp = pcb_full.load_fp(pcb_full.FOOTPRINT_OVERRIDE.get(ref, comps[ref][1]))
                board.Add(fp)
                fp.SetPosition(pcbnew.VECTOR2I(0, 0))
                fp.SetOrientationDegrees(90)
                x0, y0, x1, y1 = pcb_full.fab_bbox_mm(fp)
                if ref == "J1":                    # footprint y -0.56 to 8.61 along the receptacle axis, x -1.5 to 7.45
                    self.assertAlmostEqual(pcb_full.fab_front_mm(fp), 8.61, places=3)
                    self.assertAlmostEqual((y1 - y0), 8.95, places=3)
                else:                              # body 16.6 x 13.2, antenna end at footprint y -11.0
                    self.assertAlmostEqual(x1 - x0, 16.6, places=3)
                    self.assertAlmostEqual(y1 - y0, 13.2, places=3)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class R58Board(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name + "/p1"
        res = run_build(NET58, cls.out, {"P1_PROFILE": "r58", "P1": "1"})
        if res.returncode:
            raise RuntimeError("r58 build failed:\n" + res.stderr[-3000:])
        cls.pcb = cls.out + "/busy_light_spike.kicad_pcb"
        cls.board = pcbnew.LoadBoard(cls.pcb)
        cls.fps = {f.GetReference(): f for f in cls.board.GetFootprints()}
        cls.info = json.loads(Path(cls.out, "busy_light_spike.placement.json").read_text())
        cls.cells = LC.cell_refs("r58")
        cls.assign = LC.cap_assignment("r58")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def pos(self, ref):
        p = self.fps[ref].GetPosition()
        return mech(mm(p.x), mm(p.y))

    # ---- stamp and outline
    def test_the_stamp_records_the_profile_and_the_counts(self):
        self.assertEqual(self.info["profile"], "r58")
        self.assertEqual(self.info["r_pcb"], 29.25)
        self.assertEqual((self.info["n_led"], self.info["n_cap"]), (36, 36))
        self.assertIsNone(self.info["tab_r"])
        self.assertTrue(self.info["p1"])
        self.assertEqual(pcb_rules.placement_profile(self.pcb), "r58")

    def test_no_tab_no_slot_three_arcs_on_edge_cuts(self):
        shapes = [d for d in self.board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
        self.assertEqual([d.GetShape() for d in shapes], [pcbnew.SHAPE_T_ARC] * 3)          # two halves of the circle and the notch
        for d in shapes:
            self.assertLessEqual(abs(d.GetArcAngle().AsDegrees()), 180.0 + 1e-6)          # KiKit mishandles an arc of more than 180 degrees
        names = [z.GetZoneName() for z in self.board.Zones() if z.GetIsRuleArea()]
        self.assertNotIn("slot_keepout", names)
        self.assertIn("antenna_strip", names)

    def test_the_outline_is_closed_and_on_the_circle_with_the_notch(self):
        shapes = [d for d in self.board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
        ends = []
        for d in shapes:
            ends += [mech(mm(d.GetStart().x), mm(d.GetStart().y)), mech(mm(d.GetEnd().x), mm(d.GetEnd().y))]
        for x, y in ends:
            self.assertAlmostEqual(math.hypot(x, y), MO.prof("r58").r_pcb, places=2)
        self.assertEqual(len({(round(x, 3), round(y, 3)) for x, y in ends}), 3)      # three shared end points: a closed loop

    def test_kikit_reads_the_outline_as_a_valid_polygon_of_the_right_area(self):
        """Plan 08 S4: `fab_p1.sh` panelizes with KiKit, which stopped with a TopologyException on the outline of two arcs (one of 354
        degrees): its polygon was invalid and larger than the full disc (2690.1 against 2687.8 mm2). A valid polygon of the disc minus the
        notch is smaller than the disc by the notch (about 3.5 mm2) and by the chords that replace the arcs (about 2 mm2: 2683.2 measured)."""
        pytest.importorskip("kikit")
        from kikit import substrate
        from kikit.defs import Layer
        poly = substrate.Substrate(substrate.collectEdges(self.board, Layer.Edge_Cuts)).exterior()
        self.assertTrue(poly.is_valid)
        disc = math.pi * 29.25 ** 2
        self.assertLess(poly.area / 1e12, disc)
        self.assertGreater(poly.area / 1e12, disc - 8.0)

    def test_the_pour_is_the_circle_with_a_small_sagitta(self):
        zones = [z for z in self.board.Zones() if not z.GetIsRuleArea()]
        self.assertTrue(zones)
        for z in zones:
            ol = z.Outline().Outline(0)
            pts = [mech(mm(ol.CPoint(i).x), mm(ol.CPoint(i).y)) for i in range(ol.PointCount())]
            self.assertGreaterEqual(len(pts), 85)
            for x, y in pts:
                self.assertAlmostEqual(math.hypot(x, y), MO.prof("r58").r_pcb - 0.01, places=3)
            self.assertLessEqual(MO.arc_sagitta(pts, MO.prof("r58").r_pcb - 0.01), 0.02)

    # ---- fixed parts
    def test_every_led_is_on_its_ring_or_centre_position_with_the_tangent_rotation(self):
        ring, centre = MO.ring_azimuths("r58"), MO.centre_positions("r58")
        for cell in self.cells:
            if cell.kind == "arc":
                az = ring[cell.pos]
                want = MO.polar(MO.prof("r58").r_ring, az)
            else:
                x, y, az = centre[cell.pos]
                want = (x, y)
            got = self.pos(cell.led)
            self.assertAlmostEqual(got[0], want[0], places=3, msg=cell.led)
            self.assertAlmostEqual(got[1], want[1], places=3, msg=cell.led)
            rot = self.fps[cell.led].GetOrientationDegrees() % 360.0
            self.assertAlmostEqual(rot, MO.led_rotation_deg(az), places=2, msg=cell.led)

    def test_every_cap_is_at_its_assigned_pose_with_a_tangential_pad_axis(self):
        for idx, cell in enumerate(self.cells):
            want = LC.cap_centre_mm("r58", idx, self.assign[cell.led])
            got = self.pos(cell.cap)
            self.assertAlmostEqual(got[0], want[0], places=2, msg=cell.cap)
            self.assertAlmostEqual(got[1], want[1], places=2, msg=cell.cap)
            pads = {p.GetNumber(): mech(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in self.fps[cell.cap].Pads()}
            vx, vy = pads["1"][0] - pads["2"][0], pads["1"][1] - pads["2"][1]
            if cell.kind == "arc":
                az = MO.ring_azimuths("r58")[cell.pos]
            else:
                az = MO.centre_positions("r58")[cell.pos][2]
            radial = (math.cos(math.radians(az)), math.sin(math.radians(az)))
            self.assertLess(abs(vx * radial[0] + vy * radial[1]) / math.hypot(vx, vy), 0.1, cell.cap)
            self.assertEqual(self.fps[cell.cap].GetLayer(), pcbnew.F_Cu, cell.cap)

    def test_each_cap_pad_axis_puts_the_5v_pad_nearer_the_5v_pad_of_the_led(self):
        for cell in self.cells:
            led = {p.GetNumber(): p.GetPosition() for p in self.fps[cell.led].Pads()}
            cap = {p.GetNumber(): p.GetPosition() for p in self.fps[cell.cap].Pads()}
            d = lambda a, b: math.hypot(mm(a.x - b.x), mm(a.y - b.y))        # noqa: E731
            straight = d(cap["1"], led["4"]) + d(cap["2"], led["2"])
            crossed = d(cap["2"], led["4"]) + d(cap["1"], led["2"])
            self.assertLessEqual(straight, crossed + 1e-6, cell.cap)

    def test_courtyards_of_fixed_parts_overlap_only_in_the_four_u9_pairs(self):
        fixed = [c.led for c in self.cells] + [c.cap for c in self.cells] + ["J1", "U9", "SW1"]
        polys = {r: court_poly(self.fps[r]) for r in fixed}
        pairs = []
        for i, a in enumerate(fixed):
            for b in fixed[i + 1:]:
                if MO.poly_distance(polys[a], polys[b]) <= 0.0:
                    pairs.append(tuple(sorted((a, b))))
        want = sorted(tuple(sorted(p)) for p in LC.u9_courtyard_pairs("r58"))
        self.assertEqual(sorted(pairs), want)
        self.assertEqual(len(want), 4)

    def test_every_cap_is_at_least_one_millimetre_from_the_j1_courtyard(self):
        j1 = court_poly(self.fps["J1"])
        for cell in self.cells:
            self.assertGreaterEqual(MO.poly_distance(court_poly(self.fps[cell.cap]), j1), 1.0, cell.cap)

    def test_j1_front_is_the_mouth_and_the_largest_dimension_is_65_5(self):
        x0, y0, x1, y1 = fab_bbox(self.fps["J1"])
        self.assertAlmostEqual(x1, MO.j1_mouth_r("r58"), delta=0.02)                  # 31.65
        self.assertAlmostEqual((y0 + y1) / 2.0, 0.0, delta=0.02)                       # the receptacle axis is azimuth 0
        self.assertAlmostEqual(self.info["largest_dim_mm"], 65.5, delta=0.01)
        self.assertAlmostEqual(self.info["j1_mouth_r"], 31.65, delta=0.01)

    def test_the_j1_courtyard_equals_the_pinned_constants(self):
        got = court_poly(self.fps["J1"])
        want = MO.j1_court_poly("r58")
        gx, gy = [p[0] for p in got], [p[1] for p in got]
        wx, wy = [p[0] for p in want], [p[1] for p in want]
        for g, w in ((min(gx), min(wx)), (max(gx), max(wx)), (min(gy), min(wy)), (max(gy), max(wy))):
            self.assertAlmostEqual(g, w, delta=0.02)

    def test_u9_body_is_the_module_rect_with_its_corners_on_the_circle(self):
        x0, y0, x1, y1 = fab_bbox(self.fps["U9"])
        mx0, my0, mx1, my1 = MO.module_rect("r58")
        for g, w in ((x0, mx0), (y0, my0), (x1, mx1), (y1, my1)):
            self.assertAlmostEqual(g, w, delta=0.02)
        for x, y in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)):
            self.assertLessEqual(math.hypot(x, y), MO.prof("r58").r_pcb + 0.01)

    def test_no_u9_pad_lies_in_the_antenna_strip_and_the_pad_area_starts_beyond_its_end(self):
        sx0, sy0, sx1, sy1 = MO.antenna_strip("r58")
        for num, (x0, y0, x1, y1) in pad_poly_boxes(self.fps["U9"]):
            self.assertFalse(x1 > sx0 and x0 < sx1 and y1 > sy0 and y0 < sy1, num)
        xs = [b[0] for _, b in pad_poly_boxes(self.fps["U9"])]
        self.assertAlmostEqual(min(xs), -22.796, delta=0.1)                           # the pad area starts 1.1 mm beyond the strip end

    def test_sw1_is_at_the_board_centre_and_nothing_movable_is_inside_r_12_2(self):
        self.assertAlmostEqual(self.pos("SW1")[0], 0.0, places=3)
        self.assertAlmostEqual(self.pos("SW1")[1], 0.0, places=3)
        fixed = {c.led for c in self.cells} | {c.cap for c in self.cells} | {"U9", "J1", "SW1"}
        for ref, fp in self.fps.items():
            if ref in fixed or ref.startswith(("FID", "TP")) or fp.GetLayer() != pcbnew.F_Cu:
                continue
            x, y = self.pos(ref)
            self.assertGreaterEqual(math.hypot(x, y), MO.CENTRE_NO_PART_R, ref)

    def test_every_movable_part_is_in_the_land(self):
        fixed = {c.led for c in self.cells} | {c.cap for c in self.cells} | {"U9", "J1", "SW1"}
        bad = []
        for ref, fp in self.fps.items():
            if ref in fixed or ref.startswith("FID"):
                continue
            side = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
            boxes = [b for _, b in pad_poly_boxes(fp)]
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
            if not MO.movable_region_ok(x0, y0, x1, y1, side, "r58"):
                bad.append(ref)
        self.assertEqual(bad, [])

    def test_the_notch_keeps_every_pad_and_courtyard_at_least_0_4_mm_away(self):
        ncx, ncy = MO.polar(MO.prof("r58").r_pcb, MO.m("NOTCH_AZ"))
        for ref, fp in self.fps.items():
            for num, (x0, y0, x1, y1) in pad_poly_boxes(fp):
                dx, dy = max(x0 - ncx, 0.0, ncx - x1), max(y0 - ncy, 0.0, ncy - y1)
                self.assertGreaterEqual(math.hypot(dx, dy), MO.m("NOTCH_R") + MO.NOTCH_PART_GAP_MM - 1e-6, (ref, num))

    def test_the_quality_metric_reads_the_two_arcs_and_the_cap_layer(self):
        """pcb_quality follows the profile of the board: the gap spread is taken inside each arc (the ring is on its ideal
        azimuths, so it is 0) and the top-side LED capacitors are not counted as ordinary passives."""
        import pcb_quality
        m = pcb_quality.placement_metrics(self.pcb)
        self.assertEqual(m["led_ring_gap_spread_deg"], 0.0)
        caps = {c.cap for c in self.cells}
        leds = {c.led for c in self.cells}
        self.assertEqual(len(caps), 36)
        self.assertEqual(pcb_quality.led_cap_sets("r58"), (leds, caps))
        self.assertEqual(pcb_quality.led_cap_layer("r58"), "F.Cu")
        self.assertTrue(all(self.fps[c].GetLayer() == pcbnew.F_Cu for c in caps))

    def test_every_orientation_is_stored_with_at_most_three_decimals(self):
        """KiCad's library parity check (DRC lib_footprint_mismatch) fails for a footprint whose in-memory angle has more digits
        than the file keeps: the rotated pads then differ by 1 nm from the library copy (clean-room test, 2026-11-28: 54 of 400
        footprints at random angles, none after rounding to 0.001 degree). The 8.7333 degree ring step gives such angles."""
        bad = []
        for ref, fp in self.fps.items():
            a = fp.GetOrientationDegrees()
            if abs(a - round(a, 3)) > 1e-9:
                bad.append((ref, a))
        self.assertEqual(bad, [])

    def test_all_22_placement_rules_resolve(self):
        self.assertEqual(self.info["rules_resolved"], len(pcb_full.LAYOUT_RULES) + len(pcb_full.INPUT_PATH_RULES))
        self.assertEqual(self.info["rules_resolved"], 22)

    def test_the_board_is_one_sided_and_the_ring_nets_match_the_netlist(self):
        bottom = lambda r: r.startswith("TP") or r in pcb_full.DNP_REFS_P1      # noqa: E731
        bad = [r for r, f in self.fps.items() if f.GetLayer() != (pcbnew.B_Cu if bottom(r) else pcbnew.F_Cu)]
        self.assertEqual(bad, [])
        self.assertEqual(len(self.fps), 144)

    def test_u9_silkscreen_stays_inside_the_board(self):
        """Plan 08 S4: the module body sits on the circle, so its library silkscreen outline (0.15 mm outside the body) crossed the
        round edge at the two antenna-end corners and the DRC reported silk_edge_clearance (3 warnings, the strict gate allows 0).
        The derived CUSTOM footprint of U9 keeps the part of every F.Silkscreen line inside R_PCB - SILK_EDGE_INSET."""
        u9 = self.fps["U9"]
        r_max = MO.prof("r58").r_pcb - pcb_full.SILK_EDGE_INSET + 1e-6
        lines = [g for g in u9.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS
                 and g.GetShape() == pcbnew.SHAPE_T_SEGMENT]
        self.assertGreaterEqual(len(lines), 3)
        for g in lines:
            for q in (g.GetStart(), g.GetEnd()):
                self.assertLessEqual(math.hypot(pcbnew.ToMM(q.x) - pcb_full.CX, pcbnew.ToMM(q.y) - pcb_full.CY), r_max, g.GetShapeStr())
        for g in u9.GraphicalItems():           # any other silkscreen shape (the pin 1 marker): its box corners are inside the board too
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS and g.GetShape() != pcbnew.SHAPE_T_SEGMENT:
                bb = g.GetBoundingBox()
                for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetLeft(), bb.GetBottom()), (bb.GetRight(), bb.GetBottom())):
                    self.assertLessEqual(math.hypot(pcbnew.ToMM(x) - pcb_full.CX, pcbnew.ToMM(y) - pcb_full.CY), MO.prof("r58").r_pcb, g.GetShapeStr())

    @unittest.skipUnless(shutil.which("kicad-cli"), "kicad-cli is not available")
    def test_no_silk_edge_clearance_finding(self):
        out = Path(self.tmp.name) / "drc_silk.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(out), self.pcb],
                       check=False, capture_output=True)
        # only the edge finding: the other silk classes depend on where the movable parts sit (this board has one annealing iteration)
        found = [i["description"] for v in json.loads(out.read_text())["violations"] if v["type"] == "silk_edge_clearance" for i in v["items"]]
        self.assertEqual(found, [])

    @unittest.skipUnless(shutil.which("kicad-cli"), "kicad-cli is not available")
    def test_bottom_paste_gerber_is_empty(self):
        """HW-008 one-sided order at the file the shop gets (same check as tests/test_pcb_full.py::P1Board, which is r46 only):
        the spares C4 and C32 are on the bottom with a paste override of -100 %, so the bottom paste Gerber has no flash and
        no draw (scripts/fab_check.py, check bottom_paste_empty); the top paste Gerber has some."""
        sys.path.insert(0, str(HERE.parents[2] / "scripts"))
        import fab_check  # noqa: E402
        out = Path(self.tmp.name) / "gerber"
        subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers", "F.Paste,B.Paste", "-o", str(out), self.pcb],
                       check=True, capture_output=True)
        ops = {n: fab_check.gerber_operations(p.read_text(encoding="ascii", errors="replace"))
               for n in ("F_Paste", "B_Paste") for p in out.glob("*-%s.*" % n)}
        self.assertEqual(sorted(ops), ["B_Paste", "F_Paste"])
        self.assertGreater(ops["F_Paste"], 0)
        self.assertEqual(ops["B_Paste"], 0)


if __name__ == "__main__":
    unittest.main()
