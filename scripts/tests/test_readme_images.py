# SPDX-License-Identifier: Apache-2.0
"""README images: every local image a README shows exists; the board images are committed and shown.

The images are tool exports (diagrams-as-code rule 9). hw/kicad/gen/render_board_readme_images.sh
writes the board and panel images into docs/verification/reports/images; the root README
and hw/kicad/board/README.md show them. A renamed or missing file would leave a broken image on
the project page without any other check failing."""

import re
import subprocess
import unittest
from pathlib import Path

import readme_facts

ROOT = Path(__file__).resolve().parents[2]
READMES = [
    ROOT / "README.md",
    ROOT / "hw/kicad/board/README.md",
]
RENDER = ROOT / "hw/kicad/gen/render_board_readme_images.sh"
IMAGES = ROOT / "docs/verification/reports/images"
LINK = re.compile(
    r"""(?:src|href)="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)\)|\]\(([^)\s]+\.(?:png|svg|jpg))\)"""
)


def local_images(readme: Path) -> list[Path]:
    out = []
    for m in LINK.finditer(readme.read_text(encoding="utf-8")):
        ref = next(g for g in m.groups() if g)
        if re.match(r"[a-z]+:", ref) or not re.search(r"\.(png|svg|jpg)$", ref):
            continue  # web links (badges) and links to documents
        out.append((readme.parent / ref).resolve())
    return out


class ReadmeImages(unittest.TestCase):
    def test_every_shown_image_exists(self) -> None:
        for readme in READMES:
            images = local_images(readme)
            with self.subTest(readme=readme.name):
                missing = [str(p.relative_to(ROOT)) for p in images if not p.is_file()]
                self.assertEqual(missing, [])

    def test_the_board_images_are_committed_and_shown(self) -> None:
        text = RENDER.read_text(encoding="utf-8")
        names = sorted(set(re.findall(r'"(?:\$OUT/)?(board-[a-z0-9-]+\.png)"', text)))
        self.assertEqual(len(names), 8, names)  # four schematic crops, layers, two 3D views, panel
        # the root README shows a selection; the board README shows all of them
        shown = {p.name for p in local_images(ROOT / "README.md")}
        shown |= {p.name for p in local_images(ROOT / "hw/kicad/board/README.md")}
        git = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "--", str(IMAGES)],
            capture_output=True,
            text=True,
            check=False,
        )
        tracked = {Path(f).name for f in git.stdout.split()} if git.returncode == 0 else None
        for name in names:
            with self.subTest(image=name):
                self.assertTrue((IMAGES / name).is_file())
                self.assertIn(name, shown)
                if tracked is not None:  # outside a git checkout only the file is checked
                    self.assertIn(name, tracked, "not committed")

    def test_every_report_image_is_shown_somewhere(self) -> None:
        """An image in docs/verification/reports/images that no Markdown file links to is either
        evidence that lost its link or a leftover. On 2026-11-21 six were found this way: four
        spike-board images moved to the frozen board's README, one report path became a link,
        and a superseded housing concept image was deleted."""
        self.assertEqual(readme_facts.unused_images(ROOT), [])

    def test_the_board_readme_shows_the_panel(self) -> None:
        shown = {p.name for p in local_images(ROOT / "hw/kicad/board/README.md")}
        self.assertIn("board-panel-top3d.png", shown)


if __name__ == "__main__":
    unittest.main()
