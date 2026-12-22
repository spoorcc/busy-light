# SPDX-License-Identifier: Apache-2.0
"""pcb_sourcing.py: the schematic's sourcing fields reach the footprints of a stored board (plan 08 O2; HW-008).
2026-11-18: U6 got LCSC C15999 after the first stored board was routed; the order check failed on it until the fields were copied."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))

import pcb_sourcing  # noqa: E402

try:
    import pcbnew
except ImportError:      # pragma: no cover
    pcbnew = None

BOARD_DIR = HERE.parent / "board"


class Changes(unittest.TestCase):
    def test_only_differing_fields_of_refs_on_the_board(self):
        sch = {"U6": {"MPN": "USBLC6-2P6", "LCSC": "C15999"}, "X9": {"LCSC": "C1"}, "R1": {"LCSC": "C25741"}}
        board = {"U6": {"MPN": "USBLC6-2P6", "Manufacturer": "ST", "LCSC": ""}, "R1": {"LCSC": "C25741"}}
        self.assertEqual(pcb_sourcing.changes(sch, board), [("U6", "LCSC", "", "C15999")])

    def test_missing_board_field_counts_as_empty(self):
        self.assertEqual(pcb_sourcing.changes({"U5": {"MPN": "M"}}, {"U5": {}}), [("U5", "MPN", "", "M")])

    def test_no_change_when_equal(self):
        f = {"MPN": "A", "Manufacturer": "B", "LCSC": "C1"}
        self.assertEqual(pcb_sourcing.changes({"U1": dict(f)}, {"U1": dict(f)}), [])

    def test_a_differing_value_of_a_ref_on_the_board_is_a_change(self):
        sch = {"R29": "150k", "R1": "5k1", "X9": "1"}
        board = {"R29": "180k", "R1": "5k1"}
        self.assertEqual(pcb_sourcing.value_changes(sch, board), [("R29", "Value", "180k", "150k")])

    def test_the_value_of_each_symbol_is_read_from_the_schematic_text(self):
        text = (BOARD_DIR / "lumnal.kicad_sch").read_text(encoding="utf-8")
        values = pcb_sourcing.schematic_values(text)
        self.assertEqual(values["R29"], "150k")
        self.assertGreater(len(values), 100)


class StoredValues(unittest.TestCase):
    """R29 kept 180k on the board after the schematic moved to 150k (journal D4, 2026-12-21): the part-number test compared only the
    order numbers, and the pcbnew tests are skipped where KiCad is missing. This check reads the two files as text."""

    def test_every_footprint_value_equals_its_symbol_value(self):
        sch = pcb_sourcing.schematic_values((BOARD_DIR / "lumnal.kicad_sch").read_text(encoding="utf-8"))
        board = {}
        for blk in re.split(r"\n\t\(footprint\b", (BOARD_DIR / "lumnal.kicad_pcb").read_text(encoding="utf-8"))[1:]:
            ref = re.search(r'\(property "Reference" "([^"]*)"', blk)
            val = re.search(r'\(property "Value" "([^"]*)"', blk)
            if ref and val:
                board[ref.group(1)] = val.group(1)
        self.assertGreater(len(set(sch) & set(board)), 100)
        self.assertEqual(pcb_sourcing.value_changes(sch, board), [])


@unittest.skipIf(pcbnew is None or not (BOARD_DIR / "lumnal.kicad_pcb").exists(), "pcbnew or the stored board missing")
class StoredBoard(unittest.TestCase):
    def test_the_board_fields_equal_its_schematic(self):
        """The committed board carries the sourcing fields of its committed schematic (run the script after a
        sourcing change)."""
        with tempfile.TemporaryDirectory() as t:
            pcb = Path(t) / "b.kicad_pcb"
            shutil.copy(BOARD_DIR / "lumnal.kicad_pcb", pcb)
            out = subprocess.run([sys.executable, str(HERE.parent / "gen" / "pcb_sourcing.py"), str(pcb),
                                  str(BOARD_DIR / "lumnal.kicad_sch")], capture_output=True, text=True, check=True)
            rep = json.loads([line for line in out.stdout.splitlines() if line.startswith("{")][-1])
            self.assertEqual(rep["changed"], [])

    def test_script_writes_a_changed_field(self):
        with tempfile.TemporaryDirectory() as t:
            pcb, sch = Path(t) / "b.kicad_pcb", Path(t) / "b.kicad_sch"
            shutil.copy(BOARD_DIR / "lumnal.kicad_pcb", pcb)
            text = (BOARD_DIR / "lumnal.kicad_sch").read_text(encoding="utf-8")
            sch.write_text(text.replace('(property "LCSC" "C138714"', '(property "LCSC" "C999999"', 1), encoding="utf-8")
            subprocess.run([sys.executable, str(HERE.parent / "gen" / "pcb_sourcing.py"), str(pcb), str(sch)],
                           capture_output=True, text=True, check=True)
            b = pcbnew.LoadBoard(str(pcb))
            self.assertEqual(b.FindFootprintByReference("U16").GetField("LCSC").GetText(), "C999999")


if __name__ == "__main__":
    unittest.main()
