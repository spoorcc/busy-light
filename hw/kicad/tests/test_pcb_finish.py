# SPDX-License-Identifier: Apache-2.0
"""Tests for the finishing geometry (pcb_finish.py): silkscreen designators and fiducial spots; the class `OnABoard` needs pcbnew."""
import json
import os
import subprocess
import sys
import tempfile
import math
import unittest

import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import mech_outline  # noqa: E402
import pcb_finish as F  # noqa: E402

try:
    import pcbnew
except ImportError:      # pragma: no cover
    pcbnew = None


class Rects(unittest.TestCase):
    def test_overlap_with_margin(self):
        a = (0.0, 0.0, 2.0, 1.0)                              # x0, y0, x1, y1
        self.assertTrue(F.overlap(a, (1.5, 0.5, 3.0, 2.0), 0.0))
        self.assertFalse(F.overlap(a, (2.1, 0.0, 3.0, 1.0), 0.0))
        self.assertTrue(F.overlap(a, (2.1, 0.0, 3.0, 1.0), 0.2))      # a 0.1 mm gap is inside a 0.2 mm margin

    def test_text_box_grows_with_the_number_of_characters(self):
        w1, h1 = F.text_size("C1", 1.0)
        w2, _ = F.text_size("R_ILIM1", 1.0)
        self.assertGreater(w2, w1)
        self.assertGreaterEqual(h1, 1.0)               # at least the text height (the box KiCad measures is 1.7 mm for 1.0 mm text)

    def test_text_box_is_not_smaller_than_the_box_that_kicad_measures(self):
        """Plan 08 S4: the box estimate was 0.8 per character and the text height (R_SU15 at 1.0 mm: 4.8 x 1.0 against 5.92 x 1.70), so
        two bottom texts (R15 and R_SU15, 4 mm apart) were placed overlapping and the DRC reported silk_overlap after three passes.
        Measured with pcbnew.PCB_TEXT.GetBoundingBox() on 2026-11-29 (thickness 0.15 mm, KiCad 10.0.8): (text, height, width, height)."""
        measured = [("R15", 1.0, 3.15, 1.70), ("R_SU15", 1.0, 5.92, 1.70), ("C35", 1.0, 3.15, 1.70), ("TVS4", 1.0, 3.77, 1.70),
                    ("R_ILIM1", 1.0, 5.87, 1.70), ("lumnal 0000000-dirty", 1.0, 20.25, 1.70)]   # plan 21 S0
        for text, h, w_real, h_real in measured:
            w, hh = F.text_size(text, h)
            self.assertGreaterEqual(w, w_real, text)
            self.assertGreaterEqual(hh, h_real, text)


class Measured(unittest.TestCase):
    """The finisher measures every text with KiCad itself when pcbnew is there (the calibrated estimate is the fallback of the pure tests)."""

    def test_measure_with_pcbnew_gives_the_kicad_text_box(self):
        pcbnew = pytest.importorskip("pcbnew")
        self.assertIsNotNone(pcbnew)
        w, h = F.measure_with_pcbnew("R_SU15", 1.0)
        self.assertAlmostEqual(w, 5.92, delta=0.02)
        self.assertAlmostEqual(h, 1.70, delta=0.02)
        w3, _ = F.measure_with_pcbnew("D14", 1.0)
        self.assertAlmostEqual(w3, 3.15, delta=0.05)                # a three-character ref: about 3.15 mm at 1.0 mm

    def test_text_size_uses_the_measurer_when_one_is_set(self):
        old = F._measure
        try:
            F._measure = lambda s, height: (7.0, 3.0)
            self.assertEqual(F.text_size("X", 1.0), (7.0, 3.0))
        finally:
            F._measure = old
        self.assertNotEqual(F.text_size("X", 1.0), (7.0, 3.0))


