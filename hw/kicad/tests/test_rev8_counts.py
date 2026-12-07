# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: the counts of the stored `r58r8` netlist (red until S2 regenerates `full-r58r8.net`).

Targets (plan 11 Draft 5, arithmetic in its section "Arithmetic of the Draft 5 counts"; the generator wins on a
recount, then this file and the plan change together): 133 parts, 70 named nets, 118 assembled references.
Assembled = parts minus test points (TP*), fiducials (FID*), J1 (through-hole) and the two DNP spares C4 and C32.
The stored `r58` netlist keeps 144 parts and 78 named nets (test_layout_full_r58.py).
"""
import re
import sys
import unittest
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402

pytestmark = pytest.mark.r58r8

GATE_PARTS = ("U3", "U4", "U14", "U15", "DZ14", "DZ15", "R_SU14", "R_SU15", "R_ILIM2", "R_ILIM3", "R2", "R3", "R4", "R5",
              "R18", "R19", "R14", "R15", "C24", "C25")
NEW_PARTS = ("R28", "C55", "C56", "C59", "TP8", "TP9", "TP10", "TP11", "TP12")
GONE_NETS = ("ILIM_STEP2_EN", "ILIM_STEP3_EN", "SEL_STEP2_GPIO", "SEL_STEP3_GPIO", "VDD_U14", "VDD_U15")
NEW_NETS = ("/VBUS_KS", "/VBUS_IC_KS")


def _read(profile):
    text = netlist_path(profile).read_text()
    refs = re.findall(r'\(comp \(ref "([^"]+)"\)', text) or re.findall(r'\(comp\s*\(ref\s+"?([^")\s]+)"?\)', text)
    named = {n for n in re.findall(r'\(name "([^"]*)"\)', text[text.index("(nets"):]) if not n.startswith("unconnected-")}
    return refs, named


class Rev8Counts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs, cls.named = _read("r58r8")

    def test_part_count(self):
        self.assertEqual(len(self.refs), 133)

    def test_named_net_count(self):
        self.assertEqual(len(self.named), 70)

    def test_assembled_references(self):
        assembled = [r for r in self.refs if not r.startswith(("TP", "FID")) and r not in ("J1", "C4", "C32")]
        self.assertEqual(len(assembled), 118)

    def test_the_twenty_gate_parts_are_gone_and_the_new_ones_exist(self):
        self.assertEqual(sorted(set(GATE_PARTS) & set(self.refs)), [])
        self.assertEqual(sorted(set(NEW_PARTS) - set(self.refs)), [])

    def test_gate_nets_are_gone_and_the_kelvin_nets_exist(self):
        self.assertEqual(sorted(set(GONE_NETS) & self.named), [])
        self.assertEqual(sorted(set(NEW_NETS) - self.named), [])

    def test_the_stored_r58_netlist_is_unchanged(self):
        refs, named = _read("r58")
        self.assertEqual((len(refs), len(named)), (144, 78))


if __name__ == "__main__":
    unittest.main()
