# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 5: the USB pair router on a synthetic board (J1 pad rows of the GCT USB4085, two pads of the ESD part, two pads of
the module). RQ-06 of scripts/hwq passes on the output."""
import io
import json
import math
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))

try:
    import pcbnew
    import pcb_full
    import pcb_rules as R
    import pcb_usb_pair as U
except ImportError:
    pcbnew = None

POLICY = HERE.parents[2] / "scripts" / "hwq" / "policy" / "busy-light.json"


def mm(v):
    return pcbnew.FromMM(v)


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def add_pad(fp, num, x, y, net, tht, size):
    p = pcbnew.PAD(fp)
    p.SetUuid(pcb_full.det_uuid("pad:%s:%s" % (fp.GetReference(), num)))
    p.SetNumber(num)
    p.SetPosition(vec(x, y))
    p.SetNet(net)
    if tht:
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.LSET.AllCuMask())
        p.SetSize(pcbnew.VECTOR2I(mm(0.7), mm(0.7)))
        p.SetDrillSize(pcbnew.VECTOR2I(mm(0.4), mm(0.4)))
    else:
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(mm(size[0]), mm(size[1])))
    fp.Add(p)


def usb_board(layers=2, esd_dn_dx=0.0, esd_dn_dy=0.0, wall=False):
    """J1 at the bottom (exit row A towards the board centre), the ESD part above it, the module above that."""
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(layers)
    nets = {}
    for n in ("/USB_DP", "/USB_DN", "GND"):
        nets[n] = pcbnew.NETINFO_ITEM(b, n)
        b.Add(nets[n])
    cx, cy = pcb_full.CX, pcb_full.CY
    j1 = pcbnew.FOOTPRINT(b)
    j1.SetReference("J1")
    j1.SetUuid(pcb_full.det_uuid("fp:J1"))
    ox, oy = cx - 1.5, cy + 22.0                       # local pad rows: A at y 0, B at y 1.35
    for num, dx, dy, net in (("A6", 2.55, 0.0, "/USB_DP"), ("A7", 3.4, 0.0, "/USB_DN"),
                             ("B7", 2.55, 1.35, "/USB_DN"), ("B6", 3.4, 1.35, "/USB_DP"),
                             ("A4", 0.85, 0.0, "GND"), ("A9", 5.1, 0.0, "GND")):
        add_pad(j1, num, ox + dx, oy + dy, nets[net], True, None)
    b.Add(j1)
    esd = pcbnew.FOOTPRINT(b)
    esd.SetReference("U16")
    esd.SetUuid(pcb_full.det_uuid("fp:U16"))
    ex, ey = cx - 1.0, cy + 14.0
    add_pad(esd, "1", ex, ey, nets["/USB_DP"], False, (0.3, 0.6))
    add_pad(esd, "2", ex + 0.5 + esd_dn_dx, ey + esd_dn_dy, nets["/USB_DN"], False, (0.3, 0.6))
    b.Add(esd)
    mod = pcbnew.FOOTPRINT(b)
    mod.SetReference("U9")
    mod.SetUuid(pcb_full.det_uuid("fp:U9"))
    mx, my = cx - 1.0, cy + 4.0
    add_pad(mod, "26", mx, my, nets["/USB_DN"], False, (0.8, 0.4))
    add_pad(mod, "27", mx + 1.2, my, nets["/USB_DP"], False, (0.8, 0.4))
    b.Add(mod)
    edge = pcbnew.PCB_SHAPE(b)
    edge.SetShape(pcbnew.SHAPE_T_CIRCLE)
    edge.SetStart(vec(cx, cy))
    edge.SetEnd(vec(cx + 29.25, cy))
    edge.SetLayer(pcbnew.Edge_Cuts)
    b.Add(edge)
    if wall:                                           # a keep-out across the whole way on both layers
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        z.Outline().NewOutline()
        for x, y in ((cx - 28, cy + 18), (cx + 28, cy + 18), (cx + 28, cy + 19), (cx - 28, cy + 19)):
            z.Outline().Append(mm(x), mm(y))
        b.Add(z)
    return b


def saved(board, t):
    f = Path(t) / "in.kicad_pcb"
    pcbnew.SaveBoard(str(f), board)
    return f


def tracks(board):
    tr = board.Tracks()
    return [tr[i] for i in range(tr.size())]


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PairRouter(unittest.TestCase):
    def run_build(self, **kw):
        with tempfile.TemporaryDirectory() as t:
            src, dst = saved(usb_board(**kw), t), Path(t) / "out.kicad_pcb"
            rep = U.build(str(src), str(dst))
            return rep, pcbnew.LoadBoard(str(dst)), dst.read_bytes()

    def test_the_pair_meets_the_three_limits_with_equal_shape(self):
        rep, board, _ = self.run_build()
        self.assertEqual(U.check(board), [])
        self.assertEqual(rep["vias"], {"/USB_DP": 1, "/USB_DN": 1})
        self.assertEqual(rep["layers"]["/USB_DP"], ["B.Cu", "F.Cu"])
        self.assertEqual(rep["layers"]["/USB_DN"], ["B.Cu", "F.Cu"])
        self.assertLessEqual(rep["skew_mm"], U.SKEW_LIMIT)

    def test_the_j1_ties_are_on_opposite_layers_and_join_the_pads_of_the_line(self):
        _, board, _ = self.run_build()
        by = {}
        for t in tracks(board):
            if t.GetClass() == "PCB_TRACK":
                by.setdefault((t.GetNetname(), board.GetLayerName(t.GetLayer())), []).append(t)
        j1 = board.FindFootprintByReference("J1")
        pads = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in j1.Pads()}
        for net, (a, b) in R.USB_J1_PADS.items():
            layer = R.USB_TIE_LAYER[net]
            ends = {(round(pcbnew.ToMM(t.GetStart().x), 3), round(pcbnew.ToMM(t.GetStart().y), 3)) for t in by[(net, layer)]} | \
                {(round(pcbnew.ToMM(t.GetEnd().x), 3), round(pcbnew.ToMM(t.GetEnd().y), 3)) for t in by[(net, layer)]}
            for pad in (a, b):
                self.assertIn((round(pads[pad][0], 3), round(pads[pad][1], 3)), ends, (net, pad))
        self.assertNotEqual(R.USB_TIE_LAYER["/USB_DP"], R.USB_TIE_LAYER["/USB_DN"])

    def test_every_segment_is_on_the_45_degree_grid(self):
        _, board, _ = self.run_build()
        for t in tracks(board):
            if t.GetClass() != "PCB_TRACK":
                continue
            dx, dy = abs(pcbnew.ToMM(t.GetEnd().x - t.GetStart().x)), abs(pcbnew.ToMM(t.GetEnd().y - t.GetStart().y))
            if math.hypot(dx, dy) > 0.3:
                self.assertTrue(dx < 2e-3 or dy < 2e-3 or abs(dx - dy) < 2e-3, (t.GetNetname(), dx, dy))

    def test_rq06_of_the_gate_passes_on_the_output_and_fails_when_a_via_is_taken_away(self):
        from hwq import pcb as hwpcb, policy as hwpolicy, rules_pcb, thresholds  # noqa: PLC0415
        pol = hwpolicy.load_policy(POLICY)
        with tempfile.TemporaryDirectory() as t:
            src, dst = saved(usb_board(), t), Path(t) / "out.kicad_pcb"
            U.build(str(src), str(dst))
            after = rules_pcb.rq06_diff_pair(hwpcb.load(dst), pol, thresholds.DEFAULT)
            board = pcbnew.LoadBoard(str(dst))
            via = next(x for x in tracks(board) if x.GetClass() == "PCB_VIA" and x.GetNetname() == "/USB_DP")
            board.Remove(via)
            broken = Path(t) / "broken.kicad_pcb"
            pcbnew.SaveBoard(str(broken), board)
            bad = rules_pcb.rq06_diff_pair(hwpcb.load(broken), pol, thresholds.DEFAULT)
        self.assertEqual([(f.rule, f.message) for f in after], [])
        self.assertTrue(any("via count" in f.message for f in bad), bad)

    def test_a_pad_of_the_line_further_away_is_made_equal_with_a_bump(self):
        rep, board, _ = self.run_build(esd_dn_dx=0.0, esd_dn_dy=-1.6)           # the DN pad of the ESD part is 1.6 mm closer to U9
        self.assertEqual(U.check(board), [])
        self.assertLessEqual(rep["skew_mm"], U.SKEW_LIMIT)

    def test_a_large_skew_is_made_equal_with_several_bumps(self):
        """Real board (plan 22 S3 dry run): the two lines differed by 11 mm. A pad 5 mm closer to the module needs a meander."""
        rep, board, _ = self.run_build(esd_dn_dy=-5.0)
        self.assertEqual(U.check(board), [])
        self.assertLessEqual(rep["skew_mm"], U.SKEW_LIMIT)
        self.assertEqual(rep["vias"], {"/USB_DP": 1, "/USB_DN": 1})

    def test_two_runs_give_the_same_bytes(self):
        a = self.run_build()[2]
        b = self.run_build()[2]
        self.assertEqual(a, b)

    def test_no_path_exits_1_and_writes_no_board(self):
        with tempfile.TemporaryDirectory() as t:
            src, dst = saved(usb_board(wall=True), t), Path(t) / "out.kicad_pcb"
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                rc = U.main([str(src), str(dst)])
            self.assertEqual(rc, 1)
            self.assertIn("USB pair not routed", err.getvalue())
            self.assertFalse(dst.exists())

    def test_usage_exits_2(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(U.main(["only-one"]), 2)

    def test_main_prints_a_json_report_on_success(self):
        with tempfile.TemporaryDirectory() as t:
            src, dst = saved(usb_board(), t), Path(t) / "out.kicad_pcb"
            out = io.StringIO()
            with redirect_stdout(out):
                rc = U.main([str(src), str(dst)])
            self.assertEqual(rc, 0)
            rep = json.loads(out.getvalue().strip().splitlines()[-1])
            self.assertEqual(set(rep), {"order", "ties", "length_mm", "vias", "layers", "skew_mm"})


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PairAfterCleanUp(unittest.TestCase):
    """Plan 22 S5 (RQ-06): the clean-up rounds can rip up the pair; `pcb_fix.usb_pair_again` lays it again."""

    @staticmethod
    def folder(t, damage, wall=False):
        import pcb_fix  # noqa: PLC0415
        src, dst = saved(usb_board(), t), Path(t) / "good.kicad_pcb"
        U.build(str(src), str(dst))
        b = pcbnew.LoadBoard(str(dst))
        if damage:                                     # what a rip-up and a grid re-route do: one line loses a via
            gone = [x for x in tracks(b) if x.GetNetname() == "/USB_DP" and x.GetClass() == "PCB_VIA"]
            for x in gone:
                b.Remove(x)
            pcb_fix._KEEP.extend(gone)
        pcbnew.SaveBoard(str(Path(t) / "cur.kicad_pcb"), b)
        Path(t, "drc_cur.json").write_text(json.dumps({"violations": [], "unconnected_items": []}))
        return b

    @staticmethod
    def drc(worse):
        def run(src, out):
            Path(out).write_text(json.dumps({"violations": [], "unconnected_items": [{}] * worse}))
        return run

    def test_a_pair_that_meets_the_limits_is_left_alone(self):
        import pcb_fix  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as t:
            self.folder(t, damage=False)
            self.assertEqual(pcb_fix.usb_pair_again(t, "cur", lambda n: None, self.drc(0)), "cur")
            self.assertFalse((Path(t) / "fixu.kicad_pcb").exists())

    def test_a_damaged_pair_is_laid_again_and_meets_the_limits(self):
        import pcb_fix  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as t:
            self.assertNotEqual(U.check(self.folder(t, damage=True)), [])
            aux = []
            self.assertEqual(pcb_fix.usb_pair_again(t, "cur", aux.append, self.drc(0)), "fixu")
            self.assertEqual(aux, ["fixu"])
            self.assertEqual(U.check(pcbnew.LoadBoard(str(Path(t) / "fixu.kicad_pcb"))), [])

    def test_the_new_pair_is_dropped_when_it_costs_a_connection(self):
        import pcb_fix  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as t:
            self.folder(t, damage=True)
            self.assertEqual(pcb_fix.usb_pair_again(t, "cur", lambda n: None, self.drc(1)), "cur")
            self.assertTrue((Path(t) / "fixu.kicad_pcb").exists())     # made, then judged worse

    def test_a_pair_that_cannot_be_laid_again_keeps_the_board(self):
        import pcb_fix  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as t:
            good = self.folder(t, damage=True)
            wall = usb_board(wall=True)                    # the keep-out across the way: no path for the pair
            for x in tracks(good):
                if x.GetNetname() not in R.USB_PAIR:
                    wall.Add(x.Duplicate())
            wall_path = Path(t) / "cur.kicad_pcb"
            pcbnew.SaveBoard(str(wall_path), wall)
            self.assertEqual(pcb_fix.usb_pair_again(t, "cur", lambda n: None, self.drc(0)), "cur")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Geometry(unittest.TestCase):
    def test_skew_limit_equals_the_gate_threshold(self):
        from hwq import thresholds  # noqa: PLC0415
        self.assertEqual(U.SKEW_LIMIT, thresholds.DEFAULT.skew_max_mm)

    def test_a_bump_adds_the_stated_length_and_keeps_the_ends_and_the_grid(self):
        for a, b in (((0.0, 0.0), (10.0, 0.0)), ((0.0, 0.0), (0.0, -8.0)), ((1.0, 1.0), (7.0, 7.0))):
            for side in (1, -1):
                pts = U.bump(a, b, 1.5, side)
                self.assertEqual((pts[0], pts[-1]), (a, b))
                length = sum(U.seg_length(p, q) for p, q in zip(pts, pts[1:]))
                self.assertAlmostEqual(length, U.seg_length(a, b) + 1.5 * (2 - math.sqrt(2)), places=6)
                for p, q in zip(pts, pts[1:]):
                    dx, dy = abs(q[0] - p[0]), abs(q[1] - p[1])
                    self.assertTrue(dx < 1e-9 or dy < 1e-9 or abs(dx - dy) < 1e-9, (a, b, side, p, q))
                self.assertTrue(R.corners_ok(pts), pts)

    def test_the_two_ties_would_cross_on_one_layer(self):
        """The reason for opposite layers (J1 pad geometry of the GCT USB4085): A6-B6 and A7-B7 are crossing diagonals."""
        a6, b6, a7, b7 = (2.55, 0.0), (3.4, 1.35), (3.4, 0.0), (2.55, 1.35)

        def ccw(p, q, r):
            return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
        self.assertLess(ccw(a6, b6, a7) * ccw(a6, b6, b7), 0)
        self.assertLess(ccw(a7, b7, a6) * ccw(a7, b7, b6), 0)


if __name__ == "__main__":
    unittest.main()
