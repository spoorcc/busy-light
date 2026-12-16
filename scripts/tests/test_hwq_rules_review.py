# SPDX-License-Identifier: Apache-2.0
"""Rules SQ-20, the SQ-10 extension and RQ-08 to RQ-14 (RV-037): each finds its fault."""

import tempfile
import unittest
from pathlib import Path

from hwq import pcb, rules_pcb, rules_sch, sch
from hwq.thresholds import DEFAULT
from hwq_fixtures import PcbBuilder, SchBuilder, make_policy, write


def on_board(rule: str, b: PcbBuilder, **policy: object) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        board = pcb.load(write(Path(tmp) / "t.kicad_pcb", b.text()))
        found = rules_pcb.RULES[rule](board, make_policy(Path(tmp), **policy), DEFAULT)
    return [f.where for f in found]


def on_sheet(rule: str, b: SchBuilder) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        s = sch.load(write(Path(tmp) / "t.kicad_sch", b.text()))
        found = rules_sch.RULES[rule](s, sch.Nets(s), make_policy(Path(tmp)), DEFAULT)
    return [f.where for f in found]


class DrawingTests(unittest.TestCase):
    def test_sq20_inverted_ground_and_vertical_label(self) -> None:
        b = SchBuilder()
        b.symbol("power:GND", "#PWR001", "GND", 10, 10, rot=180)
        b.parts.append('(label "ILIM" (at 20 20 90) (effects (font (size 1.27 1.27))))')
        self.assertEqual(on_sheet("SQ-20", b), ["#PWR001", "ILIM"])

    def test_sq20_upright_passes(self) -> None:
        b = SchBuilder()
        b.symbol("power:GND", "#PWR001", "GND", 10, 10)
        b.symbol("power:+5V", "#PWR002", "+5V", 30, 10)
        b.label("ILIM", 20, 20)
        self.assertEqual(on_sheet("SQ-20", b), [])

    def test_sq10_open_debug_pin_fails(self) -> None:
        b = SchBuilder()
        b.symbol("MCU:Module", "U9", "M", 50, 50)
        self.assertEqual(on_sheet("SQ-10", b), ["U9.GPIO20", "U9.GPIO21"])

    def test_sq10_debug_pins_on_test_points_pass(self) -> None:
        b = SchBuilder()
        b.symbol("MCU:Module", "U9", "M", 50, 50)
        for ref, pin, net, x in (("TP1", "3", "RXD", 10), ("TP2", "4", "TXD", 20)):
            b.tie("U9", pin, net)
            b.symbol("Device:R", ref, "TP", x, 10)
            b.tie(ref, "1", net)
        self.assertEqual(on_sheet("SQ-10", b), [])


class WidthAndPairTests(unittest.TestCase):
    def line(self, width: float, length: float) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        b.footprint("R2", length, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (length, 0), width=width)
        return b

    def test_rq08_long_minimum_width_track_fails(self) -> None:
        self.assertEqual(on_board("RQ-08", self.line(0.15, 8)), ["A@0.000,0.000"])

    def test_rq08_preferred_width_and_short_neck_pass(self) -> None:
        self.assertEqual(on_board("RQ-08", self.line(0.2, 8)), [])
        self.assertEqual(on_board("RQ-08", self.line(0.15, 0.8)), [])

    def pair(self, gap: float) -> PcbBuilder:
        b = PcbBuilder()
        b.segment("DP", (0, 0), (20, 0), width=0.2)
        b.segment("DN", (0, 0.2 + gap), (20, 0.2 + gap), width=0.2)
        return b

    def test_rq09_uncoupled_pair_fails_and_coupled_passes(self) -> None:
        pairs = [{"p": ["DP"], "n": ["DN"]}]
        self.assertEqual(len(on_board("RQ-09", self.pair(1.0), diff_pairs=pairs)), 1)
        self.assertEqual(on_board("RQ-09", self.pair(0.2), diff_pairs=pairs), [])


