# SPDX-License-Identifier: Apache-2.0
"""The schematic that `layout_full.py` generates passes the schematic rules of the quality gate (plan 22 S2a).

The gate (scripts/hwq/gate.py, group sch) runs on the generated sheet with the approved policy. The stored schematic
is unchanged until S5; this test is about what the generator produces. One test per rule so that a step of S2a turns
exactly one `expectedFailure` into a pass; the decorator is removed in the commit that fixes the rule.
SQ-08 (two single-channel TVS on the CC lines) turned into a pass in S2b (ESD array U16, ADR-0035). SQ-09 passed once the
owner-approved policy listed U16 in `protection_refs` (gate G2, D72).

Run: cd hw/kicad && python3 -m pytest tests/test_sq_generated.py
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(ROOT / "scripts"))
import layout_full  # noqa: E402
import part_pins  # noqa: E402
from hwq import gate  # noqa: E402
from sheet_build import build_sheet  # noqa: E402

POLICY = ROOT / "scripts" / "hwq" / "policy" / "lumnal.json"
# Plan 34: the output of the new U7 is pad 1; the approved policy names pad 6 of the old part. Until the owner approves
# the new hash of the policy (HW-019), this test reads a copy with the new pad. Nothing else of the copy is different.
OLD_SOURCE = {"net": "+5V", "ref": "U7", "pin": "6"}
NETLIST = HERE / "data" / "board-generated.net"


class GeneratedSheet(unittest.TestCase):
    report: dict

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls._tmp.name)
        sch, _intent = build_sheet(tmp)   # its own process: a build mutates layout_full.PLACE
        policy = json.loads(POLICY.read_text(encoding="utf-8"))
        policy["rail_sources"] = [{**s, "pin": part_pins.U7_OUT} if s == OLD_SOURCE else s for s in policy["rail_sources"]]
        (tmp / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
        out = tmp / "gate.json"
        with redirect_stdout(io.StringIO()):
            gate.main(["--policy", str(tmp / "policy.json"), "--sch", str(sch), "--netlist", str(NETLIST),
                       "--only", "sch", "--root", str(ROOT), "--out", str(out)])  # fmt: skip
        cls.report = json.loads(out.read_text(encoding="utf-8"))
        cls.sch = sch

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def rule(self, name):
        res = self.report["rules"][name]
        self.assertEqual(res["status"], "PASS", f"{name}: {[f['message'] for f in res['findings']][:3]}")

    def test_drawn_function_texts_are_horizontal_or_upright_whatever_the_symbol_turn(self):
        """How KiCad draws a field of a turned symbol (seen on the render, plan 22 S2a): for a turn of 90 or 270 degrees
        the orientation is turned, so the stored angle is the negative turn; for 0 and 180 the stored angle is kept
        (an angle of 180 would draw the text upside down, R_ILIM1 did). For 180 KiCad also flips left and right
        justification, so the text of such a part is centred. The entries marked "v" stand upright."""
        import part_functions
        from hwq import sch

        model = sch.load(self.sch)
        upright = {ref for ref, spec in layout_full.FUNCTION_TEXT.items() if len(spec) > 3}
        for sym in model.symbols:
            field = sym.fields.get("Function")
            if field is None or field.hidden:
                continue
            self.assertIn(sym.ref, part_functions.VISIBLE)
            vertical = sym.ref in upright
            with self.subTest(ref=sym.ref):
                if sym.rot in (90, 270):
                    self.assertEqual((field.angle + sym.rot) % 360, 90 if vertical else 0)
                else:
                    self.assertEqual(field.angle, 90 if vertical else 0)
                if sym.rot == 180:
                    self.assertEqual(field.justify, "", "left and right are flipped by KiCad for a 180 degree turn")

    def test_only_visible_parts_have_a_drawn_function_text(self):
        import part_functions
        from hwq import sch

        model = sch.load(self.sch)
        drawn = {s.ref for s in model.symbols if "Function" in s.fields and not s.fields["Function"].hidden}
        self.assertEqual(drawn, set(part_functions.VISIBLE))

    # ---- plan 22 S2a item 5 (SQ-05): the block frames
    def test_the_frames_hold_exactly_the_five_blocks_of_the_sheet(self):
        """Five frames (the plan lists ten blocks; blocks that interleave on the sheet share a frame): the power input
        chain (USB-C input, CC detection, supply supervision), the power rails (current limit, test points, 3.3 V
        regulator, Kelvin shunt, supply-pin protection), the processor with button and LED drive, and the LED ring in
        two halves. Every part is in one frame; no frame has more than 40."""
        from hwq import sch
        import led_cells

        model = sch.load(self.sch)
        parts = [s for s in model.symbols if not s.is_power]
        ring = [(c.led, c.cap) for c in led_cells.chain_order()]      # the rows of the sheet follow the chain
        half = lambda cells: {r for pair in cells for r in pair}  # noqa: E731
        expected = [
            {"J1", "TVS1", "R24", "R25", "U16", "U1", "R21", "R1", "TP9",
             "U5", "R26", "R27", "R6", "C33", "C34", "C1"},
            {"U7", "C2", "C3", "R_ILIM1", "R8", "TP7", "TP1", "TP2", "TP3", "TP8", "TP10", "U8", "C5", "C6", "R22",
             "TP11", "TP12", "R_SU1", "C26", "C61", "R30", "TP15", "TP16"},
            {"U9", "R23", "R28", "R31", "R32", "R9", "C7", "TP5", "TP6", "R16", "R17", "C55", "R12", "SW1", "TVS2", "U11",
             "R11", "TP4", "R10", "C60", "TP13", "TP14"},
            half(ring[:18]),
            half(ring[18:]) | {"C4", "C32"},
        ]  # fmt: skip
        self.assertEqual(sum(len(e) for e in expected), len(parts))
        found = [{s.ref for s in parts if fr.contains(s.x, s.y)} for fr in model.frames]
        self.assertEqual(sorted(map(sorted, found)), sorted(map(sorted, expected)))
        self.assertLessEqual(max(len(f) for f in found), 40)

    def test_the_frames_do_not_overlap_and_stay_inside_the_sheet_border(self):
        from hwq import sch

        frames = sch.load(self.sch).frames
        self.assertEqual(len(frames), 5)
        for i, a in enumerate(frames):
            self.assertGreaterEqual(a.x0, 12.0)
            self.assertGreaterEqual(a.y0, 13.5)   # the zone strip of the sheet border ends at 13.5 mm
            self.assertLessEqual(a.x1, 580.0)
            self.assertLessEqual(a.y1, 406.0)
            for b in frames[i + 1 :]:
                apart = a.x1 < b.x0 or b.x1 < a.x0 or a.y1 < b.y0 or b.y1 < a.y0
                self.assertTrue(apart, f"frames {a} and {b} overlap")

    def test_sq00_the_net_model_equals_the_generated_netlist(self):
        self.rule("SQ-00")

    def test_sq01_every_part_has_a_function(self):
        self.rule("SQ-01")

    def test_sq02_power_names_are_visible(self):
        self.rule("SQ-02")

    def test_sq03_sources_are_power_out_without_a_flag(self):
        self.rule("SQ-03")

    def test_sq04_nets_with_three_pins_are_named(self):
        self.rule("SQ-04")

    def test_sq05_every_part_is_in_one_block_frame(self):
        self.rule("SQ-05")

    def test_sq06_text_is_legible(self):
        self.rule("SQ-06")

    def test_sq07_one_pull_per_node_and_rail_without_a_waiver(self):
        self.rule("SQ-07")
        self.assertEqual(self.report["rules"]["SQ-07"]["waived"], [])   # ADR-0043: R1 and R28 pull two nets, DEV-011 has no use

    def test_sq08_one_esd_array_per_connector(self):  # S2b, ADR-0035
        self.rule("SQ-08")

    def test_sq09_protection_parts_are_exposed(self):  # G2 policy (D72): `protection_refs` names U16
        self.rule("SQ-09")

    def test_sq10_pin_policy(self):
        self.rule("SQ-10")

    def test_sq19_every_bom_part_has_mpn_and_manufacturer(self):
        self.rule("SQ-19")


if __name__ == "__main__":
    unittest.main()
