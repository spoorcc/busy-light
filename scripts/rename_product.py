# SPDX-License-Identifier: Apache-2.0
"""Rename the product in the stored KiCad files by a closed list of strings (plan 25 S3, DEV-014).

Usage: python3 -I scripts/rename_product.py --check | --apply

A pcbnew save re-writes a whole file, so it cannot show that only names changed. This script
replaces
the strings of PATTERNS and nothing else: no coordinate, net or copper line can match them.
--apply renames the files of the project stem (git mv), fixes the three file-name fields of the
project file (hw_rename_project.py, DEV-010) and substitutes the strings.
Exit codes: 0 done or clean, 1 a stored file still carries the former name, 2 usage error.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hw_rename_project  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BOARD_DIR = ROOT / "hw" / "kicad" / "board"
OLD_STEM, NEW_STEM = "busy_light", "lumnal"
PATTERNS = (
    ('"busy-light ${HW_REV}"', '"lumnal ${HW_REV}"'),
    ('"busy-light"', '"lumnal"'),
    ("busy_light:", "lumnal:"),
    ('(name "busy_light")', '(name "lumnal")'),
    ("${KIPRJMOD}/busy_light.kicad_sym", "${KIPRJMOD}/lumnal.kicad_sym"),
    ("busy-light-custom_fp", "lumnal-custom_fp"),
    ("busy-light-layout_sch", "lumnal-layout_sch"),
    ("busy-light-lib_tables", "lumnal-lib_tables"),
)
FORMER = re.compile(r"(?i)busy[-_ ]?light")


def substitute(text: str) -> str:
    """`text` with every string of the closed list renamed."""
    for old, new in PATTERNS:
        text = text.replace(old, new)
    return text


def _files(folder: Path) -> list[Path]:
    return sorted(
        p for p in folder.rglob("*") if p.is_file() and p.suffix not in (".md", ".kicad_prl")
    )


def check(folder: Path) -> list[str]:
    """Paths (relative to `folder`) whose name or content carries the former product name."""
    out = []
    for path in _files(folder):
        rel = path.relative_to(folder).as_posix()
        if FORMER.search(rel) or FORMER.search(path.read_text(encoding="utf-8")):
            out.append(rel)
    return out


def apply(folder: Path) -> None:
    for path in sorted(folder.glob(f"{OLD_STEM}.*")):
        if path.suffix != ".kicad_prl":
            subprocess.run(
                ["git", "mv", path.name, NEW_STEM + path.name[len(OLD_STEM) :]],
                cwd=folder,
                check=True,
            )
    pro = folder / f"{NEW_STEM}.kicad_pro"
    pro.write_text(
        hw_rename_project.rename(pro.read_text(encoding="utf-8"), OLD_STEM, NEW_STEM),
        encoding="utf-8",
    )
    for path in _files(folder):
        data = path.read_bytes()
        new = substitute(data.decode("utf-8")).encode("utf-8")
        if new != data:
            path.write_bytes(new)


def main(argv: list[str]) -> int:
    if argv not in (["--check"], ["--apply"]):
        print(__doc__, file=sys.stderr)
        return 2
    if argv == ["--apply"]:
        apply(BOARD_DIR)
    left = check(BOARD_DIR)
    for rel in left:
        print(f"rename_product: former name in hw/kicad/board/{rel}")
    print(f"rename_product: {len(left)} finding(s)")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
