# SPDX-License-Identifier: Apache-2.0
"""Post-route clean-up (src/pcb_fix.py): parsing, track runs, and one routed connection on a small board. Needs pcbnew;
skipped visibly without it.
Run: cd hw/kicad/ && PYTHONPATH=src:tests python3 -m unittest test_pcb_fix
"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))

try:
    import pcbnew
    import pcb_fix
    import pcb_full
    import pcb_rules
except ImportError:
    pcbnew = None


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Parsing(unittest.TestCase):
    def test_pad_track_via_descriptions(self):
        self.assertEqual(pcb_fix.parse_item("Pad 2 [GND] of C15 on B.Cu"), ("pad", "C15", "2", "GND", "B.Cu"))
        self.assertEqual(pcb_fix.parse_item("PTH pad A6 [Net-(J1-D+-PadA6)] of J1"), ("pad", "J1", "A6", "Net-(J1-D+-PadA6)", None))
        self.assertEqual(pcb_fix.parse_item("Track [/BUTTON] on F.Cu, length 0,4778 mm"), ("track", "/BUTTON", "F.Cu"))
        self.assertEqual(pcb_fix.parse_item("Via [GND] on F.Cu - B.Cu"), ("via", "GND"))
        self.assertIsNone(pcb_fix.parse_item("Zone [GND] on In1.Cu, priority 2"))

    def test_seg_points_include_both_ends(self):
        pts = pcb_fix.seg_points(0, 0, 1, 0, 0.25)
        self.assertEqual(pts[0], (0, 0))
        self.assertEqual(pts[-1], (1, 0))
        self.assertEqual(len(pts), 5)

    def test_run_of_stops_at_junctions_and_stoppers(self):
        a, b, c, d, e = (0, 0), (1, 0), (2, 0), (3, 0), (2, 1)
        s1, s2, s3, s4 = object(), object(), object(), object()
        same = [(s1, a, b), (s2, b, c), (s3, c, d), (s4, c, e)]          # a T at c
        got = pcb_fix.run_of(s1, same, set())
        self.assertEqual({id(x) for x in got}, {id(s1), id(s2)})         # the run stops at the junction c
        got = pcb_fix.run_of(s1, [(s1, a, b), (s2, b, c)], {b})          # a via or pad at b stops the run
        self.assertEqual({id(x) for x in got}, {id(s1)})

    def test_count_reads_violations_and_unconnected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "d.json"
            p.write_text(json.dumps({"violations": [{"type": "clearance"}, {"type": "silk_overlap"}, {"type": "clearance"}],
                                     "unconnected_items": [{}, {}, {}]}))
            self.assertEqual(pcb_fix.count(str(p), ("clearance",)), 2)
            self.assertEqual(pcb_fix.count(str(p), ("unconnected_items",)), 3)
            self.assertEqual(pcb_fix.count(str(p), ("clearance", "unconnected_items")), 5)


def small_board():
    """Three pads in a row, two of net A (left and right) and a pad of net B between them, 1.0 mm wide: the route
    from the left pad to the right pad has to go round the pad of B."""
    b = pcbnew.BOARD()
    nets = {}
    for name in ("A", "B"):
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    cx, cy = pcb_full.CX, pcb_full.CY
    for ref, net, x, y in (("L", "A", cx - 4.0, cy), ("R", "A", cx + 4.0, cy), ("M", "B", cx, cy)):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference(ref)
        f.SetPosition(pcb_full.vec(x, y))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(pcb_full.mm(1.0), pcb_full.mm(1.0) * (6 if ref == "M" else 1)))
        p.SetPosition(pcb_full.vec(x, y))
        p.SetNet(nets[net])
        f.Add(p)
        b.Add(f)
    edge = pcbnew.PCB_SHAPE(b)
    edge.SetShape(pcbnew.SHAPE_T_CIRCLE)
    edge.SetStart(pcb_full.vec(cx, cy))
    edge.SetEnd(pcb_full.vec(cx + 20.0, cy))
    edge.SetLayer(pcbnew.Edge_Cuts)
    b.Add(edge)
    return b


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class InsideMask(unittest.TestCase):
    """Plan 08 section S item 3: on the board the router mask is the circle minus the notch circle, as MO.inside_pcb says (no tab,
    no slot)."""

    @staticmethod
    def big_board():
        b = small_board()
        edge = pcbnew.PCB_SHAPE(b)
        edge.SetShape(pcbnew.SHAPE_T_CIRCLE)
        edge.SetStart(pcb_full.vec(pcb_full.CX, pcb_full.CY))
        edge.SetEnd(pcb_full.vec(pcb_full.CX + 29.25, pcb_full.CY))
        edge.SetLayer(pcbnew.Edge_Cuts)
        b.Add(edge)
        return b

    def test_the_mask_equals_inside_pcb_on_the_grid_for_three_margins(self):
        import numpy as np
        import mech_outline
        fx = pcb_fix.Fixer(self.big_board())
        for margin in (0.2, 0.4, 0.65):
            mask = fx.inside_mask(margin)
            bad = 0
            for iy in range(0, fx.ny, 3):
                for ix in range(0, fx.nx, 3):
                    x, y = fx.x0 + ix * pcb_fix.RES - pcb_full.CX, pcb_full.CY - (fx.y0 + iy * pcb_fix.RES)
                    bad += bool(mask[iy, ix]) != mech_outline.inside_pcb(x, y, margin)
            self.assertEqual(bad, 0, margin)
            self.assertTrue(np.count_nonzero(mask) > 100000)

    def test_the_notch_and_the_strip_side_edge(self):
        import mech_outline
        fx = pcb_fix.Fixer(self.big_board())
        mask = fx.inside_mask(0.4)
        ncx, ncy = mech_outline.polar(29.25, mech_outline.m("NOTCH_AZ"))
        cell = lambda x, y: (int(round((pcb_full.CY - y - fx.y0) / pcb_fix.RES)), int(round((pcb_full.CX + x - fx.x0) / pcb_fix.RES)))  # noqa: E731
        iy, ix = cell(ncx, ncy)
        self.assertFalse(mask[iy, ix])                                                   # the notch centre
        iy, ix = cell(*mech_outline.polar(29.25 - 3.0, mech_outline.m("NOTCH_AZ")))
        self.assertTrue(mask[iy, ix])                                                    # 3 mm inside the notch
        iy, ix = cell(*mech_outline.polar(29.25 - 0.1, 0.0))
        self.assertFalse(mask[iy, ix])                                                   # 0.1 mm from the edge


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class RouteOneConnection(unittest.TestCase):
    def test_path_goes_round_a_foreign_pad_and_keeps_the_clearance(self):
        b = small_board()
        fx = pcb_fix.Fixer(b)
        cx, cy = pcb_full.CX, pcb_full.CY
        w = pcb_rules.TRACK
        path = fx.route("A", (cx - 4.0, cy), "F.Cu", (cx + 4.0, cy), "F.Cu", w)
        self.assertIsNotNone(path)
        fx.commit("A", path, (cx - 4.0, cy), (cx + 4.0, cy), w)
        tracks = [a for a in fx.added if a[0] == "track"]
        self.assertTrue(tracks)
        # the pad of B spans y from cy-3 to cy+3 on F.Cu and x cx+-0.5: no track point may be closer than clearance + w/2
        for t in tracks:
            _, net, layer, a, e = t
            for px, py in pcb_fix.seg_points(a[0], a[1], e[0], e[1], 0.05):
                if layer == "F.Cu":
                    dx = max(abs(px - cx) - 0.5, 0.0)
                    dy = max(abs(py - cy) - 3.0, 0.0)
                    self.assertGreaterEqual(math.hypot(dx, dy), pcb_rules.CLEARANCE + w / 2 - 1e-6)
        self.assertTrue(any(a[0] == "via" for a in fx.added) or any(t[2] != "F.Cu" for t in tracks) or
                        any(abs(t[3][1] - cy) > 3.0 or abs(t[4][1] - cy) > 3.0 for t in tracks))

    def test_committed_tracks_are_octilinear_with_off_grid_ends(self):
        """Plan 22 S3 item 3 (RQ-02, RQ-03, RQ-04): a path whose end points sit off the 0.05 mm grid still gets only 45 degree
        segments, no corner below 90 degrees and no two collinear fragments."""
        for off in ((0.013, 0.021), (-0.02, 0.011), (0.0, 0.0), (0.024, -0.024)):
            b = small_board()
            fx = pcb_fix.Fixer(b)
            cx, cy = pcb_full.CX, pcb_full.CY
            w = pcb_rules.TRACK
            p0, p1 = (cx - 4.0 + off[0], cy + off[1]), (cx + 4.0 - off[1], cy - off[0])
            path = fx.route("A", p0, "F.Cu", p1, "F.Cu", w)
            self.assertIsNotNone(path)
            fx.commit("A", path, p0, p1, w)
            tracks = [t for t in fx.added if t[0] == "track" and t[2] == "F.Cu"]
            self.assertTrue(tracks)
            self.assertEqual(tracks[0][3], p0)
            self.assertEqual(tracks[-1][4], p1)
            for _, _, _, a, e in tracks:
                dx, dy = abs(e[0] - a[0]), abs(e[1] - a[1])
                self.assertTrue(dx < 1e-4 or dy < 1e-4 or abs(dx - dy) < 1e-4, (off, a, e))
            for t0, t1 in zip(tracks, tracks[1:]):
                if t0[4] == t1[3]:
                    self.assertTrue(pcb_rules.corners_ok([t0[3], t0[4], t1[4]]), (off, t0, t1))
            for (a, e), (e2, f) in zip(((t[3], t[4]) for t in tracks), ((t[3], t[4]) for t in tracks[1:])):
                if e != e2:                                              # the next track starts after a via
                    continue
                u, v = (e[0] - a[0], e[1] - a[1]), (f[0] - e2[0], f[1] - e2[1])
                cross = abs(u[0] * v[1] - u[1] * v[0]) / (math.hypot(*u) * math.hypot(*v))
                self.assertGreater(cross, 0.1, (off, a, e, f))          # not two collinear segments

    def test_a_two_layer_board_gets_no_copper_on_the_inner_layers(self):
        """Plan 22 S3 item 8 (two-layer probe: `item_on_disabled_layer`): the router never uses In1 or In2 of a two-layer board; on a
        four-layer board it still may."""
        for layers in (2, 4):
            b = small_board()
            b.SetCopperLayerCount(layers)
            fx = pcb_fix.Fixer(b)
            self.assertEqual(fx.enabled, {"F.Cu": True, "In1.Cu": layers == 4, "In2.Cu": layers == 4, "B.Cu": True})
            cx, cy = pcb_full.CX, pcb_full.CY
            path = fx.route("A", (cx - 4.0, cy), "F.Cu", (cx + 4.0, cy), "F.Cu", pcb_rules.TRACK)
            self.assertIsNotNone(path)
            used = {pcb_fix.LAYERS[li] for _, _, li in path}
            if layers == 2:
                self.assertLessEqual(used, {"F.Cu", "B.Cu"})

    def test_grid_points_sit_on_the_session_grid(self):
        """Batch p1b10 (2026-11-19): vias of the ring generator and the clean-up at y = ...8913 mm (the board centre is not
        on the 0.1 um grid) came back from the router with off-centre track ends; the clean-up then ripped up ring stubs it
        could not lay again. Grid points (vias, corners) sit on the Specctra grid, as the stitch vias do."""
        fx = pcb_fix.Fixer(small_board())
        for ix, iy in ((0, 0), (17, 33), (123, 4)):
            for v in fx.xy(ix, iy):
                self.assertEqual(pcbnew.FromMM(v) % 100, 0, v)          # nm; 100 nm = 0.1 um

    def test_no_path_when_the_target_is_walled_in(self):
        b = small_board()
        fx = pcb_fix.Fixer(b)
        cx, cy = pcb_full.CX, pcb_full.CY
        fx.hard["F.Cu"][:, :] = True                       # block every layer completely
        for L in pcb_fix.LAYERS:
            fx.hard[L][:, :] = True
        self.assertIsNone(fx.route("A", (cx - 4.0, cy), "F.Cu", (cx + 4.0, cy), "F.Cu", pcb_rules.TRACK))


def tracks_board(segs, pads=(), vias=()):
    """Synthetic board: `segs` = [(x0, y0, x1, y1, width, net)] on F.Cu; `pads` = [(x, y, net)] (0.5 mm square, F.Cu);
    `vias` = [(x, y, net)]. Net names are created as needed."""
    b = pcbnew.BOARD()
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = pcbnew.NETINFO_ITEM(b, name)
            b.Add(nets[name])
        return nets[name]
    for x0, y0, x1, y1, w, n in segs:
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcb_full.vec(x0, y0))
        t.SetEnd(pcb_full.vec(x1, y1))
        t.SetWidth(pcb_full.mm(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(net(n))
        b.Add(t)
    for k, (x, y, n) in enumerate(pads):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference("P%d" % k)
        f.SetPosition(pcb_full.vec(x, y))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(pcb_full.mm(0.5), pcb_full.mm(0.5)))
        p.SetPosition(pcb_full.vec(x, y))
        p.SetNet(net(n))
        f.Add(p)
        b.Add(f)
    for x, y, n in vias:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcb_full.vec(x, y))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(net(n))
        b.Add(v)
    return b


def track_list(b):
    tr = b.Tracks()
    return sorted((round(pcbnew.ToMM(t.GetStart().x), 3), round(pcbnew.ToMM(t.GetStart().y), 3),
                   round(pcbnew.ToMM(t.GetEnd().x), 3), round(pcbnew.ToMM(t.GetEnd().y), 3), round(pcbnew.ToMM(t.GetWidth()), 3))
                  for t in (tr[i] for i in range(tr.size())) if t.GetClass() == "PCB_TRACK")


POLICY = Path(__file__).resolve().parents[3] / "scripts" / "hwq" / "policy" / "busy-light.json"


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class MergeCollinear(unittest.TestCase):
    """Plan 22 S3 item 4 (RQ-04)."""

    def test_two_collinear_segments_of_one_width_become_one(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 3, cy, 0.15, "A")])
        self.assertEqual(pcb_fix.merge_collinear(b), 1)
        self.assertEqual(track_list(b), [(cx, cy, cx + 3, cy, 0.15)])

    def test_a_chain_of_three_becomes_one_in_either_order_of_the_ends(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx + 2, cy + 2, cx + 3, cy + 3, 0.2, "A"), (cx, cy, cx + 1, cy + 1, 0.2, "A"),
                          (cx + 2, cy + 2, cx + 1, cy + 1, 0.2, "A")])
        self.assertEqual(pcb_fix.merge_collinear(b), 2)
        (t,) = track_list(b)
        self.assertEqual({(t[0], t[1]), (t[2], t[3])}, {(cx, cy), (cx + 3, cy + 3)})

    def test_a_corner_a_different_width_a_pad_a_via_and_a_branch_keep_their_segments(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        keep = {
            "corner": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy + 1, 0.15, "A")], (), ()),
            "width": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.2, "A")], (), ()),
            "pad": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "A")], [(cx + 1, cy, "A")], ()),
            "via": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "A")], (), [(cx + 1, cy, "A")]),
            "branch": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "A"), (cx + 1, cy, cx + 1, cy + 1, 0.15, "A")], (), ()),
            "nets": ([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "B")], (), ()),
        }
        for name, (segs, pads, vias) in keep.items():
            b = tracks_board(segs, pads, vias)
            before = track_list(b)
            self.assertEqual(pcb_fix.merge_collinear(b), 0, name)
            self.assertEqual(track_list(b), before, name)

    def test_the_gate_rule_rq04_sees_nothing_after_the_merge(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from hwq import pcb as hwpcb, rules_pcb, thresholds, policy as hwpolicy                # noqa: PLC0415
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "A")])
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.kicad_pcb"
            pcbnew.SaveBoard(str(f), b)
            before = rules_pcb.rq04_fragmentation(hwpcb.load(f), hwpolicy.load_policy(POLICY), thresholds.DEFAULT)
            pcb_fix.merge_collinear(b)
            pcbnew.SaveBoard(str(f), b)
            after = rules_pcb.rq04_fragmentation(hwpcb.load(f), hwpolicy.load_policy(POLICY), thresholds.DEFAULT)
        self.assertEqual((len(before), len(after)), (1, 0))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class DefaultProfile(unittest.TestCase):
    """Plan 22 S3 item 8: the waiver profile of the clean-up's strict DRC follows the copper layer count."""

    def test_profile_from_the_layer_count(self):
        with tempfile.TemporaryDirectory() as t:
            for layers in (2, 4):
                b = pcbnew.BOARD()
                b.SetCopperLayerCount(layers)
                f = Path(t) / ("b%d.kicad_pcb" % layers)
                pcbnew.SaveBoard(str(f), b)
                self.assertEqual(pcb_fix.default_profile(str(f)), "stitched-%dl" % layers)

    def test_auto_has_no_fixed_profile_default(self):
        import inspect
        self.assertIsNone(inspect.signature(pcb_fix.auto).parameters["profile"].default)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class TidyTracksStep(unittest.TestCase):
    """The clean-up step keeps each part (`fixm` merge, `fixw` widths) only when the DRC findings did not rise."""

    def run_step(self, findings_after, segs=None):
        cx, cy = pcb_full.CX, pcb_full.CY
        segs = segs or [(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 3, cy, 0.15, "A")]
        b = tracks_board(segs)
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
            Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))
            aux_names = []

            def drc(src, out):
                Path(out).write_text(json.dumps({"violations": [], "unconnected_items": [{}] * findings_after.get(Path(src).stem, 0)}))
            got = pcb_fix.tidy_tracks(t, "cur", aux_names.append, drc)
            return got, aux_names

    def test_kept_when_nothing_gets_worse(self):
        self.assertEqual(self.run_step({}), ("fixm", ["fixm"]))

    def test_dropped_when_a_connection_is_lost(self):
        self.assertEqual(self.run_step({"fixm": 1})[0], "cur")

    def test_a_part_that_costs_a_finding_does_not_take_the_other_with_it(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        segs = [(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 3, cy, 0.15, "A"),       # a collinear pair, merged by fixm
                (cx, cy + 5, cx + 1, cy + 5, 0.2, "B"), (cx + 1, cy + 5, cx + 2, cy + 6, 0.15, "B")]   # a width step, smoothed by fixw
        self.assertEqual(self.run_step({"fixw": 1}, segs), ("fixm", ["fixm", "fixw"]))
        self.assertEqual(self.run_step({}, segs), ("fixw", ["fixm", "fixw"]))

    def test_nothing_to_do_keeps_the_board(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.15, "A")])
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
            self.assertEqual(pcb_fix.tidy_tracks(t, "cur", lambda n: None, lambda a, o: None), "cur")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class OctilinearJogs(unittest.TestCase):
    """Plan 22 S5 (RQ-02): an off-grid piece of 0.3 to 1.5 mm becomes a diagonal and an axis-parallel piece."""

    def pieces(self, segs, pads=()):
        b = tracks_board(segs, pads)
        n = pcb_fix.octilinear_jogs(b)
        return n, track_list(b)

    @staticmethod
    def on_grid(seg):
        dx, dy = abs(seg[2] - seg[0]), abs(seg[3] - seg[1])
        return dx < 1e-3 or dy < 1e-3 or abs(dx - dy) < 1e-3

    def test_an_off_grid_piece_becomes_two_pieces_on_the_grid_with_the_same_ends(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.pieces([(cx, cy, cx + 1.0, cy + 0.4, 0.15, "A")])
        self.assertEqual(n, 1)
        self.assertEqual(len(got), 2)
        self.assertTrue(all(self.on_grid(s) for s in got), got)
        ends = {(s[0], s[1]) for s in got} ^ {(s[2], s[3]) for s in got}
        self.assertEqual(ends, {(round(cx, 3), round(cy, 3)), (round(cx + 1.0, 3), round(cy + 0.4, 3))})
        self.assertTrue(all(s[4] == 0.15 for s in got))

    def test_short_long_straight_and_diagonal_pieces_and_the_pair_nets_are_left_alone(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        for name, seg in (("jog", (cx, cy, cx + 0.28, cy + 0.1, 0.15, "A")), ("long", (cx, cy, cx + 3.0, cy + 1.2, 0.15, "A")),
                          ("axis", (cx, cy, cx + 1.0, cy, 0.15, "A")), ("diagonal", (cx, cy, cx + 1.0, cy + 1.0, 0.15, "A")),
                          ("pair", (cx, cy, cx + 1.0, cy + 0.4, 0.15, "/USB_DP"))):
            n, got = self.pieces([seg])
            self.assertEqual((n, len(got)), (0, 1), name)

    def test_the_other_order_is_used_when_the_first_one_is_too_close_to_another_net(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        wall = (cx + 0.3, cy - 0.3, cx + 0.7, cy - 0.3, 0.15, "B")     # beside the axis-first leg (y = cy), not beside the diagonal-first one
        n, got = self.pieces([(cx, cy, cx + 1.0, cy + 0.4, 0.15, "A"), wall])
        self.assertEqual(n, 1)
        a = [s for s in got if s[:4] != tuple(round(v, 3) for v in wall[:4])]
        self.assertEqual(len(a), 2)
        self.assertTrue(any(abs(s[2] - cx - 0.4) < 1e-3 and abs(s[3] - cy - 0.4) < 1e-3 or abs(s[0] - cx - 0.4) < 1e-3 and abs(s[1] - cy - 0.4) < 1e-3
                            for s in a), a)                            # the corner is at (cx + 0.4, cy + 0.4): the diagonal comes first

    def test_a_piece_with_a_neighbour_on_each_side_stays_when_both_orders_are_blocked(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        segs = [(cx, cy, cx + 1.0, cy + 0.4, 0.15, "A"), (cx + 0.3, cy - 0.3, cx + 0.7, cy - 0.3, 0.15, "B"),
                (cx + 0.5, cy + 0.65, cx + 0.9, cy + 0.65, 0.15, "B")]
        n, got = self.pieces(segs)
        self.assertEqual((n, len(got)), (0, 3))

    def test_a_sharper_corner_at_an_end_is_not_made(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        # The next piece of the net leaves the end of the off-grid piece straight up. The corner there is 68 degrees now. The
        # axis-first order would make it 45 degrees (the last leg is a diagonal), the diagonal-first order makes it 90.
        segs = [(cx, cy, cx + 1.0, cy + 0.4, 0.15, "A"), (cx + 1.0, cy + 0.4, cx + 1.0, cy - 0.6, 0.15, "A")]
        n, got = self.pieces(segs)
        self.assertEqual(n, 1)
        self.assertIn((round(cx, 3), round(cy, 3), round(cx + 0.4, 3), round(cy + 0.4, 3), 0.15), got)

    def test_off_grid_angle_and_interior_helpers(self):
        self.assertAlmostEqual(pcb_fix._off_grid((0, 0), (1, 0.4)), math.degrees(math.atan(0.4)), places=6)
        self.assertAlmostEqual(pcb_fix._off_grid((0, 0), (1, 1)), 0.0, places=6)
        self.assertAlmostEqual(pcb_fix._interior((1, 0), (0, 0), (0, 1)), 90.0, places=6)
        self.assertAlmostEqual(pcb_fix._interior((1, 0), (0, 0), (-1, 0)), 180.0, places=6)

    def test_the_clean_up_part_is_kept_only_when_the_findings_did_not_rise(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        for worse, want in ((0, "fixo"), (1, "cur")):
            b = tracks_board([(cx, cy, cx + 1.0, cy + 0.4, 0.15, "A")])
            with tempfile.TemporaryDirectory() as t:
                pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
                Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))

                def drc(src, out, worse=worse):
                    Path(out).write_text(json.dumps({"violations": [], "unconnected_items": [{}] * worse}))
                self.assertEqual(pcb_fix.octilinear_step(t, "cur", lambda n: None, drc), want)

    def test_nothing_to_do_keeps_the_board(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1.0, cy, 0.15, "A")])
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
            Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))
            self.assertEqual(pcb_fix.octilinear_step(t, "cur", lambda n: None, lambda a, o: None), "cur")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class TidyCorners(unittest.TestCase):
    """Plan 22 S5 (RQ-03): fold-backs, copies and tiny pieces at acute corners."""

    def run_it(self, segs):
        b = tracks_board(segs)
        n = pcb_fix.tidy_corners(b)
        return n, track_list(b)

    def test_a_zero_length_piece_is_removed(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.run_it([(cx, cy, cx + 1, cy, 0.15, "A"), (cx + 1, cy, cx + 1, cy, 0.15, "A")])
        self.assertEqual((n, got), (1, [(cx, cy, cx + 1, cy, 0.15)]))

    def test_a_fold_back_makes_the_longer_piece_start_where_the_shorter_one_ends(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.run_it([(cx, cy, cx + 1.0, cy, 0.15, "A"), (cx, cy, cx + 0.4, cy, 0.15, "A")])
        self.assertEqual(n, 1)
        self.assertEqual(got, [(cx, cy, cx + 0.4, cy, 0.15), (cx + 0.4, cy, cx + 1.0, cy, 0.15)])

    def test_a_copy_of_a_piece_is_removed(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.run_it([(cx, cy, cx + 0.5, cy + 0.5, 0.15, "A"), (cx, cy, cx + 0.5, cy + 0.5, 0.15, "A")])
        self.assertEqual((n, len(got)), (1, 1))

    def test_a_dead_end_stub_at_an_acute_corner_is_removed(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.run_it([(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 0.05, cy + 0.05, 0.15, "A")])
        self.assertEqual((n, got), (1, [(cx, cy, cx + 2.0, cy, 0.15)]))

    def test_a_tiny_piece_with_a_continuation_is_removed_and_the_continuation_starts_at_the_node(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        n, got = self.run_it([(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 0.05, cy + 0.05, 0.15, "A"),
                              (cx + 0.05, cy + 0.05, cx + 0.05, cy + 1.05, 0.15, "A")])
        self.assertEqual(n, 1)
        self.assertEqual(got, [(cx, cy, cx + 0.05, cy + 1.05, 0.15), (cx, cy, cx + 2.0, cy, 0.15)])

    def test_a_piece_of_no_length_at_a_via_is_kept(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx + 2.0, cy, cx + 2.0000001, cy, 0.15, "A")], vias=[(cx + 2.0, cy, "A")])
        self.assertEqual(pcb_fix.tidy_corners(b), 0)

    def test_a_corner_near_a_via_is_left_alone(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1.0, cy, 0.15, "A"), (cx, cy, cx + 0.4, cy, 0.15, "A")], vias=[(cx + 0.4, cy, "A")])
        self.assertEqual(pcb_fix.tidy_corners(b), 0)

    def test_a_tiny_piece_that_ends_in_a_via_or_a_pad_is_not_a_stub(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 0.05, cy + 0.05, 0.15, "A")], vias=[(cx + 0.05, cy + 0.05, "A")])
        self.assertEqual(pcb_fix.tidy_corners(b), 0)
        self.assertEqual(len(track_list(b)), 2)

    def test_a_bridge_of_a_micrometre_to_a_via_centre_stays(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx + 2.0, cy, cx + 2.0016, cy, 0.15, "A")], vias=[(cx + 2.0016, cy, "A")])
        self.assertEqual(pcb_fix.tidy_corners(b), 0)
        self.assertEqual(len(track_list(b)), 2)

    def test_a_real_corner_a_right_angle_a_junction_and_the_pair_nets_are_left_alone(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        keep = {
            "sharp but long": [(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 1.0, cy + 1.0, 0.15, "A")],
            "right angle": [(cx, cy, cx + 1.0, cy, 0.15, "A"), (cx, cy, cx, cy + 1.0, 0.15, "A")],
            "junction": [(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 0.4, cy, 0.15, "A"), (cx, cy, cx, cy + 1.0, 0.15, "A")],
            "pair": [(cx, cy, cx + 1.0, cy, 0.15, "/USB_DP"), (cx, cy, cx + 0.4, cy, 0.15, "/USB_DP")],
        }
        for name, segs in keep.items():
            n, got = self.run_it(segs)
            self.assertEqual((n, len(got)), (0, len(segs)), name)

    def test_the_clean_up_part_is_kept_only_when_the_findings_did_not_rise(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        for worse, want in ((0, "fixc"), (1, "cur")):
            b = tracks_board([(cx, cy, cx + 1.0, cy, 0.15, "A"), (cx, cy, cx + 0.4, cy, 0.15, "A")])
            with tempfile.TemporaryDirectory() as t:
                pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
                Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))

                def drc(src, out, worse=worse):
                    Path(out).write_text(json.dumps({"violations": [], "unconnected_items": [{}] * worse}))
                self.assertEqual(pcb_fix.corner_step(t, "cur", lambda n: None, drc), want)

    def test_without_the_moves_when_the_full_step_costs_a_finding(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        segs = [(cx, cy, cx + 2.0, cy, 0.15, "A"), (cx, cy, cx + 0.05, cy + 0.05, 0.15, "A"),       # a tiny piece with a continuation
                (cx + 0.05, cy + 0.05, cx + 0.05, cy + 1.05, 0.15, "A"),
                (cx, cy + 5, cx + 1.0, cy + 5, 0.15, "B"), (cx, cy + 5, cx + 0.4, cy + 5, 0.15, "B")]   # a fold-back
        b = tracks_board(segs)
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
            Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))
            calls = []

            def drc(src, out):
                calls.append(out)
                Path(out).write_text(json.dumps({"violations": [], "unconnected_items": [{}] * (1 if len(calls) == 1 else 0)}))
            self.assertEqual(pcb_fix.corner_step(t, "cur", lambda n: None, drc), "fixc")
            self.assertEqual(len(calls), 2)
            kept = track_list(pcbnew.LoadBoard("%s/fixc.kicad_pcb" % t))
        self.assertIn((cx + 0.05, cy + 0.05, cx + 0.05, cy + 1.05, 0.15), kept)       # the piece with the continuation was not moved
        self.assertNotIn((cx, cy + 5, cx + 1.0, cy + 5, 0.15), kept)                    # the fold-back was dealt with

    def test_nothing_to_do_keeps_the_board(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1.0, cy, 0.15, "A")])
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard("%s/cur.kicad_pcb" % t, b)
            Path("%s/drc_cur.json" % t).write_text(json.dumps({"violations": [], "unconnected_items": []}))
            self.assertEqual(pcb_fix.corner_step(t, "cur", lambda n: None, lambda a, o: None), "cur")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class SmoothWidthSteps(unittest.TestCase):
    """Plan 22 S3 item 4 (RQ-01): a width changes only at a pad, a via or a branch."""

    def test_a_step_inside_a_run_is_removed_to_the_narrow_width_of_a_signal_net(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.2, "A"), (cx + 1, cy, cx + 2, cy + 1, 0.15, "A"), (cx + 2, cy + 1, cx + 3, cy + 1, 0.25, "A")])
        self.assertEqual(pcb_fix.smooth_width_steps(b), 2)
        self.assertEqual({w for *_, w in track_list(b)}, {0.15})

    def test_a_power_net_takes_the_wide_width(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.65, "VBUS"), (cx + 1, cy, cx + 2, cy + 1, 0.3, "VBUS")])
        pcb_fix.smooth_width_steps(b)
        self.assertEqual({w for *_, w in track_list(b)}, {0.65})

    def test_a_step_at_a_pad_a_via_or_a_branch_stays(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        two = [(cx, cy, cx + 1, cy, 0.3, "A"), (cx + 1, cy, cx + 2, cy, 0.15, "A")]
        cases = {"pad": (two, [(cx + 1, cy, "A")], ()), "via": (two, (), [(cx + 1, cy, "A")]),
                 "branch": (two + [(cx + 1, cy, cx + 1, cy + 1, 0.15, "A")], (), ())}
        for name, (segs, pads, vias) in cases.items():
            b = tracks_board(segs, pads, vias)
            before = track_list(b)
            self.assertEqual(pcb_fix.smooth_width_steps(b), 0, name)
            self.assertEqual(track_list(b), before, name)

    # Plan 22 S5 (owner choice of 2026-12-11): width smoothing per chain, clearance checked for every piece that gets wider.
    def test_a_chain_that_does_not_fit_stays_and_the_other_chains_are_widened(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        blocked = [(cx, cy, cx + 1, cy, 0.65, "VBUS"), (cx + 1, cy, cx + 2, cy, 0.49, "VBUS"),
                   (cx + 1.2, cy + 0.5, cx + 1.8, cy + 0.5, 0.15, "OTHER")]       # 0.18 mm from the narrow piece, 0.10 mm from a wide one
        free = [(cx, cy + 10, cx + 1, cy + 10, 0.65, "VBUS_IC"), (cx + 1, cy + 10, cx + 2, cy + 10, 0.49, "VBUS_IC")]
        b = tracks_board(blocked + free)
        self.assertEqual(pcb_fix.smooth_width_steps(b), 1)
        rows = {}
        for x0, y0, x1, y1, w in track_list(b):
            if w != 0.15:                                                           # not the blocking track
                rows.setdefault(round(y0 - cy), set()).add(w)
        self.assertEqual(rows[0], {0.65, 0.49})                                     # the blocked chain keeps both widths
        self.assertEqual(rows[10], {0.65})                                          # the free chain got one width

    def test_a_chain_that_fits_is_widened_as_before(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.65, "VBUS"), (cx + 1, cy, cx + 2, cy, 0.49, "VBUS"),
                          (cx + 1.2, cy + 1.0, cx + 1.8, cy + 1.0, 0.15, "OTHER")])
        self.assertEqual(pcb_fix.smooth_width_steps(b), 1)
        self.assertEqual({w for x0, y0, x1, y1, w in track_list(b) if y0 == y1 == cy}, {0.65})

    def test_a_blocked_neck_at_a_pad_stays_narrow_and_the_rest_of_the_chain_is_widened(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx - 1, cy, cx, cy, 0.49, "VBUS"), (cx, cy, cx + 1, cy, 0.65, "VBUS"),
                          (cx + 1, cy, cx + 1.5, cy, 0.49, "VBUS"),               # 0.5 mm long, a pad of VBUS at its end
                          (cx + 1.1, cy + 0.5, cx + 1.4, cy + 0.5, 0.15, "OTHER")],
                         pads=[(cx + 1.5, cy, "VBUS")])
        self.assertEqual(pcb_fix.smooth_width_steps(b), 1)
        widths = {(round(x0 - cx, 1), w) for x0, y0, x1, y1, w in track_list(b) if y0 == y1 == cy}
        self.assertEqual(widths, {(-1.0, 0.65), (0.0, 0.65), (1.0, 0.49)})

    def test_a_blocked_piece_that_is_not_a_neck_keeps_the_whole_chain(self):
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx - 1, cy, cx, cy, 0.49, "VBUS"), (cx, cy, cx + 1, cy, 0.65, "VBUS"),
                          (cx + 1, cy, cx + 2, cy, 0.49, "VBUS"),
                          (cx + 1.2, cy + 0.5, cx + 1.8, cy + 0.5, 0.15, "OTHER")])
        before = track_list(b)
        self.assertEqual(pcb_fix.smooth_width_steps(b), 0)
        self.assertEqual(track_list(b), before)

    def test_the_gate_rule_rq01_sees_nothing_after_the_smoothing(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from hwq import pcb as hwpcb, rules_pcb, thresholds, policy as hwpolicy                # noqa: PLC0415
        cx, cy = pcb_full.CX, pcb_full.CY
        b = tracks_board([(cx, cy, cx + 1, cy, 0.2, "A"), (cx + 1, cy, cx + 2, cy + 1, 0.15, "A")])
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.kicad_pcb"
            pcbnew.SaveBoard(str(f), b)
            before = rules_pcb.rq01_width_continuity(hwpcb.load(f), hwpolicy.load_policy(POLICY), thresholds.DEFAULT)
            pcb_fix.smooth_width_steps(b)
            pcbnew.SaveBoard(str(f), b)
            after = rules_pcb.rq01_width_continuity(hwpcb.load(f), hwpolicy.load_policy(POLICY), thresholds.DEFAULT)
        self.assertEqual((len(before), len(after)), (1, 0))


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class SnapToVias(unittest.TestCase):
    """Regression (ring12 run 8): two +5V track ends 0.009 and 0.05 mm beside a via made the gate fail with
    track_not_centered_on_via; snap_to_vias existed but nothing called it."""

    def board(self):
        b = pcbnew.BOARD()
        net = pcbnew.NETINFO_ITEM(b, "N")
        b.Add(net)
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(pcb_full.vec(59.25, 34.148913))
        via.SetNet(net)
        b.Add(via)
        for (x0, y0, x1, y1) in ((59.2431, 34.1547, 59.2, 34.148913), (59.2, 34.148913, 58.7, 34.148913)):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcb_full.vec(x0, y0))
            t.SetEnd(pcb_full.vec(x1, y1))
            t.SetLayer(pcbnew.B_Cu)
            t.SetWidth(pcb_full.mm(0.1))
            t.SetNet(net)
            b.Add(t)
        return b

    def tracks(self, b):
        tr = b.Tracks()
        return [tr[i] for i in range(tr.size()) if tr[i].GetClass() == "PCB_TRACK"]

    def test_ends_next_to_a_via_move_onto_its_centre_and_a_zero_length_stub_goes(self):
        b = self.board()
        pcb_fix.snap_to_vias(b)
        left = self.tracks(b)
        self.assertEqual(len(left), 1)                            # the 0.04 mm stub became zero length and was removed
        t = left[0]
        self.assertAlmostEqual(pcbnew.ToMM(t.GetStart().x), 59.25, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(t.GetStart().y), 34.148913, places=3)
        self.assertAlmostEqual(pcbnew.ToMM(t.GetEnd().x), 58.7, places=3)

    def test_a_track_end_of_another_net_is_left_alone(self):
        b = self.board()
        other = pcbnew.NETINFO_ITEM(b, "M")
        b.Add(other)
        for t in self.tracks(b):
            t.SetNet(other)
        pcb_fix.snap_to_vias(b)
        self.assertEqual(len(self.tracks(b)), 2)

    def test_only_ends_near_the_given_points_move(self):
        b = self.board()
        pcb_fix.snap_to_vias(b, near=[(10.0, 10.0)])                  # a finding elsewhere: nothing here may move
        self.assertEqual(len(self.tracks(b)), 2)
        pcb_fix.snap_to_vias(b, near=[(59.22, 34.15)])
        self.assertEqual(len(self.tracks(b)), 1)


