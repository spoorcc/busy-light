# SPDX-License-Identifier: Apache-2.0
"""Plan 25 S3 (TC-322): the rename changed names only. Compares the stored files with the files before the rename.

The "before" content comes from git at BEFORE. A shallow checkout (CI) does not have it: the test is then skipped and the
recorded run of the plan 25 report is the evidence. The lasting check is scripts/rename_product.py --check.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BEFORE = "d4cd48e197c8a36d4ceed6825b3d802d0803277c"
OLD_KEBAB = "busy" + "-light"
OLD_SNAKE = "busy" + "_light"
# written here again, not imported from the rename script: the expectation must be independent of it
MAP = [(f'"{OLD_KEBAB} ${{HW_REV}}"', '"lumnal ${HW_REV}"'), (f'"{OLD_KEBAB}"', '"lumnal"'), (f"{OLD_SNAKE}:", "lumnal:"),
       (f'(name "{OLD_SNAKE}")', '(name "lumnal")'), (f"/{OLD_SNAKE}.kicad_sym", "/lumnal.kicad_sym"),
       (f"{OLD_KEBAB}-", "lumnal-"), (f'"{OLD_SNAKE}.kicad_', '"lumnal.kicad_'), (f'"name": "{OLD_SNAKE}"', '"name": "lumnal"'),
       # D102 (HW-008) changed the U9 MPN and LCSC number after the rename; the board fields are the only other change
       ("ESP32-C3-MINI-1-N4X", "ESP32-C3-MINI-1-H4X"), ("C50390200", "C41349510")]


# 2026-12-20 order-cost swaps (HW-026, HW-028, journal 2026-12-20-extended-part-swaps.md): five parts changed their MPN,
# maker and LCSC number after the rename. The new strings occur nowhere else in the board files, so they are mapped back
# on the stored side and the comparison stays exact for everything else.
SWAPPED_BACK = [("CC0603KRX7R9BB104", "CL10B104KB8NNNC"), ("C14663", "C1591"), ("YAGEO", "Samsung Electro-Mechanics"),
                ("0402B102K500NT", "CL05B102KB5NNNC"), ("C1523", "C14442"),
                ("FH (Guangdong Fenghua Advanced Tech)", "Samsung Electro-Mechanics"),
                ("C19077440", "C545356"), ("hongjiacheng", "LGE"),
                # 2026-12-21 (journal D4, D5): R29 180k -> 150k, TVS1 -> H5VHD3BC
                ("0402WGF1503TCE", "0402WGF1803TCE"), ("C25755", "C25760"), ('"150k"', '"180k"'),
                ("H5VHD3BC", "PESD5V0S1BA,115"), ("C20615804", "C19224"), ("Zhuhai Hongjiacheng", "Nexperia"),
                ]

# 2026-12-23 (owner choice in chat): TVS2 uses the TVS1 part (H5VHD3BC), so the same strings occur twice. Journal D6
# (H3V3SD3B) is superseded. Before the rename TVS2 was PESD3V3L1BA with C51450 and the value "ESD diode". These
# replacements apply only inside the block of the placed TVS2 (schematic symbol or board footprint).
TVS2_BACK = [('"MPN" "H5VHD3BC"', '"MPN" "PESD3V3L1BA,115"'), ('"LCSC" "C20615804"', '"LCSC" "C51450"'),
             ('"Value" "TVS"', '"Value" "ESD diode"')]
BLOCK_START = re.compile(r"^(?=  \(symbol |\t\(footprint )", re.M)


def swapped_back(text: str) -> str:
    out = []
    for block in BLOCK_START.split(text):
        if '"Reference" "TVS2"' in block:
            for new, old in TVS2_BACK:
                block = block.replace(new, old)
        for new, old in SWAPPED_BACK:
            block = block.replace(new, old)
        out.append(block)
    return "".join(out)


def before(path: str) -> str | None:
    res = subprocess.run(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT, capture_output=True, text=True, check=False)
    return res.stdout if res.returncode == 0 else None


def renamed(text: str) -> str:
    for old, new in MAP:
        text = text.replace(old, new)
    return text


@unittest.skipIf(before("hw/kicad/board/sym-lib-table") is None, "NOT RUN: the commit before the rename is not in this clone")
class NamesOnly(unittest.TestCase):
    def test_every_stored_file_equals_the_renamed_file_from_before(self):
        listed = subprocess.run(["git", "ls-tree", "-r", "--name-only", BEFORE, "hw/kicad/board"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.split()
        compared = 0
        for path in listed:
            if path.endswith((".md", "run_meta.json")):
                continue
            new = ROOT / path.replace(f"{OLD_SNAKE}.", "lumnal.")
            with self.subTest(path=path):
                self.assertEqual(swapped_back(new.read_text(encoding="utf-8")), renamed(before(path)))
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
            old_board = pcbnew.LoadBoard(str(old))
            new_board = pcbnew.LoadBoard(str(ROOT / "hw" / "kicad" / "board" / "lumnal.kicad_pcb"))
            self.assertEqual(copper(new_board), copper(old_board))


if __name__ == "__main__":
    unittest.main()