class Texts(unittest.TestCase):
    def test_text_goes_beside_the_part_and_avoids_obstacles(self):
        part = (0.0, 0.0, 2.0, 1.0)
        pos = F.place_text("C1", part, obstacles=[], inside=lambda r: True, height=1.0)
        self.assertIsNotNone(pos)
        box = F.text_box("C1", pos, 1.0)
        self.assertFalse(F.overlap(box, part, 0.0))
        blocked = [F.text_box("C1", pos, 1.0)]
        pos2 = F.place_text("C1", part, obstacles=blocked, inside=lambda r: True, height=1.0)
        self.assertNotEqual(pos, pos2)

    def test_no_room_gives_none(self):
        self.assertIsNone(F.place_text("C1", (0, 0, 2, 1), obstacles=[], inside=lambda r: False, height=1.0))

    def test_the_nearest_free_candidate_wins(self):
        part = (0.0, 0.0, 2.0, 1.0)
        pos = F.place_text("C1", part, obstacles=[], inside=lambda r: True, height=1.0)
        d = abs(pos[0] - 1.0) + abs(pos[1] - 0.5)
        self.assertLess(d, 3.0)


class CopperObstacles(unittest.TestCase):
    """Plan 22 S5: tracks and vias are obstacles of a designator text (the hand-routed board had 15 silk_overlap findings in pass 1)."""


class Findings(unittest.TestCase):
    def test_identification_text_takes_the_first_free_place(self):
        pos = F.first_free_box("lumnal ${HW_REV}", 1.0, [(0.0, 0.0, 30.0, 5.0)], lambda r: r[0] >= 0 and r[1] >= 0,
                               (0.0, 0.0, 40.0, 40.0))
        self.assertIsNotNone(pos)
        self.assertFalse(F.overlap(F.text_box("lumnal ${HW_REV}", pos, 1.0), (0.0, 0.0, 30.0, 5.0), F.MARGIN))

    def test_box_points_cover_the_inside_of_a_box(self):
        pts = F.box_points((0.0, 0.0, 2.0, 1.0))
        self.assertIn((1.0, 0.5), pts)                     # a slot through the middle would be found
        self.assertIn((0.0, 0.0), pts)
        self.assertIn((2.0, 1.0), pts)

    def test_refs_named_in_silkscreen_findings(self):
        drc = {"violations": [
            {"type": "silk_overlap", "items": [{"description": "Segment of U9 on F.Silkscreen"}, {"description": "Reference field of C4"}]},
            {"type": "silk_edge_clearance", "items": [{"description": "Arc on Edge.Cuts"}, {"description": "Reference field of D3"}]},
            {"type": "clearance", "items": [{"description": "Reference field of R1"}]}]}
        self.assertEqual(F.refs_in_silk_findings(drc), {"C4", "D3"})

    def test_library_copies_lose_their_silk_graphics_and_keep_the_rest(self):
        """Plan 22 S5: the work copy of CUSTOM.pretty gets the same strip as the board, so board and library stay equal."""
        mod = '''(footprint "X"
\t(layer "F.Cu")
\t(property "Reference" "REF**" (at 0 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
\t(property "Value" "X" (at 0 1) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
\t(fp_line (start -1 -1) (end 1 -1) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
\t(fp_line (start -1 1) (end 1 1) (stroke (width 0.1) (type solid)) (layer "F.Fab"))
\t(pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask" "F.Paste"))
)
'''
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "CUSTOM.pretty"
            d.mkdir()
            (d / "X.kicad_mod").write_text(mod, encoding="utf-8")
            self.assertEqual(F.strip_library_silk(d), 1)
            out = (d / "X.kicad_mod").read_text(encoding="utf-8")
            self.assertNotIn('(fp_line (start -1 -1)', out)
            self.assertIn('(layer "F.Fab")', out)
            self.assertIn('(pad "1"', out)
            self.assertEqual(F.strip_library_silk(d), 0)         # a second run changes nothing

    def test_keep_out_rect_blocks_points_near_it(self):
        self.assertTrue(F.in_rects(1.0, 1.0, [(0.0, 0.0, 2.0, 2.0)], 0.0))
        self.assertTrue(F.in_rects(2.5, 1.0, [(0.0, 0.0, 2.0, 2.0)], 1.0))
        self.assertFalse(F.in_rects(5.0, 1.0, [(0.0, 0.0, 2.0, 2.0)], 1.0))


