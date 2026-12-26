# SPDX-License-Identifier: Apache-2.0
"""Draft rules of plan 34 (RQ-15 to RQ-17, SQ-21 to SQ-23): a good and a bad input for each."""

import json
import math
import tempfile
import unittest
from pathlib import Path
from typing import Any

from hwq import draft_rules as dr
from hwq import pcb
from hwq_fixtures import PcbBuilder, SchBuilder, write

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scripts" / "hwq" / "policy" / "lumnal-draft.json"


def policy(**over: Any) -> dict[str, Any]:
    return {**dr.load_draft_policy(POLICY), **over}


def on_board(rule: str, b: PcbBuilder) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = write(Path(tmp) / "t.kicad_pcb", b.text())
        return [f.where for f in dr.check_board(path, policy())[rule]]


def on_sheet(rule: str, b: SchBuilder, **over: Any) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = write(Path(tmp) / "t.kicad_sch", b.text())
        return [f.message for f in dr.check_sheet(path, policy(**over))[rule]]


def dot(b: PcbBuilder, x: float, y: float, layer: str = "F.SilkS") -> None:
    b.parts.append(
        f"(gr_circle (center {x} {y}) (end {x + 0.2} {y}) (stroke (width 0) (type solid)) "
        f'(fill yes) (layer "{layer}"))'
    )


def line(b: PcbBuilder, x0: float, y0: float, x1: float, y1: float) -> None:
    b.parts.append(
        f"(gr_line (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.15) (type solid)) "
        '(layer "F.SilkS"))'
    )


class MarkTests(unittest.TestCase):
    def part(self, rot: float = 0) -> PcbBuilder:
        """An IC with pad 1 at the left and pad 2 at the right; the body reaches 1.5 mm."""
        b = PcbBuilder()
        b.footprint("U7", 10, 10, [("1", -1, 0, "A"), ("2", 1, 0, "B")], rot=rot)
        body = (
            "(fp_rect (start -1.5 -0.8) (end 1.5 0.8) (stroke (width 0.1) (type solid)) "
            '(layer "F.Fab"))'
        )
        b.parts[-1] = b.parts[-1][:-1] + body + ")"
        return b

    def test_a_dot_beside_pad_1_passes(self) -> None:
        b = self.part()
        dot(b, 8.1, 10)
        self.assertEqual(on_board("RQ-15", b), [])

    def test_a_line_beside_pad_1_passes(self) -> None:
        b = self.part()
        line(b, 8.2, 9.6, 8.2, 10.4)
        self.assertEqual(on_board("RQ-15", b), [])

    def test_a_turned_part_needs_the_mark_on_the_other_side(self) -> None:
        b = self.part(rot=180)
        dot(b, 11.9, 10)
        self.assertEqual(on_board("RQ-15", b), [])
        b = self.part(rot=180)
        dot(b, 8.1, 10)
        self.assertEqual(on_board("RQ-15", b), ["U7"])

    def test_no_mark_wrong_layer_wrong_pad_hidden_near_a_pad_or_far_fails(self) -> None:
        cases = {
            "none": None,
            "wrong pad": (11.9, 10),
            "under the part": (9.0, 10.6),
            "too near the pad": (8.4, 10),
            "too far": (5.0, 10),
        }
        for name, at in cases.items():
            b = self.part()
            if at:
                dot(b, *at)
            self.assertEqual(on_board("RQ-15", b), ["U7"], name)
        b = self.part()
        dot(b, 8.1, 10, layer="F.Fab")
        self.assertEqual(on_board("RQ-15", b), ["U7"])

    def test_a_pad_on_the_bottom_does_not_hide_a_mark_on_the_top(self) -> None:
        for back, found in ((True, []), (False, ["U7"])):
            b = self.part()
            dot(b, 8.1, 10)
            b.footprint("TP1", 8.1, 10.4, [("1", 0, 0, "D")], back=back)
            self.assertEqual(on_board("RQ-15", b), found, back)

    def test_a_mark_nearer_to_the_neighbour_does_not_count(self) -> None:
        b = self.part()
        b.footprint("D3", 6.9, 10, [("1", 0, 0, "C")])
        dot(b, 7.6, 10)
        self.assertEqual(on_board("RQ-15", b), ["U7"])


class ViaAndProbeTests(unittest.TestCase):
    def test_rq16(self) -> None:
        b = PcbBuilder()
        b.via("A", 1, 1)  # 0.6 mm, hole 0.3 mm
        self.assertEqual(on_board("RQ-16", b), ["A@1.000,1.000"])
        b.parts[-1] = b.parts[-1].replace("(drill 0.3)", "(drill 0.2)")
        self.assertEqual(on_board("RQ-16", b), [])

    def probes(self, ground_x: float) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("TP5", 0, 0, [("1", 0, 0, "CHIP_EN")])
        b.footprint("TP6", 4, 0, [("1", 0, 0, "BOOT")])
        b.footprint("TP16", ground_x, 0, [("1", 0, 0, "GND")])
        return b

    def test_rq17(self) -> None:
        self.assertEqual(on_board("RQ-17", self.probes(9)), [])
        self.assertEqual(on_board("RQ-17", self.probes(13)), ["TP5"])
        b = PcbBuilder()
        b.footprint("TP5", 0, 0, [("1", 0, 0, "CHIP_EN")])
        b.footprint("C1", 1, 0, [("1", 0, 0, "GND")])  # not a test pad
        self.assertEqual(on_board("RQ-17", b), ["TP5", "TP6"])


