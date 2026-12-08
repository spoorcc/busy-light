# SPDX-License-Identifier: Apache-2.0
"""Identity rules ID-01 and ID-02 (plan 21 section 4.4; HW-024, ADR-0034).

Each case writes a minimal schematic, board and project file that pass, then changes one thing.
"""

from __future__ import annotations

import ast
import json
import tempfile
import unittest
from pathlib import Path

from hwq import rules_id
from hwq.findings import RuleNotRunError
from hwq_fixtures import (
    IDENTITY_COMMENT,
    PcbBuilder,
    SchBuilder,
    board_text,
    identity_project,
    title_block,
    write,
)


class IdentityCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write_sch(title_block())
        self.write_pcb(title_block(), board_text())
        self.write_pro(identity_project())

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_sch(self, *parts: str, version: int = 20231120) -> None:
        b = SchBuilder(version=version)
        b.parts += list(parts)
        self.sch = write(self.root / "t.kicad_sch", b.text())

    def write_pcb(self, *parts: str, version: int = 20260206) -> None:
        b = PcbBuilder(version=version)
        b.parts += list(parts)
        self.pcb = write(self.root / "t.kicad_pcb", b.text())

    def write_pro(self, data: dict[str, object]) -> None:
        self.pro = write(self.root / "t.kicad_pro", json.dumps(data, indent=2) + "\n")

    def id01(self) -> list[str]:
        return [f.message for f in rules_id.id01_title_blocks(self.sch, self.pcb, self.pro)]

    def id02(self) -> list[str]:
        return [f.message for f in rules_id.id02_board_text(self.sch, self.pcb, self.pro)]


class Id01Tests(IdentityCase):
    def test_the_valid_set_passes(self) -> None:
        self.assertEqual(self.id01(), [])

    def test_an_absent_or_empty_date_passes(self) -> None:
        self.write_sch(title_block(date=""))
        self.assertEqual(self.id01(), [])

    def test_a_wrong_title_fails(self) -> None:
        self.write_sch(title_block(title="busy-light full board"))
        self.assertTrue(any("title" in m for m in self.id01()))

    def test_spike_in_a_comment_fails(self) -> None:
        self.write_sch(title_block(comments={1: IDENTITY_COMMENT, 2: "Spike, exploratory"}))
        msgs = self.id01()
        self.assertTrue(any("spike" in m for m in msgs), msgs)

    def test_a_date_fails(self) -> None:
        self.write_pcb(title_block(date="2026-12-08"), board_text())
        self.assertTrue(any("date" in m for m in self.id01()))

    def test_an_extra_comment_fails(self) -> None:
        self.write_pcb(title_block(comments={1: IDENTITY_COMMENT, 2: "more"}), board_text())
        self.assertTrue(any("comment" in m for m in self.id01()))

    def test_a_wrong_company_fails(self) -> None:
        self.write_sch(title_block(company="acme"))
        self.assertTrue(any("company" in m for m in self.id01()))

    def test_a_literal_revision_fails(self) -> None:
        self.write_pcb(title_block(rev="hw-1.0.0"), board_text())
        self.assertTrue(any("rev" in m for m in self.id01()))

    def test_a_board_without_title_block_fails(self) -> None:
        self.write_pcb(board_text())
        self.assertTrue(any("no title_block" in m for m in self.id01()))

    def test_a_missing_variable_fails(self) -> None:
        self.write_pro(identity_project(None))
        self.assertTrue(any("HW_REV" in m for m in self.id01()))

    def test_a_released_variable_fails(self) -> None:
        self.write_pro(identity_project("hw-1.0.0"))
        self.assertTrue(any("HW_REV" in m for m in self.id01()))

    def test_each_missing_file_is_not_run(self) -> None:
        for name in ("sch", "pcb", "pro"):
            with self.subTest(name=name):
                setattr(self, name, self.root / f"none.{name}")
                with self.assertRaises(RuleNotRunError):
                    self.id01()
                self.setUp()

    def test_an_untested_version_is_not_run(self) -> None:
        self.write_pcb(title_block(), board_text(), version=20221018)
        with self.assertRaises(RuleNotRunError):
            self.id01()

    def test_a_hierarchical_schematic_is_still_read(self) -> None:
        self.write_sch(title_block(), "(sheet (at 0 0))")
        self.assertEqual(self.id01(), [])


class Id02Tests(IdentityCase):
    def test_the_valid_board_passes(self) -> None:
        self.assertEqual(self.id02(), [])

    def test_no_text_fails(self) -> None:
        self.write_pcb(title_block())
        self.assertTrue(any("exactly one" in m for m in self.id02()))

    def test_two_texts_fail(self) -> None:
        self.write_pcb(title_block(), board_text(), board_text())
        self.assertTrue(self.id02())

    def test_a_literal_revision_fails(self) -> None:
        self.write_pcb(title_block(), board_text(text="busy-light hw-1.0.0"))
        self.assertTrue(self.id02())

    def test_a_text_that_is_not_mirrored_fails(self) -> None:
        self.write_pcb(title_block(), board_text(mirror=False))
        self.assertTrue(any("mirror" in m for m in self.id02()))

    def test_a_small_text_fails(self) -> None:
        self.write_pcb(title_block(), board_text(size=0.8))
        self.assertTrue(any("high" in m for m in self.id02()))

    def test_a_thin_stroke_fails(self) -> None:
        self.write_pcb(title_block(), board_text(thickness=0.1))
        self.assertTrue(any("stroke" in m for m in self.id02()))

    def test_a_product_text_on_the_top_fails(self) -> None:
        self.write_pcb(title_block(), board_text(), board_text(layer="F.SilkS", mirror=False))
        self.assertTrue(any("F.SilkS" in m for m in self.id02()))

    def test_a_product_text_box_fails(self) -> None:
        self.write_pcb(
            title_block(), board_text(), board_text(text="busy-light", kind="gr_text_box")
        )
        self.assertTrue(any("gr_text_box" in m for m in self.id02()))

    def test_the_old_label_text_fails(self) -> None:
        self.write_pcb(title_block(), board_text(text="busy-light " + "P" + "1 f2abd32"))
        self.assertTrue(self.id02())

    def test_the_rule_needs_only_the_board(self) -> None:
        self.sch = self.root / "none.kicad_sch"
        self.pro = self.root / "none.kicad_pro"
        self.assertEqual(self.id02(), [])

    def test_a_missing_board_is_not_run(self) -> None:
        self.pcb = self.root / "none.kicad_pcb"
        with self.assertRaises(RuleNotRunError):
            self.id02()


class RegistryTests(unittest.TestCase):
    def test_both_rules_are_registered(self) -> None:
        self.assertEqual(sorted(rules_id.RULES), ["ID-01", "ID-02"])


class SameConstantsAsTheWriter(unittest.TestCase):
    """Plan 21 section 4.4: hwq repeats the constants of the identity writer instead of importing
    generator code;
    this test reads the writer's source (AST), so it runs without KiCad."""

    NAMES = (
        "PRODUCT", "VAR", "PLACEHOLDER", "REVISION", "BOARD_TEXT", "TITLE", "COMPANY", "COMMENT_1",
        "TEXT_H_MM", "TEXT_STROKE_MM",
    )  # fmt: skip

    def test_constants_are_equal(self) -> None:
        source = Path(__file__).resolve().parents[2] / "hw" / "kicad" / "gen" / "identity.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        values = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
                if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant):
                    values[target.id] = node.value.value
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertEqual(values.get(name), getattr(rules_id, name))


if __name__ == "__main__":
    unittest.main()
