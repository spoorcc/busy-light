# SPDX-License-Identifier: Apache-2.0
"""The stored P1 sheet passes the legibility rule SQ-06 (HW-019 Draft; plan 12).

SQ-06 (text overlap, text height, symbol bodies, wires through bodies) is the only schematic
rule of the gate that the revision 8 sheet passes in full: it was fixed by script on 2026-12-07
after a render showed about 170 overlapping word pairs. A change of the generator or of a
library symbol that brings text back on top of other text fails here.
"""

import unittest
from pathlib import Path

from hwq import rules_sch, sch
from hwq.policy import load_policy
from hwq.thresholds import DEFAULT

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "hw" / "kicad" / "spike-gate" / "board-p1" / "busy_light_spike.kicad_sch"
POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light-p1.json"


class StoredSheetLegibility(unittest.TestCase):
    def test_the_stored_sheet_has_no_sq06_finding(self) -> None:
        s = sch.load(SHEET)
        findings = rules_sch.sq06_legibility(s, sch.Nets(s), load_policy(POLICY), DEFAULT)
        self.assertEqual([(f.where, f.message) for f in findings], [])


if __name__ == "__main__":
    unittest.main()
