# SPDX-License-Identifier: Apache-2.0
"""The pad table of U7 (`gen/part_pins.py`) equals the evidence file of the datasheet, and the drawn sheet follows it (plan 34)."""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import custom_fp  # noqa: E402
import layout_full  # noqa: E402
import part_pins  # noqa: E402

EVIDENCE = HERE.parents[1] / "evidence" / "parts" / "tps25200.yaml"
PIN = re.compile(r'\{id: TPS25200\.pin\.\d+,.*?\bpin: "(\d+)", name: (\w+),')


def evidence_pins():
    """Pad number -> name in the datasheet (table 4-1), from the evidence file."""
    return dict(PIN.findall(EVIDENCE.read_text(encoding="utf-8")))


def table_pins(table):
    return {pad: name for name, pads in table.items() for pad in ((pads,) if isinstance(pads, str) else pads)}


class U7Pads(unittest.TestCase):
    def test_the_table_equals_the_evidence_of_each_pin(self):
        ev = evidence_pins()
        self.assertEqual(len(ev), 7)
        self.assertEqual(table_pins(part_pins.U7), ev)

    def test_the_comparison_sees_two_swapped_pins(self):
        swapped = {**part_pins.U7, "OUT": part_pins.U7_IN, "IN": part_pins.U7_OUT}
        self.assertNotEqual(table_pins(swapped), evidence_pins())

    def test_the_drawn_nets_follow_the_table(self):
        _sch, intent = layout_full.build()
        drawn = {pad: net for net, pins in intent.items() for ref, pad in pins if ref == "U7"}
        self.assertEqual(drawn, part_pins.U7_NETS)

    def test_the_footprint_has_the_pads_of_the_table(self):
        numbers = {n for n in re.findall(r'\(pad "(\w*)"', custom_fp.wson6_mod()) if n}
        self.assertEqual(numbers, set(part_pins.U7_NETS))


if __name__ == "__main__":
    unittest.main()
