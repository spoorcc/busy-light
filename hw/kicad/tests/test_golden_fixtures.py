# SPDX-License-Identifier: Apache-2.0
"""golden_fixtures.py (plan 22 S0 item 10): netlist graph and fixed parts, read without pcbnew.

Run: cd hw/kicad && python3 -m pytest tests/test_golden_fixtures.py
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import golden_fixtures as gf  # noqa: E402

NETLIST = """(export (version "E")
  (components (comp (ref "R1")) (comp (ref "C1")))
  (nets
    (net (code "1") (name "/VBUS") (class "Default")
      (node (ref "R1") (pin "2") (pintype "passive"))
      (node (ref "C1") (pin "1") (pintype "passive")))
    (net (code "2") (name "GND") (class "Default")
      (node (ref "C1") (pin "2") (pintype "passive")))))
"""


def board_text(refs=gf.FIXED_REFS, skip=()):
    fps = []
    for i, ref in enumerate(r for r in refs if r not in skip):
        layer = "B.Cu" if ref == "SW1" else "F.Cu"
        fps.append(
            f'(footprint "Lib:FP" (layer "{layer}") (at {i}.5 {2 * i} {90 if ref == "U9" else 0})'
            f' (property "Reference" "{ref}" (at 0 0 0) (layer "F.SilkS")))'
        )
    fps.append('(footprint "Lib:FP" (layer "F.Cu") (at 9 9) (property "Reference" "R7" (at 0 0 0) (layer "F.SilkS")))')
    edges = (
        '(gr_arc (start 40 69.25) (mid 10.75 40.75) (end 38.5 10.78) (stroke (width 0.1) (type default))'
        ' (layer "Edge.Cuts") (uuid "a"))'
        '(gr_line (start 0 0) (end 1 1) (stroke (width 0.1) (type default)) (layer "F.SilkS") (uuid "b"))'
    )
    return f'(kicad_pcb (version 20241229) {" ".join(fps)} {edges})'


class NetgraphTests(unittest.TestCase):
    def test_nets_pins_sorted_and_slash_stripped(self):
        g = gf.netgraph(NETLIST)
        self.assertEqual(g, {"GND": ["C1.2"], "VBUS": ["C1.1", "R1.2"]})

    def test_netlist_without_nets_is_refused(self):
        with self.assertRaises(ValueError):
            gf.netgraph('(export (version "E"))')


class FixedTests(unittest.TestCase):
    def test_poses_and_edge_cuts(self):
        f = gf.fixed(board_text())
        self.assertEqual(set(f["footprints"]), set(gf.FIXED_REFS))
        self.assertEqual(f["footprints"]["U9"]["rot"], 90.0)
        self.assertEqual(f["footprints"]["SW1"]["side"], "B")
        self.assertNotIn("R7", f["footprints"])
        self.assertEqual(f["edge_cuts"], [{"kind": "gr_arc", "start": [40.0, 69.25], "mid": [10.75, 40.75], "end": [38.5, 10.78]}])

    def test_missing_fixed_part_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "n.net").write_text(NETLIST, encoding="utf-8")
            (t / "b.kicad_pcb").write_text(board_text(skip=("D7",)), encoding="utf-8")
            self.assertEqual(gf.main([str(t / "n.net"), str(t / "b.kicad_pcb"), str(t / "out")]), 2)

    def test_round_trip_writes_both_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "full").mkdir()
            (t / "full" / "kicad.net").write_text(NETLIST, encoding="utf-8")
            (t / "b.kicad_pcb").write_text(board_text(), encoding="utf-8")
            self.assertEqual(gf.main([str(t / "full"), str(t / "b.kicad_pcb"), str(t / "out"), "--tag", "x"]), 0)
            self.assertEqual(json.loads((t / "out" / "x-netgraph.json").read_text())["VBUS"], ["C1.1", "R1.2"])
            self.assertIn("D36", json.loads((t / "out" / "x-fixed.json").read_text())["footprints"])


class CommittedFixtureTests(unittest.TestCase):
    """The S0 fixtures exist and hold what the later tests read (plan 22 S0 item 10)."""

    def test_committed_fixtures(self):
        data = HERE / "data"
        graph = json.loads((data / "golden-22-s0-netgraph.json").read_text(encoding="utf-8"))
        fix = json.loads((data / "golden-22-s0-fixed.json").read_text(encoding="utf-8"))
        self.assertIn("CC_OUT1_N", graph)
        self.assertIn("R28.2", graph["CC_OUT1_N"])
        self.assertEqual(set(fix["footprints"]), set(gf.FIXED_REFS))
        self.assertGreaterEqual(len(fix["edge_cuts"]), 1)


if __name__ == "__main__":
    unittest.main()
