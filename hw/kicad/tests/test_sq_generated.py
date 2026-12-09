# SPDX-License-Identifier: Apache-2.0
"""The schematic that `layout_full.py` generates passes the schematic rules of the quality gate (plan 22 S2a).

The gate (scripts/hwq/gate.py, group sch) runs on the generated sheet with the approved policy. The stored schematic
is unchanged until S5; this test is about what the generator produces. One test per rule so that a step of S2a turns
exactly one `expectedFailure` into a pass; the decorator is removed in the commit that fixes the rule.
SQ-08 (two single-channel TVS on the CC lines) stays open until S2b (ESD part, ADR-0035).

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
from hwq import gate  # noqa: E402
from sheet_build import build_sheet  # noqa: E402

POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light.json"
NETLIST = HERE / "data" / "board-generated.net"


class GeneratedSheet(unittest.TestCase):
    report: dict

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls._tmp.name)
        sch, _intent = build_sheet(tmp)   # its own process: a build mutates layout_full.PLACE
        out = tmp / "gate.json"
        with redirect_stdout(io.StringIO()):
            gate.main(["--policy", str(POLICY), "--sch", str(sch), "--netlist", str(NETLIST),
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
        """A symbol turned by 90, 180 or 270 degrees stores the field angle relative to itself. The text must come out
        horizontal (or upright for the entries marked "v"): KiCad draws a text that ends up upside down with its
        justification flipped, so it would stand where the placement did not put it (R_ILIM1 is turned by 180)."""
        import part_functions
        from hwq import sch

        model = sch.load(self.sch)
        upright = {ref for ref, spec in layout_full.FUNCTION_TEXT.items() if len(spec) > 3}
        for sym in model.symbols:
            field = sym.fields.get("Function")
            if field is None or field.hidden:
                continue
            self.assertIn(sym.ref, part_functions.VISIBLE)
            expected = 90 if sym.ref in upright else 0
            with self.subTest(ref=sym.ref):
                self.assertEqual((field.angle + sym.rot) % 360, expected)

    def test_only_visible_parts_have_a_drawn_function_text(self):
        import part_functions
        from hwq import sch

        model = sch.load(self.sch)
        drawn = {s.ref for s in model.symbols if "Function" in s.fields and not s.fields["Function"].hidden}
        self.assertEqual(drawn, set(part_functions.VISIBLE))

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

    @unittest.expectedFailure
    def test_sq05_every_part_is_in_one_block_frame(self):
        self.rule("SQ-05")

    def test_sq06_text_is_legible(self):
        self.rule("SQ-06")

    def test_sq07_one_pull_per_node_and_rail_with_the_approved_waiver(self):
        self.rule("SQ-07")
        self.assertEqual(len(self.report["rules"]["SQ-07"]["waived"]), 1)

    @unittest.expectedFailure
    def test_sq08_one_esd_array_per_connector(self):  # S2b
        self.rule("SQ-08")

    def test_sq09_protection_parts_are_exposed(self):
        self.rule("SQ-09")

    def test_sq10_pin_policy(self):
        self.rule("SQ-10")

    def test_sq19_every_bom_part_has_mpn_and_manufacturer(self):
        self.rule("SQ-19")


if __name__ == "__main__":
    unittest.main()
