# SPDX-License-Identifier: Apache-2.0
"""Plan 25 S3 (TC-322): the rename changed names only. Compares the board files before and after the rename.

Both sides come from git: BEFORE is the commit before the rename, AFTER the last commit with that board. Later boards have
other copper on purpose (plan 34). A shallow checkout (CI) does not have it: the test is then skipped and the
recorded run of the plan 25 report is the evidence. The lasting check is scripts/rename_product.py --check.
"""

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BEFORE = "d4cd48e197c8a36d4ceed6825b3d802d0803277c"
AFTER = "30127cd1d0ea14ffb31aa5e16f8471aa880c67f8"
OLD_KEBAB = "busy" + "-light"
OLD_SNAKE = "busy" + "_light"
# written here again, not imported from the rename script: the expectation must be independent of it
MAP = [(f'"{OLD_KEBAB} ${{HW_REV}}"', '"lumnal ${HW_REV}"'), (f'"{OLD_KEBAB}"', '"lumnal"'), (f"{OLD_SNAKE}:", "lumnal:"),
       (f'(name "{OLD_SNAKE}")', '(name "lumnal")'), (f"/{OLD_SNAKE}.kicad_sym", "/lumnal.kicad_sym"),
       (f"{OLD_KEBAB}-", "lumnal-"), (f'"{OLD_SNAKE}.kicad_', '"lumnal.kicad_'), (f'"name": "{OLD_SNAKE}"', '"name": "lumnal"'),
       # D102 (HW-008) changed the U9 MPN and LCSC number after the rename; the board fields are the only other change
       ("ESP32-C3-MINI-1-N4X", "ESP32-C3-MINI-1-H4X"), ("C50390200", "C41349510")]


def at(commit: str, path: str) -> str | None:
    res = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, text=True, check=False)
    return res.stdout if res.returncode == 0 else None


def before(path: str) -> str | None:
    return at(BEFORE, path)


def renamed(text: str) -> str:
    for old, new in MAP:
        text = text.replace(old, new)
    return text


@unittest.skipIf(before("hw/kicad/board/sym-lib-table") is None or at(AFTER, "hw/kicad/board/sym-lib-table") is None,
                 "NOT RUN: a commit of the comparison is not in this clone")
class NamesOnly(unittest.TestCase):
    def test_every_stored_file_equals_the_renamed_file_from_before(self):
        listed = subprocess.run(["git", "ls-tree", "-r", "--name-only", BEFORE, "hw/kicad/board"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.split()
        compared = 0
        for path in listed:
            if path.endswith((".md", "run_meta.json")):
                continue
            new = at(AFTER, path.replace(f"{OLD_SNAKE}.", "lumnal."))
            with self.subTest(path=path):
                self.assertEqual(new, renamed(before(path)))
            compared += 1
        self.assertGreaterEqual(compared, 10)

    def test_the_copper_of_the_board_is_unchanged(self):
        try:
            import pcbnew
        except ImportError:
            self.skipTest("NOT RUN: pcbnew is not available")

        def copper(board):
            tracks = sorted((t.GetClass(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer(), t.GetNetname())
                            for t in board.GetTracks())
            pads = sorted((f.GetReference(), f.GetPosition().x, f.GetPosition().y, p.GetNumber(), p.GetNetname())
                          for f in board.GetFootprints() for p in f.Pads())
            zones = sorted((z.GetNetname(), z.GetFirstLayer(), z.GetNumCorners()) for z in board.Zones())
            return tracks, pads, zones

        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "before.kicad_pcb"
            old.write_text(before(f"hw/kicad/board/{OLD_SNAKE}.kicad_pcb"), encoding="utf-8")
            new = Path(tmp) / "after.kicad_pcb"
            new.write_text(at(AFTER, "hw/kicad/board/lumnal.kicad_pcb"), encoding="utf-8")
            old_board = pcbnew.LoadBoard(str(old))
            new_board = pcbnew.LoadBoard(str(new))
            self.assertEqual(copper(new_board), copper(old_board))


if __name__ == "__main__":
    unittest.main()
