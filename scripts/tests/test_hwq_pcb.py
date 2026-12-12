# SPDX-License-Identifier: Apache-2.0
"""Tests of the board reader of the quality gate (plan 12, S1)."""

import math
import tempfile
import unittest
from pathlib import Path

from hwq import pcb
from hwq.sexpr import UnsupportedConstructError
from hwq_fixtures import PcbBuilder, board_text, write

ROOT = Path(__file__).resolve().parents[2]
STORED_PCB = ROOT / "hw" / "kicad" / "board" / "busy_light.kicad_pcb"


def _load(b: PcbBuilder) -> pcb.Board:
    with tempfile.TemporaryDirectory() as tmp:
        return pcb.load(write(Path(tmp) / "t.kicad_pcb", b.text()))


def _near_segment(s: pcb.Segment, x: float, y: float, tol: float) -> bool:
    dx, dy = s.bx - s.ax, s.by - s.ay
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(x - s.ax, y - s.ay) <= tol
    t = max(0.0, min(1.0, ((x - s.ax) * dx + (y - s.ay) * dy) / length2))
    return math.hypot(x - (s.ax + t * dx), y - (s.ay + t * dy)) <= tol


def dangling_ends(board: pcb.Board) -> list[tuple[str, str, float, float]]:
    """Track ends that touch no pad, no via and no other segment of the same net and layer."""
    pads = board.pads_by_net()
    out = []
    for i, s in enumerate(board.segments):
        for x, y in ((s.ax, s.ay), (s.bx, s.by)):
            on_pad = any(
                math.hypot(p.x - x, p.y - y) <= max(p.w, p.h) / 2 + 0.01
                and (s.layer in p.layers or "*.Cu" in p.layers)
                for p in pads.get(s.net, [])
            )
            on_via = any(math.hypot(v.x - x, v.y - y) <= 0.05 for v in board.vias if v.net == s.net)
            on_seg = any(
                j != i and o.net == s.net and o.layer == s.layer and _near_segment(o, x, y, 0.01)
                for j, o in enumerate(board.segments)
            )
            if not (on_pad or on_via or on_seg):
                out.append((s.net, s.layer, round(x, 3), round(y, 3)))
    return out


class LoaderTests(unittest.TestCase):
    def test_segments_vias_and_layers(self) -> None:
        b = PcbBuilder()
        b.segment("A", (0, 0), (3, 4), width=0.3)
        b.via("A", 3, 4)
        board = _load(b)
        self.assertEqual(board.copper_layers, ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"])
        s = board.segments[0]
        self.assertAlmostEqual(s.length, 5.0)
        self.assertEqual((s.width, s.layer, s.net), (0.3, "F.Cu", "A"))
        self.assertEqual(len(board.vias), 1)

    def test_leading_slash_of_the_net_name_is_dropped(self) -> None:
        b = PcbBuilder()
        b.segment("/USB_DP", (0, 0), (1, 0))
        self.assertEqual(_load(b).segments[0].net, "USB_DP")

    def test_pad_position_of_a_rotated_footprint(self) -> None:
        # footprint at (10, 10) rotated 90 degrees: a pad at local (1, 0) is at (10, 9)
        b = PcbBuilder()
        b.footprint("R1", 10, 10, [("1", 1.0, 0.0, "A")], rot=90)
        p = _load(b).footprints[0].pads[0]
        self.assertAlmostEqual(p.x, 10.0, places=9)
        self.assertAlmostEqual(p.y, 9.0, places=9)

    def test_silk_texts_board_and_footprint_user_texts(self) -> None:
        # plan 22 S1 item 2: gr_text, gr_text_box and footprint user texts on silkscreen layers
        b = PcbBuilder()
        b.footprint(
            "R1", 0, 0, [("1", 0, 0, "A")], user_texts=(("${REFERENCE}", "F.SilkS"), ("x", "F.Fab"))
        )
        b.parts += [
            board_text("C3", layer="F.SilkS"),
            board_text("U9", kind="gr_text_box"),
            board_text("note", layer="F.Fab"),
        ]
        got = sorted((t.text, t.layer, t.owner_ref) for t in _load(b).silk_texts)
        self.assertEqual(
            got,
            [("${REFERENCE}", "F.SilkS", "R1"), ("C3", "F.SilkS", None), ("U9", "B.SilkS", None)],
        )

    def test_through_hole_pad_is_marked(self) -> None:
        b = PcbBuilder()
        b.footprint("J1", 0, 0, [("1", 0, 0, "A")], through=True)
        self.assertTrue(_load(b).footprints[0].pads[0].through)

    def test_a_newer_or_older_version_is_refused(self) -> None:
        for v in (20221018, 20260207, 20270101):
            with self.assertRaises(pcb.UnsupportedVersionError):
                _load(PcbBuilder(version=v))

    def test_arc_tracks_are_refused(self) -> None:
        b = PcbBuilder()
        b.parts.append('(arc (start 0 0) (mid 1 1) (end 2 0) (width 0.2) (layer "F.Cu") (net "A"))')
        with self.assertRaises(UnsupportedConstructError):
            _load(b)

    def test_through_hole_pad_wildcard_expands_to_every_copper_layer(self) -> None:
        b = PcbBuilder()
        b.footprint("J1", 0, 0, [("1", 0, 0, "A")], through=True)
        self.assertEqual(
            _load(b).footprints[0].pads[0].layers, ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
        )

    def test_smd_pad_keeps_its_own_layer(self) -> None:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        self.assertEqual(_load(b).footprints[0].pads[0].layers, ("F.Cu",))


class DanglingTests(unittest.TestCase):
    def test_dangling_end_is_detected(self) -> None:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (5, 0))  # the end at (5, 0) touches nothing
        self.assertEqual(dangling_ends(_load(b)), [("A", "F.Cu", 5.0, 0.0)])

    def test_connected_ends_are_not_dangling(self) -> None:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        b.footprint("R2", 5, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (5, 0))
        self.assertEqual(dangling_ends(_load(b)), [])


class StoredBoardTests(unittest.TestCase):
    def test_no_dangling_track_ends(self) -> None:
        """Pad and via positions agree with the track ends of the stored board (0 dangling)."""
        self.assertTrue(STORED_PCB.is_file(), "stored board is missing")  # a skip would hide it
        board = pcb.load(STORED_PCB)
        # the hand-routed board (plan 22 S5) has about 670 segments; this shows it was read
        self.assertGreater(len(board.segments), 500)
        self.assertEqual(dangling_ends(board), [])


if __name__ == "__main__":
    unittest.main()
