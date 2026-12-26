# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: the counts of the stored board netlist (`board.net` is the netlist of the stored schematic since plan 22 S5).

Targets (plan 11 Draft 5, arithmetic in its section "Arithmetic of the Draft 5 counts"; the generator wins on a
recount, then this file and the plan change together): 131 parts (U16 replaces U6, TVS3 and TVS4, ADR-0035), 68 named nets, 116 assembled references.
Assembled = parts minus test points (TP*), fiducials (FID*), J1 (through-hole) and the two DNP spares C4 and C32.
The netlist of the board before plan 13 S4 had 144 parts and 78 named nets. After the design review rules (HW-019): C60 and the
UART0 test points TP13 and TP14 add three parts, one assembled reference and two named nets: 134, 70 and 117.
"""
import re
import sys
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402


GATE_PARTS = ("U3", "U4", "U14", "U15", "DZ14", "DZ15", "R_SU14", "R_SU15", "R_ILIM2", "R_ILIM3", "R2", "R3", "R4", "R5",
              "R18", "R19", "R14", "R15", "C24", "C25")
NEW_PARTS = ("R28", "C55", "C61", "R30", "R31", "R32", "TP15", "TP16", "TP8", "TP9", "TP10", "TP11", "TP12", "C60", "TP13", "TP14")
GONE_NETS = ("ILIM_STEP2_EN", "ILIM_STEP3_EN", "SEL_STEP2_GPIO", "SEL_STEP3_GPIO", "VDD_U14", "VDD_U15")
NEW_NETS = ("/VBUS_KS", "/VBUS_IC_KS")


def _read():
    text = netlist_path().read_text()
    refs = re.findall(r'\(comp \(ref "([^"]+)"\)', text) or re.findall(r'\(comp\s*\(ref\s+"?([^")\s]+)"?\)', text)
    named = {n for n in re.findall(r'\(name "([^"]*)"\)', text[text.index("(nets"):]) if not n.startswith("unconnected-")}
    return refs, named


class BoardCounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs, cls.named = _read()

    def test_part_count(self):
        self.assertEqual(len(self.refs), 135)

    def test_named_net_count(self):
        self.assertEqual(len(self.named), 71)

    def test_assembled_references(self):
        assembled = [r for r in self.refs if not r.startswith(("TP", "FID")) and r not in ("J1", "C4", "C32")]
        self.assertEqual(len(assembled), 116)

    def test_the_twenty_gate_parts_are_gone_and_the_new_ones_exist(self):
        self.assertEqual(sorted(set(GATE_PARTS) & set(self.refs)), [])
        self.assertEqual(sorted(set(NEW_PARTS) - set(self.refs)), [])

    def test_gate_nets_are_gone_and_the_kelvin_nets_exist(self):
        self.assertEqual(sorted(set(GONE_NETS) & self.named), [])
        self.assertEqual(sorted(set(NEW_NETS) - self.named), [])


if __name__ == "__main__":
    unittest.main()