class LabelOwner(unittest.TestCase):
    """A test point label is within TP_LABEL_MAX_GAP of its own pad and TP_LABEL_LEAD nearer to it than to any other pad (HW-008)."""

    def test_a_label_beside_its_own_pad_belongs_to_it(self):
        self.assertTrue(F.label_belongs((11.5, 9.5, 14.5, 10.5), (10.0, 10.0), [(20.0, 10.0)]))

    def test_a_test_point_label_can_sit_between_the_eight_directions(self):
        """The fixed directions of place_text miss a spot that lies a little above the side of the pad."""
        part = (8.7, 8.7, 11.3, 11.3)
        walls = [(0.0, 10.6, 30.0, 20.0), (0.0, 0.0, 30.0, 8.2), (0.0, 0.0, 8.6, 30.0)]
        any_box = lambda r: True                                                              # noqa: E731
        self.assertIsNone(F.place_text("TP4", part, walls, any_box, 1.0))
        pos = F.place_label("TP4", part, walls, any_box, 1.0)
        self.assertIsNotNone(pos)
        self.assertFalse(any(F.overlap(F.text_box("TP4", pos, 1.0), w, F.MARGIN) for w in walls))

    def test_crowded_test_points_get_their_label_first(self):
        pads = {"TP1": (0.0, 0.0), "TP2": (30.0, 0.0), "TP3": (33.0, 0.0), "TP4": (31.0, 3.0)}
        refs = ["C2", "U9", "D1", "TP1", "TP2", "TP3", "TP4", "C1"]
        order = sorted(refs, key=lambda r: F.label_order(r, {"U9": 100.0, "D1": 3.0, "C1": 2.0, "C2": 200.0}.get(r, 6.0), pads))
        self.assertEqual(order[3:], ["TP1", "U9", "D1", "C2", "C1"])     # silkscreen names (U9, D1) before C2, whose name is on Fab
        self.assertEqual(set(order[:3]), {"TP2", "TP3", "TP4"})
        self.assertLess(F.label_order("J1", 100.0, pads), F.label_order("D1", 3.0, pads))        # LED names last: J1 has one spot only

    def test_a_name_stays_close_to_its_own_part(self):
        own = (10.0, 10.0, 12.0, 11.0)
        self.assertTrue(F.near_part((13.0, 10.0, 15.0, 11.0), own))
        self.assertFalse(F.near_part((14.5, 10.0, 16.5, 11.0), own))

    def test_a_name_that_found_no_spot_is_placed_first_in_the_next_round(self):
        def one_round(order):                       # "b" only fits when it goes before "a"
            return ["b"] if order.index("a") < order.index("b") else []

        self.assertEqual(F.place_in_rounds(["a", "b", "c"], one_round, {"a", "b"}), (["b", "a", "c"], []))
        self.assertEqual(F.place_in_rounds(["a", "c"], lambda order: ["c"], {"a"}), (["a", "c"], ["c"]))   # c is not a name

    def test_a_label_far_from_its_pad_does_not(self):
        self.assertFalse(F.label_belongs((13.5, 9.5, 16.5, 10.5), (10.0, 10.0), []))          # 2.75 mm from the pad edge

    def test_a_label_as_near_to_another_pad_does_not(self):
        self.assertFalse(F.label_belongs((11.5, 9.5, 14.5, 10.5), (10.0, 10.0), [(16.0, 10.0)]))


