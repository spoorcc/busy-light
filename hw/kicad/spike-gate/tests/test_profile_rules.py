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

    def test_r58r8_lists_are_copies_of_r58_until_s2(self):
        self.assertEqual(pcb_full.layout_rules("r58r8"), pcb_full.layout_rules("r58"))
        self.assertEqual(pcb_full.input_path_rules("r58r8"), pcb_full.input_path_rules("r58"))
        self.assertEqual(pcb_rules.pin_ties("r58r8"), pcb_rules.pin_ties("r58"))
        self.assertEqual(pcb_rules.blocks("r58r8"), pcb_rules.blocks("r58"))

    def test_every_profile_has_a_schematic_sheet_and_r58r8_is_a_copy_until_s2(self):
        self.assertEqual(set(layout_full.SHEET), set(MO.PROFILES))
        self.assertEqual(layout_full.SHEET["r58r8"], layout_full.SHEET["r58"])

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
        self.assertEqual(res.stdout.strip(), "16", res.stderr)


if __name__ == "__main__":
    unittest.main()
