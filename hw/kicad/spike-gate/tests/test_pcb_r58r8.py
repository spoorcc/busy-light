# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: a one-iteration `pcb_full.build` of the `r58r8` netlist reads the new tables.

Not a placement result (one annealing iteration, no routing): it shows that the generator takes the 133-part netlist, resolves the
21 placement rules and puts the new parts on the board. The measured rules, DRC and the finished board are S5 (plan 11).
The build runs in its own process under P1_PROFILE=r58r8, so the test runs under any profile.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402
from test_pcb_full_r58 import run_build  # noqa: E402

try:
    import pcbnew  # noqa: E402
except ImportError:
    pcbnew = None

pytestmark = pytest.mark.r58r8


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class BuildR58R8(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = cls.tmp.name + "/p1"
        res = run_build(netlist_path("r58r8"), out, {"P1_PROFILE": "r58r8", "P1": "1"})
        if res.returncode:
            raise RuntimeError("r58r8 build failed:\n" + res.stderr[-3000:])
        cls.board = pcbnew.LoadBoard(out + "/busy_light_spike.kicad_pcb")
        cls.fps = {f.GetReference(): f for f in cls.board.GetFootprints()}
        cls.info = json.loads(Path(out, "busy_light_spike.placement.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_stamp_names_the_profile_and_21_rules_resolve(self):
        self.assertEqual(self.info["profile"], "r58r8")
        self.assertEqual(self.info["rules_resolved"], 21)

    def test_the_board_holds_the_133_netlist_parts_and_no_gate_part(self):
        refs = {r for r in self.fps if not r.startswith("FID")}
        self.assertEqual(len(refs), 133)
        for gone in ("U3", "U4", "U14", "U15", "R_ILIM2", "R_ILIM3", "C24", "C25"):
            self.assertNotIn(gone, refs)
        for new in ("R28", "C55", "C56", "C59", "TP8", "TP9", "TP10", "TP11", "TP12"):
            self.assertIn(new, refs)

    def test_no_3v3_pad_comes_closer_than_3_mm_to_the_antenna_strip(self):
        """Plan 11 C2: the placer's band exclusion. The copper check `strip` on the placed (not routed) board: every +3V3 pad,
        top and bottom (TP2 included), keeps 3.0 mm from the strip. Measured by pcb_layout_check.py under r58r8."""
        import subprocess
        out = Path(self.tmp.name) / "p1"
        js = Path(self.tmp.name) / "layout.json"
        env = {**__import__("os").environ, "P1_PROFILE": "r58r8"}
        subprocess.run([sys.executable, str(HERE.parent / "src" / "pcb_layout_check.py"),
                        str(out / "busy_light_spike.kicad_pcb"), "--json", str(js)],
                       capture_output=True, text=True, check=False, env=env)
        strip = next(r for r in json.loads(js.read_text())["copper"] if r["name"] == "strip")
        self.assertIs(strip["met"], True, strip)
        self.assertGreaterEqual(strip["measured"], 3.0)

    def test_test_points_tp1_to_tp12_meet_the_checks_that_do_not_need_the_finisher(self):
        """Net, layer, pad size and exclusion from BOM and CPL of TP1 to TP12 (plan 11 C6). The label (pcb_finish) and the
        spacing (the placer, five spacing rules) are checked on the finished board at S5 (acceptance j)."""
        import pcb_testpoints
        exp = pcb_testpoints.expected_nets(netlist_path("r58r8"))
        self.assertEqual(len(exp), 12)
        self.assertEqual(pcb_testpoints.check(self.board, exp, min_spacing=0.0, require_label=False), [])

    def test_r22_is_the_four_pad_kelvin_footprint_on_the_four_nets(self):
        fp = self.fps["R22"]
        self.assertEqual(fp.GetFPID().GetLibItemName(), "R_1206_Kelvin")
        nets = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}
        self.assertEqual(nets, {"1": "VBUS", "2": "VBUS_IC", "3": "/VBUS_KS", "4": "/VBUS_IC_KS"})

    def test_the_new_test_points_sit_on_the_bottom_layer(self):
        for ref in ("TP8", "TP9", "TP10", "TP11", "TP12"):
            self.assertEqual(self.fps[ref].GetLayer(), pcbnew.B_Cu, ref)


if __name__ == "__main__":
    unittest.main()