class NameOwner(unittest.TestCase):
    def test_a_name_nearer_to_another_named_part_does_not_belong(self):
        """The first render of the plan 34 board had "TVS1" directly below R22: near its part, but it read as the name of R22."""
        tvs1, r22 = (50.0, 35.0, 51.5, 38.0), (44.0, 35.0, 48.5, 37.0)
        self.assertTrue(F.near_part((44.5, 37.3, 48.4, 39.1), tvs1))
        self.assertFalse(F.name_belongs((44.5, 37.3, 48.4, 39.1), tvs1, [r22]))
        self.assertTrue(F.name_belongs((49.8, 38.3, 53.6, 40.1), tvs1, [r22]))
        self.assertFalse(F.name_belongs((60.0, 38.3, 64.0, 40.1), tvs1, []))      # too far


class FabReferences(unittest.TestCase):
    """Plan 22 S3 item 7 (DQ-07, D49, D63): key references on the silkscreen, the others on the Fab layer, no bottom map."""

    def test_the_key_references_are_the_parts_a_person_looks_for_when_measuring(self):
        """Owner 2026-12-16: the first and last LED of each arc (D1, D16, D17, D32), the four middle LEDs (D33 to D36), and the parts that are probed."""
        self.assertEqual(F.KEY_REFS, ("J1", "SW1", "U9", *("TP%d" % i for i in range(1, 17)), "TVS2",
                                      "D1", "D16", "D17", "D32", "D33", "D34", "D35", "D36", "U1", "U5", "U7", "U8", "U11", "U16", "TVS1", "R22", "R_ILIM1"))

    def test_text_floors_are_those_of_the_gate(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from hwq import thresholds  # noqa: PLC0415
        self.assertEqual((F.REF_HEIGHT, F.REF_THICKNESS), (thresholds.DEFAULT.floors["min_text_height"], thresholds.DEFAULT.floors["min_text_thickness"]))

    def test_overlapping_pairs_finds_exactly_the_overlapping_boxes(self):
        boxes = {"A": (0.0, 0.0, 2.0, 1.0), "B": (1.5, 0.5, 3.5, 1.5), "C": (10.0, 0.0, 12.0, 1.0)}
        self.assertEqual(F.overlapping_pairs(boxes), [("A", "B")])
        self.assertEqual(F.overlapping_pairs({"A": boxes["A"], "C": boxes["C"]}), [])

    def test_the_bottom_map_is_gone(self):
        self.assertFalse(hasattr(F, "map_spot"))


class Fiducials(unittest.TestCase):
    def test_free_spot_keeps_the_clearance_to_every_item_and_the_edge(self):
        items = [(5.0, 5.0, 1.0)]                              # x, y, radius of copper
        spot = F.free_spot(items, inside=lambda x, y: 0 <= x <= 10 and 0 <= y <= 10, clearance=2.0, step=0.5, far_from=[])
        self.assertIsNotNone(spot)
        self.assertGreaterEqual(((spot[0] - 5) ** 2 + (spot[1] - 5) ** 2) ** 0.5, 3.0)

    def test_second_spot_is_far_from_the_first(self):
        s = F.free_spot([], inside=lambda x, y: 0 <= x <= 20 and 0 <= y <= 20, clearance=1.0, step=1.0, far_from=[(1.0, 1.0)], min_far=10.0)
        self.assertGreaterEqual(((s[0] - 1) ** 2 + (s[1] - 1) ** 2) ** 0.5, 10.0)

    def test_none_when_no_space(self):
        self.assertIsNone(F.free_spot([(5, 5, 20.0)], inside=lambda x, y: 0 <= x <= 10 and 0 <= y <= 10, clearance=1.0, step=1.0, far_from=[]))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class OnABoard(unittest.TestCase):
    """2026-11-20, board p1b13: the designators were placed first and the fiducials after them, avoiding copper only; each
    of three passes left one designator (D4, R14, C26) on FID1 (`silk_over_copper`). The fixture puts a part at the top edge
    near the corner: its designator fits only below it, where the first fiducial goes."""

    def finish(self, width_mm=40.0, expect_rc=0, env=None, extra_refs=(), silk_line=False, covered_tracks=False):
        """Plan 21 S2: the board is 40 mm wide (was 20): the identification text needs the box of identity.RESERVE_STRIP_TEXT
        (20.25 mm plus 1.0 mm margin, 0.5 mm inside the edge); T1 stays at the top-left corner, so FID1 still takes the
        spot below it. Returns the finished board and the process result."""
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "b.kicad_pcb"
            b = pcbnew.BOARD()
            b.SetCopperLayerCount(4)
            edge = pcbnew.PCB_SHAPE(b)
            edge.SetShape(pcbnew.SHAPE_T_RECT)
            edge.SetLayer(pcbnew.Edge_Cuts)
            edge.SetStart(pcbnew.VECTOR2I(0, 0))
            edge.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(width_mm), pcbnew.FromMM(20)))
            edge.SetWidth(pcbnew.FromMM(0.1))
            b.Add(edge)
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference("T1")
            pad = pcbnew.PAD(fp)
            pad.SetNumber("1")
            pad.SetShape(pcbnew.PAD_SHAPE_RECT)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
            fp.Add(pad)
            if silk_line:                                       # a footprint silk line and a Fab line: the first must go
                for lay in (pcbnew.F_SilkS, pcbnew.F_Fab):
                    seg = pcbnew.PCB_SHAPE(fp)
                    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
                    seg.SetLayer(lay)
                    seg.SetStart(pcbnew.VECTOR2I(0, 0))
                    seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), 0))
                    seg.SetWidth(pcbnew.FromMM(0.15))
                    fp.Add(seg)
            b.Add(fp)
            fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(2.95), pcbnew.FromMM(0.6)))   # at the top edge: text only below, on FID1
            if covered_tracks:                                  # a bottom test point between tracks: no spot is clear of copper
                tp = pcbnew.FOOTPRINT(b)
                tp.SetReference("TP1")
                tp.SetLayer(pcbnew.B_Cu)
                dot = pcbnew.PAD(tp)
                dot.SetNumber("1")
                dot.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
                dot.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                ls = pcbnew.LSET()
                ls.AddLayer(pcbnew.B_Cu)
                ls.AddLayer(pcbnew.B_Mask)
                dot.SetLayerSet(ls)
                dot.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.5), pcbnew.FromMM(1.5)))
                tp.Add(dot)
                b.Add(tp)
                tp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(30), pcbnew.FromMM(8)))
                for y in (3.0, 4.0, 5.0, 6.0, 7.0, 9.0, 10.0, 11.0, 12.0, 13.0):
                    tr = pcbnew.PCB_TRACK(b)
                    tr.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(22), pcbnew.FromMM(y)))
                    tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(39), pcbnew.FromMM(y)))
                    tr.SetWidth(pcbnew.FromMM(0.2))
                    tr.SetLayer(pcbnew.B_Cu)
                    b.Add(tr)
            for k, ref in enumerate(extra_refs):                                        # more parts, further right, mid height
                g = pcbnew.FOOTPRINT(b)
                g.SetReference(ref)
                gp = pcbnew.PAD(g)
                gp.SetNumber("1")
                gp.SetShape(pcbnew.PAD_SHAPE_RECT)
                gp.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                gp.SetLayerSet(pcbnew.PAD.SMDMask())
                gp.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
                g.Add(gp)
                b.Add(g)
                g.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(12.0 + 8.0 * k), pcbnew.FromMM(10.0)))
            pcbnew.SaveBoard(str(path), b)
            (path.parent / "lumnal.placement.json").write_text(json.dumps({"tab_r": None}))
            res = subprocess.run([sys.executable, str(Path(F.__file__)), str(path)], capture_output=True, text=True, check=False,
                                 env={**os.environ, **(env or {})})
            self.assertEqual(res.returncode, expect_rc, res.stdout[-500:] + res.stderr[-500:])
            return pcbnew.LoadBoard(str(path)), res

    @staticmethod
    def bottom_texts(b):
        return [d.GetText() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS]

    def test_a_label_may_cross_covered_copper(self):
        """Owner 2026-12-16: silkscreen may run over copper under solder mask, only exposed pads are excluded (JLCPCB)."""
        board, _ = self.finish(covered_tracks=True)
        ref = board.FindFootprintByReference("TP1").Reference()
        self.assertTrue(ref.IsVisible())
        self.assertEqual(ref.GetLayer(), pcbnew.B_SilkS)

    def test_the_board_text_and_title_block_are_the_identity(self):
        """Plan 21 S2 (HW-024): one text lumnal ${HW_REV}, mirrored, 1.0 mm; the title block of identity.py.
        BOARD_ID no longer changes the text."""
        b, _ = self.finish(env={"BOARD_ID": "lumnal other"})
        ident = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetText() == "lumnal ${HW_REV}"]
        self.assertEqual(len(ident), 1)
        self.assertEqual(ident[0].GetLayer(), pcbnew.B_SilkS)
        self.assertTrue(ident[0].IsMirrored())
        self.assertAlmostEqual(pcbnew.ToMM(ident[0].GetTextHeight()), 1.0)
        tb = b.GetTitleBlock()
        self.assertEqual((tb.GetTitle(), tb.GetRevision(), tb.GetCompany()), ("lumnal", "${HW_REV}", "lumnal"))
        self.assertNotIn("lumnal other", self.bottom_texts(b))

    def test_a_designator_does_not_move_the_board_text(self):
        """The board must carry its identification; a designator may be left out. So the board text takes its place first: it is at
        the same place with the label of TP1 and without it (a label beside TP1 would otherwise take the first free spot)."""
        def run(args_extra, t):
            path = Path(t) / "b.kicad_pcb"
            b = pcbnew.BOARD()
            edge = pcbnew.PCB_SHAPE(b)
            edge.SetShape(pcbnew.SHAPE_T_RECT)
            edge.SetLayer(pcbnew.Edge_Cuts)
            edge.SetStart(pcbnew.VECTOR2I(0, 0))
            edge.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(40), pcbnew.FromMM(20)))
            edge.SetWidth(pcbnew.FromMM(0.1))
            b.Add(edge)
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference("TP1")
            pad = pcbnew.PAD(fp)
            pad.SetNumber("1")
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.5), pcbnew.FromMM(1.5)))
            fp.Add(pad)
            b.Add(fp)
            fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(12.0), pcbnew.FromMM(5.5)))
            fp.Flip(fp.GetPosition(), False)
            pcbnew.SaveBoard(str(path), b)
            res = subprocess.run([sys.executable, str(Path(F.__file__)), str(path), *args_extra], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stdout[-500:] + res.stderr[-500:])
            board = pcbnew.LoadBoard(str(path))
            at = [d.GetPosition() for d in board.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetText() == "lumnal ${HW_REV}"]
            return (at[0].x, at[0].y), board.FindFootprintByReference("TP1").Reference().IsVisible()

        with tempfile.TemporaryDirectory() as t:
            skip = Path(t) / "drc.json"
            skip.write_text(json.dumps({"violations": [{"type": "silk_overlap", "items": [{"description": "Reference field of TP1"}]}]}))
            with_label, visible = run((), t)
            without_label, hidden = run((str(skip),), t)
        self.assertTrue(visible)
        self.assertFalse(hidden)
        self.assertEqual(with_label, without_label)

    def test_no_room_for_the_board_text_exits_1_without_a_shorter_text(self):
        """Plan 21 S2: on the 20 mm board the reserved box does not fit; no fallback to a smaller or shorter text."""
        b, res = self.finish(width_mm=20.0, expect_rc=1)
        self.assertIn("NO ROOM", res.stdout)
        self.assertFalse([t for t in self.bottom_texts(b) if "light" in t or "$" in t])

    def test_references_are_1_mm_on_the_fab_layer_and_the_key_ones_on_the_silkscreen(self):
        """T1 is not a key reference: its text is on F.Fab at 1.0/0.15 mm; a part named TP1 is: its text is on F.SilkS. No bottom map:
        the only board-level silk text on the bottom is the identification."""
        b, res = self.finish(extra_refs=("TP1",))
        by = {f.GetReference(): f.Reference() for f in b.GetFootprints() if not f.GetReference().startswith("FID")}
        self.assertEqual(by["T1"].GetLayer(), pcbnew.F_Fab)
        self.assertEqual(by["TP1"].GetLayer(), pcbnew.F_SilkS)
        for t in by.values():
            self.assertAlmostEqual(pcbnew.ToMM(t.GetTextHeight()), 1.0)
            self.assertAlmostEqual(pcbnew.ToMM(t.GetTextThickness()), 0.15)
            self.assertTrue(t.IsVisible())
        self.assertEqual(self.bottom_texts(b), ["lumnal ${HW_REV}"])
        self.assertIn("fab reference overlaps: 0", res.stdout)
        self.assertNotIn("bottom map", res.stdout)

    def test_footprints_carry_no_silk_graphics_but_keep_their_fab_graphics(self):
        """Plan 22 S5 (owner: no silk in footprints): the strict silk clearance names footprint silk lines on routed tracks and vias,
        and a footprint cannot be trimmed per board without a lib_footprint_mismatch. The finishing pass takes every silk graphic off."""
        b, res = self.finish(silk_line=True)
        t1 = next(f for f in b.GetFootprints() if f.GetReference() == "T1")
        layers = [g.GetLayer() for g in t1.GraphicalItems()]
        self.assertNotIn(pcbnew.F_SilkS, layers)
        self.assertIn(pcbnew.F_Fab, layers)
        self.assertIn("footprint silk graphics removed: 1", res.stdout)

    def test_a_footprint_of_a_system_library_keeps_its_silk(self):
        """Plan 22 S5: only the footprints of the project's CUSTOM.pretty are stripped; SW1 comes from the system library, whose copy keeps
        its silk, and a stripped board footprint would be a lib_footprint_mismatch."""
        b = pcbnew.BOARD()
        for name in ("MINE", "SYSTEM"):
            fp = pcbnew.FOOTPRINT(b)
            fp.SetFPID(pcbnew.LIB_ID("CUSTOM", name))
            seg = pcbnew.PCB_SHAPE(fp)
            seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
            seg.SetLayer(pcbnew.F_SilkS)
            fp.Add(seg)
            b.Add(fp)
        n, kept = F.strip_footprint_silk(b, {"MINE"})
        self.assertEqual(n, 1)
        left = {str(f.GetFPID().GetLibItemName()): len(list(f.GraphicalItems())) for f in b.GetFootprints()}
        self.assertEqual(left, {"MINE": 0, "SYSTEM": 1})
        self.assertTrue(kept)

    def test_no_designator_on_a_fiducial(self):
        b, _ = self.finish()
        fids = [f for f in b.GetFootprints() if f.GetReference().startswith("FID")]
        texts = [f.Reference() for f in b.GetFootprints() if not f.GetReference().startswith("FID") and f.Reference().IsVisible()]
        self.assertTrue(fids)
        self.assertTrue(texts)                                   # T1 got a silkscreen designator
        for t in texts:
            for f in fids:
                if f.IsFlipped() != (t.GetLayer() == pcbnew.B_SilkS):
                    continue
                self.assertFalse(t.GetBoundingBox().Intersects(f.GetBoundingBox()), (t.GetText(), f.GetReference()))


if __name__ == "__main__":
    unittest.main()
