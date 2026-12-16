# SPDX-License-Identifier: Apache-2.0
"""Tests of the rule-file linter (plan 12, S4)."""

import dataclasses
import tempfile
import unittest
from pathlib import Path

from hwq import lint_dru, make_dru
from hwq.thresholds import DEFAULT
from hwq_fixtures import write

STRICT = Path(__file__).resolve().parents[1] / "hwq" / "rules" / "strict.kicad_dru"


def lint_text(body: str) -> list[tuple[str, str]]:
    return lint_dru.lint(lint_dru.parse_dru(body), DEFAULT)


class LintTests(unittest.TestCase):
    def test_strict_file_passes(self) -> None:
        self.assertEqual(lint_dru.lint_file(STRICT, DEFAULT), [])

    def test_strict_file_covers_every_floor(self) -> None:
        used = {
            lint_dru.FLOOR_KEY[c.name]
            for r in lint_dru.parse_dru(STRICT.read_text(encoding="utf-8"))
            for c in r.constraints
        }
        self.assertEqual(used, set(DEFAULT.floors))

    def test_strict_file_has_the_floors_as_minima(self) -> None:
        for r in lint_dru.parse_dru(STRICT.read_text(encoding="utf-8")):
            for c in r.constraints:
                assert c.minimum is not None
                self.assertAlmostEqual(c.minimum, DEFAULT.floors[lint_dru.FLOOR_KEY[c.name]])

    def test_the_stored_strict_file_equals_the_generated_text(self) -> None:
        # The file is generated from thresholds.py; a hand edit or a changed floor fails here.
        self.assertEqual(STRICT.read_text(encoding="utf-8"), make_dru.render(DEFAULT))

    def test_the_generated_text_follows_the_floors(self) -> None:
        floors = {**DEFAULT.floors, "min_text_height": 1.5}
        text = make_dru.render(dataclasses.replace(DEFAULT, floors=floors))
        self.assertIn("(constraint text_height (min 1.5mm))", text)
        self.assertEqual(lint_dru.lint(lint_dru.parse_dru(text), DEFAULT), [])

    def test_minimum_below_the_floor_fails(self) -> None:
        f = lint_text('(rule "a" (constraint annular_width (min 0.1mm)))')
        self.assertEqual(len(f), 1)
        self.assertIn("below the floor", f[0][1])

    def test_unknown_constraint_fails(self) -> None:
        f = lint_text('(rule "a" (constraint track_angle (min 1mm)))')
        self.assertEqual([m for _, m in f], ["unknown constraint 'track_angle'"])

    def test_value_without_unit_fails(self) -> None:
        f = lint_text('(rule "a" (constraint clearance (min 0.15)))')
        self.assertEqual(len(f), 1)
        self.assertIn("no valid unit", f[0][1])

    def test_rule_without_a_name_fails(self) -> None:
        f = lint_text("(rule (constraint clearance (min 0.2mm)))")
        self.assertEqual([m for _, m in f], ["a rule has no name"])

    def test_units_are_converted(self) -> None:
        self.assertEqual(lint_text('(rule "a" (constraint clearance (min 6mil)))'), [])
        self.assertEqual(len(lint_text('(rule "a" (constraint clearance (min 5mil)))')), 1)
        self.assertEqual(lint_text('(rule "a" (constraint clearance (min 0.01in)))'), [])

    def test_constraints_without_a_floor_are_not_compared(self) -> None:
        self.assertEqual(lint_text('(rule "a" (constraint skew (max 0.1mm)))'), [])

    def test_syntax_error_and_missing_file_are_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = write(Path(tmp) / "x.kicad_dru", '(version 1)\n(rule "a" (constraint')
            self.assertEqual(len(lint_dru.lint_file(bad, DEFAULT)), 1)
            self.assertEqual(len(lint_dru.lint_file(Path(tmp) / "none.kicad_dru", DEFAULT)), 1)

    def test_every_floor_key_has_a_constraint_name(self) -> None:
        self.assertEqual(set(lint_dru.FLOOR_KEY.values()), set(DEFAULT.floors))


class SilkOverCoveredCopperTests(unittest.TestCase):
    """Owner 2026-12-16: the fab limit is pad to silkscreen.

    Silk over a track or a via under solder mask is no finding."""

    def test_only_the_silk_rule_has_a_condition_and_it_leaves_out_tracks_and_vias(self) -> None:
        cond = {r.name: r.condition for r in lint_dru.parse_dru(make_dru.render())}
        silk = cond.pop("strict_silk_clearance")
        assert silk is not None
        for side in ("A", "B"):
            for kind in ("Track", "Via"):
                self.assertIn(f"{side}.Type != '{kind}'", silk)
        self.assertEqual(set(cond.values()), {None})


if __name__ == "__main__":
    unittest.main()
