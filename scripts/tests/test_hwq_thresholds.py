# SPDX-License-Identifier: Apache-2.0
"""The numbers of `docs/standards/hw-quality-rules.md` equal `hwq/thresholds.py` (plan 12, S2)."""

import dataclasses
import re
import unittest
from pathlib import Path

from hwq import rules_pcb
from hwq.thresholds import DEFAULT

STANDARD = Path(__file__).resolve().parents[2] / "docs" / "standards" / "hw-quality-rules.md"
FLOOR_ROW = re.compile(r"^\|[^|]*\|\s*`(min_[a-z_]+)`\s*\|\s*([0-9.]+)\s*\|", re.MULTILINE)

# Numbers that the rule tables state: text in the standard -> {Thresholds field: value}.
STATED: dict[str, dict[str, float]] = {
    "20 to 80 characters": {"function_min_len": 20, "function_max_len": 80},
    "font 1.27 mm": {"min_font_mm": 1.27},
    "at most 40 parts per frame": {"max_parts_per_block": 40},
    "overlap tolerance 0.1 mm": {"text_overlap_shrink_mm": 0.1, "body_overlap_shrink_mm": 0.1},
    "neck 0.6 mm": {"neck_max_mm": 0.6},
    "tolerance 0.5 degrees; jog at most 0.3 mm": {"angle_tol_deg": 0.5, "jog_max_mm": 0.3},
    "90 degrees (tolerance 0.5)": {"acute_min_deg": 90.0},
    "ratio 1.5; distance 3 mm": {"detour_ratio": 1.5, "detour_min_dist_mm": 3.0},
    "skew at most 0.5 mm": {"skew_max_mm": 0.5},
    "pad to pad at most 10 mm": {"protection_max_mm": 10.0},
    "signal and rail width 0.2 mm; neck at most 1.0 mm": {
        "preferred_track_mm": 0.2,
        "preferred_neck_max_mm": 1.0,
    },
    "gap at most 0.25 mm over at least 80 %": {"pair_gap_max_mm": 0.25, "pair_coupled_min": 0.8},
    "capacitor within 4 mm; small means at most 100 nF": {
        "decoupling_max_mm": 4.0,
        "small_cap_max_nf": 100.0,
    },
    "pads more than 1 mm apart": {"pad_detour_min_mm": 1.0},
}
# How the checks measure (not rules): stated in the "Implementation tolerances" paragraph.
TOLERANCES: dict[str, dict[str, float]] = {
    "title band 6 mm": {"title_band_mm": 6.0},
    "wire shrink 0.3 mm": {"wire_body_shrink_mm": 0.3},
    "character width 0.85 of the height": {"char_width_factor": 0.85},
    "collinear above 179.9 degrees": {"collinear_min_deg": 179.9},
    "node tolerance 0.05 mm": {"node_tol_mm": 0.05},
}


class StandardAgainstCode(unittest.TestCase):
    text: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = STANDARD.read_text(encoding="utf-8")

    def test_floor_table_equals_the_floors_both_ways(self) -> None:
        rows = {k: float(v) for k, v in FLOOR_ROW.findall(self.text)}
        self.assertEqual(rows, DEFAULT.floors)

    def test_stated_numbers_appear_and_equal_the_code(self) -> None:
        for needle, fields in {**STATED, **TOLERANCES}.items():
            self.assertTrue(needle in self.text, f"standard lacks: {needle}")
            for name, value in fields.items():
                self.assertEqual(getattr(DEFAULT, name), value, name)

    def test_every_threshold_field_is_stated_in_the_standard(self) -> None:
        mapped = {n for fields in {**STATED, **TOLERANCES}.values() for n in fields}
        fields = {f.name for f in dataclasses.fields(DEFAULT)} - {"floors"}
        self.assertEqual(fields - mapped, set(), "add the new number to the standard and here")
        self.assertEqual(mapped - fields, set())

    def test_the_character_width_covers_the_measured_kicad_stroke_font(self) -> None:
        # Measured 2026-12-07 on the PDF export of the stored sheet (pdftotext word boxes):
        # captions of 1.8 mm height take 0.78 of the height per character on average, 1.27 mm
        # value texts up to 0.94. At 0.6 a long note that ran into the value of C2 was not
        # reported (the sheet had about 170 overlapping word pairs against 11 findings of SQ-06).
        self.assertGreaterEqual(DEFAULT.char_width_factor, 0.78)

    def test_the_acute_tolerance_is_the_one_the_standard_states(self) -> None:
        self.assertEqual(rules_pcb.ACUTE_TOL_DEG, 0.5)

    def test_the_standard_names_every_rule_id_once_in_its_tables(self) -> None:
        ids = [f"SQ-{i:02d}" for i in range(1, 11)] + ["SQ-19", "SQ-20"]
        ids += [f"RQ-{i:02d}" for i in range(1, 15)] + [f"DQ-{i:02d}" for i in range(1, 7)]
        for rule in ids:
            self.assertEqual(len(re.findall(rf"^\| {rule} \|", self.text, re.MULTILINE)), 1, rule)


if __name__ == "__main__":
    unittest.main()
