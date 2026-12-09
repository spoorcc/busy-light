# SPDX-License-Identifier: Apache-2.0
"""scripts/hw_set_identity.py (plan 21 S2; HW-024, ADR-0034).

The input is a copy of the stored board folder turned back into the form before plan 21 by the test
itself, so the
test works after S2 and in a shallow CI checkout. Needs pcbnew and kiutils (the KiCad container).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD_DIR = ROOT / "hw" / "kicad" / "board"
SCRIPT = ROOT / "scripts" / "hw_set_identity.py"
OLD_LIB = "busylight_gate"
OLD_TEXT = "busy-light P1 f2abd32"
OLD_TITLE_BLOCK = (
    '  (title_block\n    (title "busy-light full board (spike, exploratory)")\n'
    '    (date "2026-11-04")\n'
    '    (rev "spike")\n    (company "busy-light")\n'
    '    (comment 1 "Not a product schematic: ADR-0012 is Proposed")\n  )\n'
)

try:
    import kiutils  # type: ignore[import-not-found,import-untyped,unused-ignore]  # noqa: F401
    import pcbnew  # type: ignore[import-not-found,import-untyped,unused-ignore]
except ImportError:  # pragma: no cover
    pcbnew = None


def _board_texts(path: Path) -> list[str]:
    b = pcbnew.LoadBoard(str(path))
    return [
        d.GetText()
        for d in b.GetDrawings()
        if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS
    ]


def make_old_form(folder: Path, texts: tuple[str, ...] = (OLD_TEXT,)) -> None:
    """Undo the plan 21 identity in a copy: old board text(s), no board title block, old schematic
    title block and
    library nickname, old library file and table row, no project variable."""
    pcb = folder / "busy_light.kicad_pcb"
    b = pcbnew.LoadBoard(str(pcb))
    ident = [
        d
        for d in b.GetDrawings()
        if d.GetClass() == "PCB_TEXT" and d.GetText() == "busy-light ${HW_REV}"
    ]
    for i, text in enumerate(texts):
        if i == 0:
            ident[0].SetText(text)
        else:
            extra = pcbnew.PCB_TEXT(b)
            extra.SetText(text)
            extra.SetLayer(pcbnew.B_SilkS)
            b.Add(extra)
    if not texts:
        b.Delete(ident[0])
    b.SetTitleBlock(pcbnew.TITLE_BLOCK())
    b.Save(str(pcb))
    sch = folder / "busy_light.kicad_sch"
    text = sch.read_text(encoding="utf-8")
    text = re.sub(r"  \(title_block\n(?:    .*\n)*?  \)\n", OLD_TITLE_BLOCK, text, count=1)
    sch.write_text(text.replace('"busy_light:', f'"{OLD_LIB}:'), encoding="utf-8")
    (folder / "busy_light.kicad_sym").rename(folder / f"{OLD_LIB}.kicad_sym")
    table = folder / "sym-lib-table"
    table.write_text(
        table.read_text(encoding="utf-8").replace("busy_light", OLD_LIB), encoding="utf-8"
    )
    pro = folder / "busy_light.kicad_pro"
    data = json.loads(pro.read_text(encoding="utf-8"))
    data["text_variables"] = {}
    pro.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    # the old board had no project-variable property (pcbnew wrote it above from the then-current
    # project)
    pcb.write_text(
        "".join(
            ln
            for ln in pcb.read_text(encoding="utf-8").splitlines(keepends=True)
            if '(property "HW_REV"' not in ln
        ),
        encoding="utf-8",
    )


def run(folder: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(folder)], capture_output=True, text=True, check=False
    )


def snapshot(folder: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()
    }


@unittest.skipIf(pcbnew is None, "pcbnew and kiutils (KiCad container) not available")
class Convert(unittest.TestCase):
    tmp: tempfile.TemporaryDirectory[str]
    folder: Path
    before: dict[str, bytes]
    after: dict[str, bytes]
    first: subprocess.CompletedProcess[str]
    second: subprocess.CompletedProcess[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name) / "board"
        shutil.copytree(BOARD_DIR, cls.folder, ignore=shutil.ignore_patterns("*.kicad_prl"))
        make_old_form(cls.folder)
        cls.before = snapshot(cls.folder)
        cls.first = run(cls.folder)
        cls.after = snapshot(cls.folder)
        cls.second = run(cls.folder)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_the_conversion_succeeds(self) -> None:
        self.assertEqual(self.first.returncode, 0, self.first.stdout + self.first.stderr)
        self.assertIn("changed", self.first.stdout)

    def test_project_and_tables_equal_the_stored_files(self) -> None:
        for name in ("busy_light.kicad_pro", "sym-lib-table", "busy_light.kicad_sym"):
            self.assertEqual(self.after[name], (BOARD_DIR / name).read_bytes(), name)
        self.assertNotIn(f"{OLD_LIB}.kicad_sym", self.after)

    def test_the_schematic_is_what_the_generator_writes(self) -> None:
        """The script's contract (plan 21 D40): the schematic of the folder is the generator's."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "busy_light.kicad_sch"
            gen = ROOT / "hw" / "kicad" / "gen" / "layout_full.py"
            subprocess.run([sys.executable, str(gen), str(out)], check=True, capture_output=True)
            self.assertEqual(self.after["busy_light.kicad_sch"], out.read_bytes())

    @unittest.expectedFailure
    def test_the_stored_schematic_is_what_the_generator_writes(self) -> None:
        """Plan 21 S0 showed stored == generated. Plan 22 S2a changes the generator (Function
        fields, frames, power names, pin types) before S5 stores the regenerated board, so this is
        a known failure from S2a to S5. The S5 commit removes the decorator."""
        self.assertEqual(
            self.after["busy_light.kicad_sch"], (BOARD_DIR / "busy_light.kicad_sch").read_bytes()
        )

    def test_footprint_library_and_its_table_are_untouched(self) -> None:
        names = [n for n in self.before if n.startswith("CUSTOM.pretty") or n == "fp-lib-table"]
        self.assertTrue(names)
        for n in names:
            self.assertEqual(self.before[n], self.after[n], n)
        self.assertEqual(
            self.before[f"{OLD_LIB}.kicad_sym"], self.after["busy_light.kicad_sym"]
        )  # renamed, content unchanged

    def test_the_board_carries_the_new_text_and_title_block(self) -> None:
        texts = _board_texts(self.folder / "busy_light.kicad_pcb")
        self.assertEqual(texts.count("busy-light ${HW_REV}"), 1)
        self.assertNotIn(OLD_TEXT, texts)
        tb = pcbnew.LoadBoard(str(self.folder / "busy_light.kicad_pcb")).GetTitleBlock()
        self.assertEqual((tb.GetTitle(), tb.GetRevision()), ("busy-light", "${HW_REV}"))
        # pcbnew mirrors the project variable into the board; the board is loaded after the project
        # edit
        self.assertIn(b'(property "HW_REV" "unreleased")', self.after["busy_light.kicad_pcb"])

    def test_only_the_board_identity_nodes_change(self) -> None:
        """The board file differs from the old form only in the title block, the one text and the
        project-variable
        property that pcbnew writes into the board (plan 21 S2 report)."""
        old = self.before["busy_light.kicad_pcb"].decode().splitlines()
        new = self.after["busy_light.kicad_pcb"].decode().splitlines()
        removed = [ln for ln in old if ln not in new]
        added = [ln for ln in new if ln not in old]
        self.assertIn(f'(gr_text "{OLD_TEXT}"', [ln.strip() for ln in removed])
        allowed = (
            "(title_block",
            "(title ",
            "(rev ",
            "(company ",
            "(comment ",
            ")",
            '(property "HW_REV"',
            '(gr_text "busy-light ${HW_REV}"',
            "(at ",
            "(uuid ",
        )
        for ln in added:
            self.assertTrue(ln.strip().startswith(allowed) or not ln.strip(), ln)
        for ln in removed:
            self.assertTrue(
                ln.strip().startswith(('(gr_text "busy-light P1', "(at ", "(uuid ")), ln
            )

    def test_a_second_run_changes_nothing(self) -> None:
        self.assertEqual(self.second.returncode, 0, self.second.stdout)
        self.assertIn("nothing to do", self.second.stdout)
        self.assertEqual(snapshot(self.folder), self.after)


@unittest.skipIf(pcbnew is None, "pcbnew and kiutils (KiCad container) not available")
class Refuse(unittest.TestCase):
    def check_exit_2(self, texts: tuple[str, ...]) -> None:
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t) / "board"
            shutil.copytree(BOARD_DIR, folder, ignore=shutil.ignore_patterns("*.kicad_prl"))
            make_old_form(folder, texts)
            before = snapshot(folder)
            res = run(folder)
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertEqual(snapshot(folder), before)  # nothing changed

    def test_no_old_and_no_new_text_exits_2(self) -> None:
        self.check_exit_2(())

    def test_two_old_texts_exit_2(self) -> None:
        self.check_exit_2((OLD_TEXT, "P1 abcdef0"))


if __name__ == "__main__":
    unittest.main()
