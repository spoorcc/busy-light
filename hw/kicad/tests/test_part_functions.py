# SPDX-License-Identifier: Apache-2.0
"""The Function field of every part (SQ-01, plan 22 S2a item 1): one sentence that says why the part exists.

`gen/part_functions.py` holds the texts; `layout_full.py` writes them. These tests state the SQ-01 contract on the
part table itself, so a missing or wrong text is found without drawing the sheet.

Run: cd hw/kicad && python3 -m pytest tests/test_part_functions.py
"""

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import layout_full  # noqa: E402
import part_functions  # noqa: E402

MIN_LEN, MAX_LEN = 20, 80
PLACEHOLDER = re.compile(r"tbd|todo|xxx|\?\?\?", re.IGNORECASE)
ID = re.compile(r"\b(?:HW|SYS|ADR|RISK|DEV|NEED|SW|ARCH)-\d{3,4}\b")
PROTECTION = re.compile(r"TVS|ESD|USBLC|ZENER", re.IGNORECASE)


def table():
    parts = layout_full.PARTS
    tps = {ref: v[3] for ref, v in parts.items() if ref.startswith("TP")}
    cells = [(c.led, c.cap) for c in layout_full.LC.cell_refs()]
    return parts, part_functions.build(cells, tps)


class FunctionTexts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts, cls.functions = table()

    def test_every_part_has_a_text_and_there_is_no_text_without_a_part(self):
        self.assertEqual(set(self.functions), set(self.parts))

    def test_length_and_form(self):
        for ref, text in self.functions.items():
            with self.subTest(ref=ref):
                self.assertTrue(MIN_LEN <= len(text) <= MAX_LEN, f"{len(text)} characters: {text}")
                self.assertFalse(PLACEHOLDER.search(text), text)
                self.assertEqual(text, text.strip())

    def test_not_equal_to_value_or_reference(self):
        for ref, text in self.functions.items():
            value = self.parts[ref][3]
            with self.subTest(ref=ref):
                self.assertNotEqual(text.casefold(), value.casefold())
                self.assertNotEqual(text.casefold(), ref.casefold())

    def test_protection_parts_cite_an_id(self):
        protection = [r for r, p in self.parts.items() if PROTECTION.search(p[3]) or PROTECTION.search(str(p[1]))
                      or PROTECTION.search(layout_full.BOX_LIB.get(r, ""))]   # a box symbol is named ESD_<part> (ADR-0035)
        self.assertTrue({"TVS1", "TVS2", "U16", "DZ1"} <= set(protection), protection)
        for ref in protection:
            with self.subTest(ref=ref):
                self.assertRegex(self.functions[ref], ID)

    def test_texts_that_are_drawn_stay_short(self):
        """The visible texts (protection, pull and series resistors, do-not-populate parts) share a crowded sheet."""
        for ref in part_functions.VISIBLE:
            with self.subTest(ref=ref):
                self.assertLessEqual(len(self.functions[ref]), 40, self.functions[ref])

    def test_the_visible_set_is_the_sq01_set(self):
        """Parts on the sheet: protection parts, pull and series resistors, the two DNP capacitors."""
        self.assertEqual(
            part_functions.VISIBLE,
            {"TVS1", "U16", "R21", "R1", "R6", "R26", "R27", "R_ILIM1", "R8", "R9", "TVS2", "R12", "R11", "R10",
             "C4", "C32", "DZ1", "R28", "R24", "R25", "R23", "R16", "R17", "R29", "R30", "R31"},   # R30, R31: plan 30 pull-ups
        )

    def test_ring_leds_and_capacitors_name_their_partner(self):
        for cell in layout_full.LC.cell_refs():
            self.assertIn(cell.led, self.functions[cell.cap])
            self.assertIn("LED", self.functions[cell.led])


if __name__ == "__main__":
    unittest.main()
