# SPDX-License-Identifier: Apache-2.0
"""S2a changes no part and no connection (plan 22 S2a item 6); S2b changes only the ESD parts (plan 22 S2b item 4).

The connectivity of the generated sheet (the net model of scripts/hwq, which equals KiCad's netlist: canary item (f))
is compared with the golden graph of the S0 board (`data/golden-22-s0-netgraph.json`). The partition of pins into nets
must be equal to the golden graph after one stated change: the parts U6, TVS3 and TVS4 are replaced by the array U16
(ADR-0035). The allow list is written below, not read from the generator: the old parts and their pins go, the two raw data
nets merge with the USB nets, the array pins join D+ (pin 1), D- (pin 2), CC1 (pin 4), CC2 (pin 5) and GND (pins 3 and 8).
Only the net that SQ-04 names `CHIP_EN` may change its name besides the merged nets.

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
RENAMES = {"Net-(U9-EN)": "CHIP_EN"}
OLD_PARTS = ("U6", "TVS3", "TVS4")           # S2b: replaced by U16 (ADR-0035)
RAW_MERGES = {"Net-(J1-D+-PadA6)": "USB_DP", "Net-(J1-D--PadA7)": "USB_DN"}   # no separate raw nets: the array is in the line
NC_PADS = ("6", "7", "9", "10")
ARRAY_PINS = {"USB_DP": ("U16.1",), "USB_DN": ("U16.2",), "CC1": ("U16.4",), "CC2": ("U16.5",), "GND": ("U16.3", "U16.8")}


def s2b_expected(golden):
    """The golden S0 graph with the S2b change applied (net name -> pin list), written from the allow list above."""
    out = {}
    for name, pins in golden.items():
        kept = [p for p in pins if p.split(".")[0] not in OLD_PARTS]
        out.setdefault(RAW_MERGES.get(name, name), []).extend(kept)
    for name, new in ARRAY_PINS.items():
        out[name].extend(new)
    for pad in NC_PADS:                      # pins that are not connected inside the part: one-pin nets, as other NC pins of the board
        out[f"unconnected-(U16-Pad{pad})"] = [f"U16.{pad}"]
    return out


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
        cls.s0 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        cls.golden = s2b_expected(cls.s0)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_the_connectivity_equals_the_s0_board_with_the_esd_array_change(self):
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
        self.assertEqual(len(self.s0), 87)
        for old in (*RENAMES, *RAW_MERGES):
            self.assertIn(old, self.s0)

    def test_the_expected_graph_loses_only_the_old_parts_and_two_nets(self):
        self.assertEqual(len(self.golden), 87 - 2 + 4)   # two merged nets, four one-pin nets of the array
        old = {p for pins in self.s0.values() for p in pins if p.split(".")[0] in OLD_PARTS}
        self.assertEqual(len(old), 6 + 2 + 2)        # U6 has six pins, TVS3 and TVS4 two each
        self.assertFalse({p for pins in self.golden.values() for p in pins} & old)

    def test_the_array_is_not_one_net_away(self):
        """Each array pin of the allow list is on the net it is named for, in the generated sheet."""
        by_pin = {p: n for pins, n in self.model.items() for p in pins}
        for name, pins in ARRAY_PINS.items():
            for p in pins:
                self.assertEqual(by_pin[p], name, p)


if __name__ == "__main__":
    unittest.main()
