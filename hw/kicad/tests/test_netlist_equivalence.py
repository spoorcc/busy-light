# SPDX-License-Identifier: Apache-2.0
"""S2a changes no part and no connection (plan 22 S2a item 6).

The connectivity of the generated sheet (the net model of scripts/hwq, which equals KiCad's netlist: canary item (f))
is compared with the golden graph of the S0 board (`data/golden-22-s0-netgraph.json`). The partition of pins into nets
must be equal. Only the three nets that SQ-04 names may change their name. S2b has its own allow list.

Run: cd hw/kicad && python3 -m pytest tests/test_netlist_equivalence.py
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(ROOT / "scripts"))
from hwq import sch as hwq_sch  # noqa: E402
from sheet_build import build_sheet  # noqa: E402

GOLDEN = HERE / "data" / "golden-22-s0-netgraph.json"
# golden net name -> the name the generator gives it after S2a item 4 (SQ-04)
RENAMES = {
    "Net-(J1-D+-PadA6)": "USB_DP_RAW",
    "Net-(J1-D--PadA7)": "USB_DN_RAW",
    "Net-(U9-EN)": "CHIP_EN",
}


def model_nets(sch_path):
    """frozenset of "ref.pin" (no power symbols or flags) -> net name (None when the sheet names none)."""
    s = hwq_sch.load(Path(sch_path))
    n = hwq_sch.Nets(s)
    out = {}
    for nid in n.nets():
        pins = frozenset(f"{m.ref}.{m.pin}" for m in n.members(nid) if not m.ref.startswith("#"))
        out[pins] = n.name_of(nid)
    return out


def compare(model, golden, renames):
    """Differences between the model partition and the golden graph; empty when equal up to `renames`."""
    gold = {frozenset(pins): name for name, pins in golden.items()}
    out = []
    for pins in sorted(set(model) - set(gold), key=sorted):
        out.append(f"only in the generated sheet: {sorted(pins)}")
    for pins in sorted(set(gold) - set(model), key=sorted):
        out.append(f"only in the golden graph: {gold[pins]} {sorted(pins)}")
    for pins in set(model) & set(gold):
        have, want = model[pins], gold[pins]
        if have is not None and have != want and renames.get(want) != have:
            out.append(f"net {want} is now called {have}")
    return out


class Equivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        sch, _intent = build_sheet(cls._tmp.name)   # its own process: a build mutates layout_full.PLACE
        cls.model = model_nets(sch)
        cls.golden = json.loads(GOLDEN.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_the_connectivity_equals_the_s0_board_up_to_the_three_renames(self):
        self.assertEqual(compare(self.model, self.golden, RENAMES), [])

    def test_the_check_sees_a_changed_connection(self):
        altered = dict(self.model)
        pins = next(p for p in altered if len(p) > 2)
        name = altered.pop(pins)
        altered[frozenset(sorted(pins)[1:])] = name  # one pin less on that net
        self.assertTrue(compare(altered, self.golden, RENAMES))

    def test_the_check_sees_an_unlisted_rename(self):
        altered = dict(self.model)
        pins = next(p for p, n in altered.items() if n == "VBUS")
        altered[pins] = "VBUS_X"
        self.assertEqual(compare(altered, self.golden, RENAMES), ["net VBUS is now called VBUS_X"])

    def test_the_golden_graph_is_the_s0_board(self):
        self.assertEqual(len(self.golden), 87)
        for old in RENAMES:
            self.assertIn(old, self.golden)


if __name__ == "__main__":
    unittest.main()