def stacked_board():
    """Two 1.0 mm pads of net A at the board centre, one on F.Cu and one on B.Cu: the route from one to the other needs a
    via, and before plan 08 the router put it at the pad centre (in both pads)."""
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    net = pcbnew.NETINFO_ITEM(b, "A")
    b.Add(net)
    cx, cy = pcb_full.CX, pcb_full.CY
    for ref, layer in (("T", pcbnew.F_Cu), ("U", pcbnew.B_Cu)):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference(ref)
        f.SetPosition(pcb_full.vec(cx, cy))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(layer)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(pcb_full.mm(1.0), pcb_full.mm(1.0)))
        p.SetPosition(pcb_full.vec(cx, cy))
        p.SetNet(net)
        f.Add(p)
        b.Add(f)
    edge = pcbnew.PCB_SHAPE(b)
    edge.SetShape(pcbnew.SHAPE_T_CIRCLE)
    edge.SetStart(pcb_full.vec(cx, cy))
    edge.SetEnd(pcb_full.vec(cx + 20.0, cy))
    edge.SetLayer(pcbnew.Edge_Cuts)
    b.Add(edge)
    return b


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class NoViaInPad(unittest.TestCase):
    """Plan 08 section 4.3 (HW-008, RV-014): the grid router (and so pcb_ring.py) places no via on an SMD pad of any net."""

    def vias(self, fx):
        return [a[2] for a in fx.added if a[0] == "via"]

    def test_mask_is_the_helper_at_every_cell_near_the_pads(self):
        fx = pcb_fix.Fixer(small_board())
        cx, cy = pcb_full.CX, pcb_full.CY
        ix0, iy0 = fx.cell(cx - 6.0, cy - 5.0)
        ix1, iy1 = fx.cell(cx + 6.0, cy + 5.0)
        bad = [(ix, iy) for iy in range(iy0, iy1 + 1) for ix in range(ix0, ix1 + 1)
               if fx.via_in_pad[iy, ix] != pcb_rules.via_hits_smd_pad(*fx.xy(ix, iy), pcb_rules.VIA_DIA, fx.pad_boxes)]
        self.assertEqual(bad, [])
        for x in (cx - 4.0, cx, cx + 4.0):                     # the pads of net A and of net B alike
            ix, iy = fx.cell(x, cy)
            self.assertTrue(fx.via_in_pad[iy, ix], x)

    def test_layer_change_between_stacked_pads_puts_the_via_beside_them(self):
        import pcb_fabcheck
        b = stacked_board()
        fx = pcb_fix.Fixer(b)
        cx, cy = pcb_full.CX, pcb_full.CY
        path = fx.route("A", (cx, cy), "F.Cu", (cx, cy), "B.Cu", pcb_rules.TRACK)
        self.assertIsNotNone(path)
        fx.commit("A", path, (cx, cy), (cx, cy), pcb_rules.TRACK)
        vias = self.vias(fx)
        self.assertTrue(vias)
        for x, y in vias:
            self.assertFalse(pcb_rules.via_hits_smd_pad(x, y, pcb_rules.VIA_DIA, fx.pad_boxes), (x, y))
        self.assertEqual(pcb_fabcheck.vias_in_smd_pads(b), [])

    def test_a_via_on_the_start_cell_is_judged_at_the_start_point(self):
        # commit puts a via of the start cell at the start point itself, not at the cell centre: a start point 0.02 mm
        # inside the reach of a pad whose cell centre is 0.01 mm outside it may not take a via there
        fx = pcb_fix.Fixer(stacked_board())
        c = fx.xy(*fx.cell(pcb_full.CX + 5.0, pcb_full.CY))
        x1 = c[0] - pcb_rules.VIA_DIA / 2 - pcb_rules.VIA_IN_PAD_GROW - 0.01
        fx.pad_boxes.append((x1 - 1.0, c[1] - 0.5, x1, c[1] + 0.5, True))
        fx.via_in_pad = fx.via_in_pad_mask()
        p0 = (c[0] - 0.02, c[1])
        self.assertEqual(fx.cell(*p0), fx.cell(*c))
        self.assertTrue(pcb_rules.via_hits_smd_pad(*p0, pcb_rules.VIA_DIA, fx.pad_boxes))
        self.assertFalse(pcb_rules.via_hits_smd_pad(*c, pcb_rules.VIA_DIA, fx.pad_boxes))
        path = fx.route("A", p0, "F.Cu", p0, "B.Cu", pcb_rules.TRACK)
        self.assertIsNotNone(path)
        fx.commit("A", path, p0, p0, pcb_rules.TRACK)
        vias = self.vias(fx)
        self.assertTrue(vias)
        for x, y in vias:
            self.assertFalse(pcb_rules.via_hits_smd_pad(x, y, pcb_rules.VIA_DIA, fx.pad_boxes), (x, y))

    def test_commit_refuses_a_via_in_a_pad(self):
        fx = pcb_fix.Fixer(stacked_board())
        ix, iy = fx.cell(pcb_full.CX, pcb_full.CY)
        with self.assertRaises(ValueError):
            fx.commit("A", [(ix, iy, 0), (ix, iy, 3)], (pcb_full.CX, pcb_full.CY), (pcb_full.CX, pcb_full.CY),
                      pcb_rules.TRACK)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class CleanupWidths(unittest.TestCase):
    """Batch p1b7 (2026-11-19): the clean-up re-routed ripped-up +5V pieces at the 0.15 mm default width, and the TPS2553
    output current (analyst assumption 1.0 A) to the regulator ran through 51 mm of 0.15 mm track (Freerouting lays +5V at
    0.6 mm). A supply net keeps its current-based width (NET_WIDTH) in the clean-up too."""

    def test_supply_nets_keep_their_current_width(self):
        self.assertEqual(pcb_fix.width_for("+5V", None), pcb_rules.NET_WIDTH["+5V"])
        self.assertEqual(pcb_fix.width_for("+3V3", None), pcb_rules.NET_WIDTH["+3V3"])

    def test_pieces_at_led_ring_pads_take_the_ring_stub_width(self):
        """The ring cells feed each LED and its capacitor from the In2 plane through 0.25 mm stubs (pcb_ring.STUB, about
        20 mA per LED); a clean-up pair at such a pad keeps that width, the other +5V pairs take NET_WIDTH."""
        import pcb_ring
        led, cap = pcb_ring.cells()[0]
        self.assertEqual(pcb_fix.width_for("+5V", {led}), pcb_ring.STUB)
        self.assertEqual(pcb_fix.width_for("+5V", {cap}), pcb_ring.STUB)
        self.assertEqual(pcb_fix.width_for("+5V", {"U7"}), pcb_rules.NET_WIDTH["+5V"])
        self.assertEqual(pcb_fix.width_for("+5V", {led, "U8"}), pcb_rules.NET_WIDTH["+5V"])

    def test_pair_refs_from_the_drc_items(self):
        v = {"items": [{"description": "Pad 4 [+5V] of D6 on F.Cu"}, {"description": "Track [+5V] on F.Cu, length 0.6364 mm"}]}
        self.assertEqual(pcb_fix.pair_refs(v), {"D6"})

    def test_branches_of_the_split_main_path_and_signals(self):
        for net in pcb_rules.MAIN_PATH_NETS:          # main path locked in stage 1; the clean-up joins branches
            self.assertEqual(pcb_fix.width_for(net, None), pcb_rules.BRANCH_WIDTH)
        self.assertEqual(pcb_fix.width_for("/CC1", None), pcb_rules.NET_TRACK["/CC1"])
        self.assertEqual(pcb_fix.width_for("/LED_DATA", None), pcb_rules.TRACK)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class KeepsBothU7Vias(unittest.TestCase):
    """Plan 11 S3, C7: RIPUP_KINDS removes a via only when a DRC finding names it, so the two vias of U7 pad 6 stay when the
    finding is elsewhere, and the vias that no finding names stay when another finding removes a neighbour."""

    @staticmethod
    def build(tmp):
        b = small_board()
        cx, cy = pcb_full.CX, pcb_full.CY
        net = b.FindNet("A")
        for x in (cx - 4.0, cx + 4.0):                         # the two vias at the ends of the A net (the "U7 pad 6" pair)
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcb_full.vec(x, cy + 2.0))
            v.SetWidth(pcb_full.mm(0.6))
            v.SetDrill(pcb_full.mm(0.3))
            v.SetNet(net)
            b.Add(v)
        t = pcbnew.PCB_TRACK(b)                                # a track of net B that the finding names
        t.SetStart(pcb_full.vec(cx, cy - 5.0))
        t.SetEnd(pcb_full.vec(cx + 3.0, cy - 5.0))
        t.SetWidth(pcb_full.mm(0.2))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet("B"))
        b.Add(t)
        src = Path(tmp) / "b.kicad_pcb"
        pcbnew.SaveBoard(str(src), b)
        (Path(tmp) / pcb_rules.PLACEMENT_JSON).write_text(json.dumps({"tab_r": None}))
        return src

    @staticmethod
    def vias(path):
        b = pcbnew.LoadBoard(str(path))
        tr = b.Tracks()
        return sorted((round(pcbnew.ToMM(tr[i].GetPosition().x), 3), round(pcbnew.ToMM(tr[i].GetPosition().y), 3))
                      for i in range(tr.size()) if tr[i].GetClass() == "PCB_VIA")

    def test_a_clearance_finding_on_another_track_keeps_both_vias(self):
        with tempfile.TemporaryDirectory() as t:
            src = self.build(t)
            cx, cy = pcb_full.CX, pcb_full.CY
            drc = Path(t) / "drc.json"
            drc.write_text(json.dumps({"violations": [{"type": "clearance", "items": [
                {"description": "Track [B] on F.Cu, length 3.0 mm", "pos": {"x": cx + 1.5, "y": cy - 5.0}}]}]}))
            before = self.vias(src)
            self.assertEqual(len(before), 2)
            pcb_fix.ripup_clearance(str(src), str(drc), str(Path(t) / "out.kicad_pcb"))
            self.assertEqual(self.vias(Path(t) / "out.kicad_pcb"), before)

    def test_a_finding_that_names_one_via_removes_only_that_one(self):
        with tempfile.TemporaryDirectory() as t:
            src = self.build(t)
            cx, cy = pcb_full.CX, pcb_full.CY
            drc = Path(t) / "drc.json"
            drc.write_text(json.dumps({"violations": [{"type": "clearance", "items": [
                {"description": "Via [A] on F.Cu - B.Cu", "pos": {"x": cx - 4.0, "y": cy + 2.0}}]}]}))
            pcb_fix.ripup_clearance(str(src), str(drc), str(Path(t) / "out.kicad_pcb"))
            self.assertEqual(self.vias(Path(t) / "out.kicad_pcb"), [(round(cx + 4.0, 3), round(cy + 2.0, 3))])


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class LastPassTail(unittest.TestCase):
    """Plan 11 S5: a short tail beyond a bend (a signal-net track with a free end, under 0.5 mm) is removed by the last pass, but
    only when no connection is lost: the unconnected count must not rise, even when the total of the findings stays equal."""

    @staticmethod
    def build(tmp, tail_mm):
        b = pcbnew.BOARD()
        net = pcbnew.NETINFO_ITEM(b, "CC2")
        b.Add(net)
        cx, cy = pcb_full.CX, pcb_full.CY
        for ref, x in (("L", cx - 4.0), ("R", cx + 4.0)):
            f = pcbnew.FOOTPRINT(b)
            f.SetReference(ref)
            f.SetPosition(pcb_full.vec(x, cy))
            p = pcbnew.PAD(f)
            p.SetNumber("1")
            p.SetShape(pcbnew.PAD_SHAPE_RECT)
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.F_Cu)
            p.SetLayerSet(ls)
            p.SetSize(pcb_full.vec(1.0, 1.0))
            p.SetPosition(pcb_full.vec(x, cy))
            p.SetNet(net)
            f.Add(p)
            b.Add(f)
        for x0, y0, x1, y1 in ((cx - 4.0, cy, cx, cy), (cx, cy, cx + 4.0, cy), (cx, cy, cx, cy + tail_mm)):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcb_full.vec(x0, y0))
            t.SetEnd(pcb_full.vec(x1, y1))
            t.SetWidth(pcb_full.mm(0.15))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(net)
            b.Add(t)
        gnd = pcbnew.NETINFO_ITEM(b, "GND")
        b.Add(gnd)
        v = pcbnew.PCB_VIA(b)                    # a via of another net 0.25 mm beyond the free end: prune_stubs treats any via within
        v.SetPosition(pcb_full.vec(cx + 0.2, cy + tail_mm + 0.15))     # 0.3 mm of an end as holding it, so the tail survives it
        v.SetWidth(pcb_full.mm(0.6))
        v.SetDrill(pcb_full.mm(0.3))
        v.SetNet(gnd)
        b.Add(v)
        pcbnew.SaveBoard(str(Path(tmp) / "stitched.kicad_pcb"), b)
        (Path(tmp) / pcb_rules.PLACEMENT_JSON).write_text(json.dumps({"tab_r": None}))
        dang = {"violations": [{"type": "track_dangling", "severity": "warning", "items": [
            {"description": "Track [CC2] on F.Cu, length %.4f mm" % tail_mm, "pos": {"x": cx, "y": cy + tail_mm}}]}],
            "unconnected_items": []}
        (Path(tmp) / "drc_stitched.json").write_text(json.dumps(dang))

    @staticmethod
    def hooks(tmp, after):
        def aux(name):
            for ext in ("kicad_pro", "kicad_dru", "kicad_sch", "placement.json"):
                (Path(tmp) / ("%s.%s" % (name, ext))).write_text("x")

        def drc(board, out):
            Path(out).write_text(json.dumps(after))
        return aux, drc

    @staticmethod
    def tracks(path):
        b = pcbnew.LoadBoard(str(path))
        tr = b.Tracks()
        return len([tr[i] for i in range(tr.size()) if tr[i].GetClass() != "PCB_VIA"])

    def test_a_tail_under_0_5_mm_is_removed_when_nothing_gets_lost(self):
        with tempfile.TemporaryDirectory() as t:
            self.build(t, 0.295)
            aux, drc = self.hooks(t, {"violations": [], "unconnected_items": []})
            self.assertEqual(pcb_fix.last_pass(t, "stitched", aux, drc), "fixp")
            self.assertEqual(self.tracks(Path(t) / "fixp.kicad_pcb"), 2)

    def test_a_removal_that_costs_a_connection_is_refused_even_when_the_total_stays_equal(self):
        with tempfile.TemporaryDirectory() as t:
            self.build(t, 0.295)
            after = {"violations": [], "unconnected_items": [{"description": "Missing connection", "items": []}]}
            aux, drc = self.hooks(t, after)
            self.assertEqual(pcb_fix.last_pass(t, "stitched", aux, drc), "stitched")      # one dangling for one unconnected

    def test_a_long_dangling_track_is_left_alone(self):
        with tempfile.TemporaryDirectory() as t:
            self.build(t, 0.6)
            aux, drc = self.hooks(t, {"violations": [], "unconnected_items": []})
            self.assertEqual(pcb_fix.last_pass(t, "stitched", aux, drc), "stitched")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class EndsIntoVias(unittest.TestCase):
    """Plan 11 S6: a track end inside the copper of a via of its own net (KiCad counts it as connected) is moved onto the via
    centre, so that the board's own convention holds (an end sits within 0.05 mm of its via). Nothing else moves."""

    @staticmethod
    def board(end_dx, end_dy, via_net="A", track_net="A", with_pad=False):
        b = pcbnew.BOARD()
        nets = {n: pcbnew.NETINFO_ITEM(b, n) for n in ("A", "B")}
        for n in nets.values():
            b.Add(n)
        cx, cy = pcb_full.CX, pcb_full.CY
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcb_full.vec(cx, cy))
        v.SetWidth(pcb_full.mm(0.6))
        v.SetDrill(pcb_full.mm(0.3))
        v.SetNet(nets[via_net])
        b.Add(v)
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcb_full.vec(cx + 5.0, cy))
        t.SetEnd(pcb_full.vec(cx + end_dx, cy + end_dy))
        t.SetWidth(pcb_full.mm(0.15))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(nets[track_net])
        b.Add(t)
        if with_pad:
            f = pcbnew.FOOTPRINT(b)
            f.SetReference("P")
            p = pcbnew.PAD(f)
            p.SetNumber("1")
            p.SetShape(pcbnew.PAD_SHAPE_RECT)
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.F_Cu)
            p.SetLayerSet(ls)
            p.SetSize(pcb_full.vec(1.0, 1.0))
            p.SetPosition(pcb_full.vec(cx + end_dx, cy + end_dy))
            p.SetNet(nets[track_net])
            f.Add(p)
            b.Add(f)
        return b

    @staticmethod
    def end_of(b):
        tr = b.Tracks()
        t = next(tr[i] for i in range(tr.size()) if tr[i].GetClass() != "PCB_VIA")
        return round(pcbnew.ToMM(t.GetEnd().x) - pcb_full.CX, 3), round(pcbnew.ToMM(t.GetEnd().y) - pcb_full.CY, 3)

    def test_an_end_inside_the_via_copper_moves_onto_the_centre(self):
        b = self.board(0.05, 0.2115)                       # 0.217 mm from the centre, via radius 0.3
        self.assertEqual(pcb_fix.snap_ends_into_vias(b), 1)
        self.assertEqual(self.end_of(b), (0.0, 0.0))

    def test_an_end_outside_the_via_copper_stays(self):
        b = self.board(0.0, 0.45)
        self.assertEqual(pcb_fix.snap_ends_into_vias(b), 0)
        self.assertEqual(self.end_of(b), (0.0, 0.45))

    def test_an_end_exactly_on_the_centre_is_not_counted(self):
        self.assertEqual(pcb_fix.snap_ends_into_vias(self.board(0.0, 0.0)), 0)

    def test_a_via_of_another_net_does_not_pull_the_end(self):
        b = self.board(0.05, 0.2115, via_net="B")
        self.assertEqual(pcb_fix.snap_ends_into_vias(b), 0)

    def test_an_end_that_sits_on_a_pad_of_its_net_stays(self):
        b = self.board(0.05, 0.2115, with_pad=True)
        self.assertEqual(pcb_fix.snap_ends_into_vias(b), 0)
        self.assertAlmostEqual(self.end_of(b)[0], 0.05, places=3)
        self.assertAlmostEqual(self.end_of(b)[1], 0.2115, places=2)

    @staticmethod
    def folder(tmp, dx, dy):
        b = EndsIntoVias.board(dx, dy)
        pcbnew.SaveBoard(str(Path(tmp) / "stitched.kicad_pcb"), b)
        (Path(tmp) / pcb_rules.PLACEMENT_JSON).write_text(json.dumps({"tab_r": None}))
        (Path(tmp) / "drc_stitched.json").write_text(json.dumps({"violations": [], "unconnected_items": []}))

    def test_the_cleanup_step_writes_a_new_board_when_an_end_moves_and_nothing_gets_worse(self):
        with tempfile.TemporaryDirectory() as t:
            self.folder(t, 0.05, 0.2115)
            aux, drc = LastPassTail.hooks(t, {"violations": [], "unconnected_items": []})
            self.assertEqual(pcb_fix.centre_ends(t, "stitched", aux, drc), "fixv")
            self.assertEqual(self.end_of(pcbnew.LoadBoard(str(Path(t) / "fixv.kicad_pcb"))), (0.0, 0.0))

    def test_the_cleanup_step_keeps_the_board_when_the_findings_rise(self):
        with tempfile.TemporaryDirectory() as t:
            self.folder(t, 0.05, 0.2115)
            worse = {"violations": [{"type": "clearance", "items": []}], "unconnected_items": []}
            aux, drc = LastPassTail.hooks(t, worse)
            self.assertEqual(pcb_fix.centre_ends(t, "stitched", aux, drc), "stitched")

    def test_the_cleanup_step_does_nothing_without_a_loose_end(self):
        with tempfile.TemporaryDirectory() as t:
            self.folder(t, 0.0, 0.0)
            aux, drc = LastPassTail.hooks(t, {"violations": [], "unconnected_items": []})
            self.assertEqual(pcb_fix.centre_ends(t, "stitched", aux, drc), "stitched")
            self.assertFalse((Path(t) / "fixv.kicad_pcb").exists())
