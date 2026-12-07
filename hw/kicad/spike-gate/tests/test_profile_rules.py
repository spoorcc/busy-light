# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S1 (ADR-0028): the placement rule lists are per profile.

`pcb_full.layout_rules(profile)`, `pcb_full.input_path_rules(profile)`, `pcb_rules.pin_ties(profile)`, `pcb_rules.blocks(profile)`
and `pcb_layout_check.all_rules(profile)` take a profile name (None: the active P1_PROFILE). Until S2 the r58r8 lists are copies
of the r58 lists; the test that pins this changes in the S2 change set. Container test (pcb_full imports pcbnew)."""
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

try:
    import pcbnew  # noqa: F401
except ImportError:  # venv python without KiCad
    pcbnew = None

if pcbnew is not None:
    import mech_outline as MO
    import layout_full
    import pcb_full
    import pcb_layout_check
    import pcb_rules


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PerProfileRules(unittest.TestCase):
    def test_profile_names_of_pcb_rules_equal_the_profile_table(self):
        self.assertEqual(set(pcb_rules.PROFILE_NAMES), set(MO.PROFILES))

    def test_none_means_the_active_profile(self):
        active = MO.P1_PROFILE
        self.assertEqual(pcb_full.layout_rules(), pcb_full.layout_rules(active))
        self.assertEqual(pcb_full.input_path_rules(), pcb_full.input_path_rules(active))
        self.assertEqual(pcb_rules.pin_ties(), pcb_rules.pin_ties(active))
        self.assertEqual(pcb_rules.blocks(), pcb_rules.blocks(active))
        self.assertEqual(pcb_layout_check.all_rules(), pcb_layout_check.all_rules(active))

    def test_an_unknown_profile_is_refused_by_every_function(self):
        for call in (pcb_full.layout_rules, pcb_full.input_path_rules, pcb_rules.pin_ties, pcb_rules.blocks,
                     pcb_layout_check.all_rules):
            with self.assertRaises(ValueError, msg=call.__name__) as cm:
                call("r46")
            self.assertIn("r46", str(cm.exception))

    def test_r58_has_16_layout_and_6_input_path_rules(self):
        self.assertEqual((len(pcb_full.layout_rules("r58")), len(pcb_full.input_path_rules("r58"))), (16, 6))
        self.assertEqual(len(pcb_layout_check.all_rules("r58")), 22)

    def test_r58r8_has_15_layout_and_6_input_path_rules(self):
        """Plan 11 S2: 16 - 8 gate rules + 7 new = 15, plus the 6 input-path rules = 21."""
        self.assertEqual((len(pcb_full.layout_rules("r58r8")), len(pcb_full.input_path_rules("r58r8"))), (15, 6))
        self.assertEqual(len(pcb_layout_check.all_rules("r58r8")), 21)

    def test_r58r8_rules_name_no_gate_part_and_the_new_rules_exist(self):
        gate = set(layout_full.GATE_PARTS)
        for a, b, _ in pcb_layout_check.all_rules("r58r8"):
            self.assertNotIn(a, gate)
            self.assertNotIn(b.split(":")[0], gate)
        rules = {(a, b): lim for a, b, lim in pcb_layout_check.all_rules("r58r8")}
        for key, lim in ((("U8", "U9:+3V3"), 8.0), (("C6", "U9:+3V3"), 6.0), (("C55", "U9:+3V3"), 4.0), (("C56", "U2"), 4.0),
                         (("C59", "U10"), 4.0), (("TP11", "R22"), 6.0), (("TP12", "R22"), 6.0), (("U6", "J1:VBUS"), 4.0)):
            self.assertEqual(rules.get(key), lim, key)

    def test_r58_rules_are_not_changed_by_r58r8(self):
        self.assertIn(("U6", "J1:VBUS", 8.0), pcb_full.input_path_rules("r58"))
        self.assertIn(("R3", "U15", 6.0), pcb_full.layout_rules("r58"))

    def test_r58r8_ties_blocks_twins_and_weights(self):
        ties, blocks = pcb_rules.pin_ties("r58r8"), pcb_rules.blocks("r58r8")
        self.assertNotIn("tie:C24-U14", ties)
        self.assertNotIn("tie:C25-U15", ties)
        self.assertEqual(ties["tie:C55-U9"], (("C55", "1"), ("U9", "3"), 4.0))
        self.assertEqual(ties["tie:C56-U2"], (("C56", "1"), ("U2", "5"), 4.0))
        self.assertEqual(ties["tie:C59-U10"], (("C59", "1"), ("U10", "5"), 4.0))
        self.assertIn("tie:C24-U14", pcb_rules.pin_ties("r58"))
        gate = set(layout_full.GATE_PARTS)
        for anchor, member, _ in blocks:
            self.assertNotIn(anchor, gate)
            self.assertNotIn(member, gate)
        self.assertIn(("U1", "R28", 7.0), blocks)
        self.assertEqual(pcb_rules.twins("r58r8"), ())
        self.assertEqual(pcb_rules.twins("r58"), pcb_rules.TWINS)
        self.assertNotIn("/ILIM_STEP2_EN", pcb_rules.net_weight("r58r8"))
        self.assertIn("/ILIM_STEP2_EN", pcb_rules.net_weight("r58"))
        self.assertEqual(pcb_rules.star("r58r8"), {})
        self.assertIn("/ILIM_STEP3_EN", pcb_rules.star("r58"))

    def test_silk_waiver_drops_u4_under_r58r8_only(self):
        self.assertNotIn("U4", pcb_rules.silk_waiver_refs("r58r8"))
        self.assertIn("U4", pcb_rules.silk_waiver_refs("r58"))

    def test_every_profile_has_a_schematic_sheet(self):
        self.assertEqual(set(layout_full.SHEET), set(MO.PROFILES))
        r8, r58 = layout_full.SHEET["r58r8"], layout_full.SHEET["r58"]
        self.assertEqual((r8["paper"], r8["per_row"]), (r58["paper"], r58["per_row"]))  # same A2 sheet, 9 per row
        # 2026-12-07 legibility (r58r8 only, the r58 output stays byte-identical): LED rows 33 mm apart instead of 42 mm
        self.assertEqual(r58["rows"], (190.0, 232.0, 274.0, 316.0))
        self.assertEqual(r8["rows"], (190.0, 223.0, 256.0, 289.0))

    def test_pin_ties_returns_a_copy(self):
        ties = pcb_rules.pin_ties("r58")
        ties.clear()
        self.assertTrue(pcb_rules.pin_ties("r58"))

    def test_the_environment_profile_is_the_default(self):
        env = dict(os.environ, P1_PROFILE="r58r8")
        import subprocess
        code = "import pcb_full; print(len(pcb_full.layout_rules()))"
        res = subprocess.run([sys.executable, "-c", code], env=env, cwd=str(HERE.parent / "src"),
                             capture_output=True, text=True, check=False)
        self.assertEqual(res.stdout.strip(), "15", res.stderr)


if __name__ == "__main__":
    unittest.main()
