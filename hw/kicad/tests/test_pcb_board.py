# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: a one-iteration `pcb_full.build` of the board netlist reads the new tables.

Not a placement result (one annealing iteration, no routing): it shows that the generator takes the 135-part netlist, resolves the
21 placement rules and puts the new parts on the board. The measured rules, DRC and the finished board are S5 (plan 11).
The build is the shared one-iteration board build of `board_build.build()` (plan 20 S1a), made in its own process.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402
from board_build import build  # noqa: E402

try:
    import pcbnew  # noqa: E402
except ImportError:
    pcbnew = None



@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build()
        cls.board = pcbnew.LoadBoard(str(cls.out / "lumnal.kicad_pcb"))
        cls.fps = {f.GetReference(): f for f in cls.board.GetFootprints()}
        cls.info = json.loads((cls.out / "lumnal.placement.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_stamp_has_no_profile_and_22_rules_resolve(self):
        """Plan 20 S2: pcb_full writes no "profile" and no "p1" key."""
        self.assertNotIn("profile", self.info)
        self.assertNotIn("p1", self.info)
        # the stored netlist has the ESD array U16 since plan 22 S5: 15 layout rules + TVS1, R22 (twice) = 18, plus the two U16
        # rules and the U16 VBUS rule (ADR-0035) = 21; the C59 to U10 rule left with the gate (ADR-0036) = 20; plan 34: C61 and R30 at U7 = 22
        self.assertEqual(self.info["rules_resolved"], 22)

    def test_the_board_holds_the_135_netlist_parts_and_no_gate_part(self):
        refs = {r for r in self.fps if not r.startswith("FID")}
        self.assertEqual(len(refs), 135)
        for gone in ("U3", "U4", "U14", "U15", "R_ILIM2", "R_ILIM3", "C24", "C25", "U10", "C59"):
            self.assertNotIn(gone, refs)
        for new in ("R28", "C55", "TP8", "TP9", "TP10", "TP11", "TP12"):
            self.assertIn(new, refs)

    def test_no_3v3_pad_comes_closer_than_3_mm_to_the_antenna_strip(self):
        """Plan 11 C2: the placer's band exclusion. The copper check `strip` on the placed (not routed) board: every +3V3 pad,
        top and bottom (TP2 included), keeps 3.0 mm from the strip. Measured by pcb_layout_check.py on the board."""
        import subprocess
        out = self.out
        js = Path(self.tmp.name) / "layout.json"
        env = {k: v for k, v in __import__("os").environ.items() if k != "P1_PROFILE"}
        subprocess.run([sys.executable, str(HERE.parent / "gen" / "pcb_layout_check.py"),
                        str(out / "lumnal.kicad_pcb"), "--json", str(js)],
                       capture_output=True, text=True, check=False, env=env)
        strip = next(r for r in json.loads(js.read_text())["copper"] if r["name"] == "strip")
        self.assertIs(strip["met"], True, strip)
        self.assertGreaterEqual(strip["measured"], 3.0)

    def test_test_points_tp1_to_tp16_meet_the_checks_that_do_not_need_the_finisher(self):
        """Net, layer, pad size and exclusion from BOM and CPL of TP1 to TP16 (plan 11 C6; TP13 and TP14 are UART0). The label (pcb_finish) and the
        spacing (the placer, five spacing rules) are checked on the finished board at S5 (acceptance j)."""
        import pcb_testpoints
        exp = pcb_testpoints.expected_nets(netlist_path())
        self.assertEqual(len(exp), 16)
        self.assertEqual(pcb_testpoints.check(self.board, exp, min_spacing=0.0, require_label=False), [])

    def test_r22_is_the_four_pad_kelvin_footprint_on_the_four_nets(self):
        fp = self.fps["R22"]
        self.assertEqual(fp.GetFPID().GetLibItemName(), "R_1206_Kelvin")
        nets = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}
        self.assertEqual(nets, {"1": "VBUS", "2": "VBUS_IC", "3": "/VBUS_KS", "4": "/VBUS_IC_KS"})

    def test_the_new_test_points_sit_on_the_bottom_layer(self):
        for ref in ("TP8", "TP9", "TP10", "TP11", "TP12", "TP13", "TP14"):
            self.assertEqual(self.fps[ref].GetLayer(), pcbnew.B_Cu, ref)


if __name__ == "__main__":
    unittest.main()