OD = [{"ref": "U5", "pin": "3", "name": "RESET"}]
EN = {"ref": "U5", "pin": "1", "supply": "VBUS_IC", "min_ohm": 270000}


class SheetTests(unittest.TestCase):
    def series(self, value: str | None) -> SchBuilder:
        """U5.3 (output) to GPIO1 of U9, through a resistor of `value` or directly."""
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U5", "X", 50, 50)
        b.symbol("MCU:Module", "U9", "M", 100, 50)
        b.tie("U5", "3", "HOLD_OK")
        b.symbol("Device:R", "R6", "100k", 70, 20)
        b.tie("R6", "1", "+3V3")
        b.tie("R6", "2", "HOLD_OK")
        if value is None:
            b.tie("U9", "1", "HOLD_OK")
        else:
            b.symbol("Device:R", "R31", value, 80, 50)
            b.tie("R31", "1", "HOLD_OK")
            b.tie("R31", "2", "HOLD_IO")
            b.tie("U9", "1", "HOLD_IO")
        return b

    def test_sq21(self) -> None:
        self.assertEqual(on_sheet("SQ-21", self.series("1k"), open_drain=OD), [])
        self.assertEqual(
            on_sheet("SQ-21", self.series(None), open_drain=OD),
            ["processor pin without a series resistor"],
        )
        self.assertEqual(
            on_sheet("SQ-21", self.series("100R"), open_drain=OD), ["R31 is 100R, below 330 ohm"]
        )
        absent = [{"ref": "U5", "pin": "9", "name": "?"}]
        self.assertEqual(
            on_sheet("SQ-21", self.series("1k"), open_drain=absent), ["open-drain pin not found"]
        )

    def test_sq22(self) -> None:
        b = self.series("1k")
        self.assertEqual(on_sheet("SQ-22", b), [])
        b.symbol("Device:R", "R29", "180k", 10, 10)  # by reference
        b.symbol("Device:R", "U40", "74LVC1G04", 20, 10)  # by value
        self.assertEqual(len(on_sheet("SQ-22", b)), 2)

    def enable(self, value: str, supply: str = "VBUS_IC", extra: bool = False) -> SchBuilder:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U5", "X", 50, 50)
        b.symbol("Device:R", "R30", value, 30, 50)
        b.tie("U5", "1", "U7_EN")
        b.tie("R30", "1", supply)
        b.tie("R30", "2", "U7_EN")
        if extra:
            b.symbol("Device:R", "R31", "1M", 20, 20)
            b.tie("R31", "1", "U7_EN")
        return b

    def test_sq23(self) -> None:
        self.assertEqual(on_sheet("SQ-23", self.enable("300k"), enable_pin=EN), [])
        self.assertEqual(
            on_sheet("SQ-23", self.enable("100k"), enable_pin=EN), ["R30 is 100k, below 270k"]
        )
        self.assertEqual(
            on_sheet("SQ-23", self.enable("300k", supply="+5V"), enable_pin=EN),
            ["R30 does not go to VBUS_IC"],
        )
        self.assertEqual(len(on_sheet("SQ-23", self.enable("300k", extra=True), enable_pin=EN)), 1)
        direct = SchBuilder()
        direct.symbol("Regulator:LDO", "U5", "X", 50, 50)
        direct.tie("U5", "1", "VBUS_IC")
        self.assertEqual(
            on_sheet("SQ-23", direct, enable_pin=EN), ["not behind one resistor: nothing"]
        )

    def test_values(self) -> None:
        self.assertEqual(dr.ohms("300k"), 300e3)
        self.assertEqual(dr.ohms("61.9k 0.1%"), 61.9e3)
        self.assertEqual(dr.ohms("220R"), 220.0)
        self.assertIsNone(dr.ohms("DNP"))


class PolicyAndExitTests(unittest.TestCase):
    def test_an_empty_list_or_an_unknown_key_is_refused(self) -> None:
        changes: tuple[dict[str, Any], ...] = ({"open_drain": []}, {"surprise": 1})
        for change in changes:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "p.json"
                p.write_text(json.dumps({**policy(), **change}), encoding="utf-8")
                self.assertRaises(dr.DraftPolicyError, dr.load_draft_policy, p)

    def test_the_run_reports_only_until_blocking_is_set(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            b = PcbBuilder()
            b.via("A", 1, 1)
            path = write(Path(tmp) / "t.kicad_pcb", b.text())
            args = ["--policy", str(POLICY), "--pcb", str(path)]
            self.assertEqual(dr.main(args), 0)
            self.assertEqual(dr.main([*args, "--blocking"]), 1)
            self.assertEqual(dr.main(["--policy", str(POLICY), "--pcb", tmp + "/none"]), 2)

    def test_the_pad_box_follows_the_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            b = PcbBuilder()
            b.footprint("U7", 10, 10, [("1", -1, 0, "A")], rot=30)
            board = pcb.load(write(Path(tmp) / "t.kicad_pcb", b.text()))
        f = board.footprints[0]
        x, y = dr._local(f, f.pads[0].x, f.pads[0].y)
        self.assertTrue(math.isclose(x, -1, abs_tol=1e-9) and math.isclose(y, 0, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