class DecouplingTests(unittest.TestCase):
    def board(self, caps: list[tuple[str, str, float]]) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("U1", 0, 0, [("5", 0, 0, "+3V3")])
        for ref, value, x in caps:
            b.footprint(ref, x, 0, [("1", 0, 0, "+3V3"), ("2", 0, 1, "GND")], value=value)
        return b

    def test_rq10_no_capacitor_in_reach_fails(self) -> None:
        self.assertEqual(on_board("RQ-10", self.board([("C1", "100n", 5.8)])), ["U1/+3V3"])

    def test_rq10_bulk_nearer_than_small_fails(self) -> None:
        b = self.board([("C1", "10u 10V X5R", 3.4), ("C2", "100n", 3.6)])
        self.assertEqual(on_board("RQ-10", b), ["U1/+3V3"])

    def test_rq10_small_nearest_passes(self) -> None:
        b = self.board([("C1", "100n", 2.0), ("C2", "10u", 3.6)])
        self.assertEqual(on_board("RQ-10", b), [])

    def test_rq10_dnp_capacitor_does_not_count(self) -> None:
        self.assertEqual(on_board("RQ-10", self.board([("C1", "DNP spare", 2.0)])), ["U1/+3V3"])


class ShapeTests(unittest.TestCase):
    def test_rq11_open_pass_through_pad_fails(self) -> None:
        pads: list[tuple[str, float, float, str]] = [
            ("1", 0, 0, "DP"),
            ("10", 0, 1, ""),
            ("2", 1, 0, "DN"),
            ("9", 1, 1, ""),
        ]
        b = PcbBuilder()
        b.footprint("U16", 0, 0, pads)
        self.assertEqual(on_board("RQ-11", b, protection_refs=["U16"]), ["U16.1", "U16.2"])

    def test_rq11_both_pads_on_the_line_pass(self) -> None:
        pads: list[tuple[str, float, float, str]] = [
            ("1", 0, 0, "DP"),
            ("10", 0, 1, "DP"),
            ("2", 1, 0, "DN"),
            ("9", 1, 1, "DN"),
        ]
        b = PcbBuilder()
        b.footprint("U16", 0, 0, pads)
        self.assertEqual(on_board("RQ-11", b, protection_refs=["U16"]), [])

    def fork(self, branch_end: tuple[float, float]) -> PcbBuilder:
        b = PcbBuilder()
        b.segment("A", (0, 0), (5, 0))
        b.segment("A", (5, 0), (10, 0))
        b.segment("A", (5, 0), branch_end)
        return b

    def test_rq12_acute_fork_fails_and_right_angle_passes(self) -> None:
        self.assertEqual(on_board("RQ-12", self.fork((7, 2))), ["A@5.000,0.000"])
        self.assertEqual(on_board("RQ-12", self.fork((5, 2))), [])

    def test_rq13_detour_between_neighbour_pads_fails_on_a_multi_pad_net(self) -> None:
        b = PcbBuilder()
        for ref, x in (("R1", 0), ("R2", 2), ("R3", 8)):
            b.footprint(ref, x, 0, [("1", 0, 0, "A")])
        for a, c in (((0, 0), (0, 2)), ((0, 2), (2, 2)), ((2, 2), (2, 0)), ((2, 0), (8, 0))):
            b.segment("A", a, c)
        self.assertEqual(on_board("RQ-13", b), ["A:R1.1-R2.1"])

    def test_rq14_smd_on_the_bottom_fails_but_a_test_point_passes(self) -> None:
        b = PcbBuilder()
        b.footprint("C4", 0, 0, [("1", 0, 0, "+5V")], back=True)
        b.footprint("TP1", 5, 0, [("1", 0, 0, "+5V")], back=True)
        self.assertEqual(on_board("RQ-14", b), ["C4"])


if __name__ == "__main__":
    unittest.main()
