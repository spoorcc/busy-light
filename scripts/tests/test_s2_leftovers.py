# SPDX-License-Identifier: Apache-2.0
"""Plan 18 S2: after the move, path-like old names occur only where they are allowed.

The old names include the version-named S2 names, renamed the same day (owner rule: no version
naming in files, decision D8).

Path-like means the old folder, the old project stem, the old board folder as a path or a string
literal, and the old store script. Prose that names an earlier stage ("the first board-p1",
"board-p1 numbers of 2026-11-20") is history, not a path, and is not matched. A path inside
`git show <commit>:<path>` names a file at an old commit and keeps its old path.
Deleted again in plan 18 S8 (its job is done then).
"""

import fnmatch
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Built from parts so that this file does not match itself.
OLD = re.compile(
    "|".join(
        (
            "spike" + "-gate",
            "busy_light_" + "spike",
            "board-p1" + "/",
            '"board-p1' + '"',
            "store_" + "p1",
            "hw/kicad/" + "v0",
            "busy_light_" + "v0",
            "store_" + "v0",
            "hw-" + "v0-drc",
        )
    )
)
GIT_SHOW = re.compile(r"git show [0-9a-f]{7,40}[~^0-9]*:\S+")
ALLOWED = (
    # historical records
    "docs/journal/*",
    "docs/reviews/*",
    "docs/verification/reports/*",
    "docs/plans/*",
    "CHANGELOG.md",
    "hw/sim/analysis-*.md",
    # controlled texts: never edited by plan 18; old paths resolve through the path map
    "docs/requirements/*",
    "docs/decisions/*",
    "docs/risk/*",
    "docs/standards/deviations.md",
    # the map itself, the folder index, frozen fixtures, the KiCad files
    "hw/kicad/path-map.tsv",
    "hw/kicad/README.md",
    "hw/kicad/tests/data/*",
    "*.kicad_pcb",
    "*.kicad_sch",
    # tools whose job is the old names
    "scripts/golden_hw.py",
    "scripts/tests/test_golden_hw.py",
    "scripts/tests/test_ref_closure.py",
    "scripts/tests/test_s2_leftovers.py",
)


def leftovers() -> list[str]:
    files = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    out = []
    for f in files:
        if any(fnmatch.fnmatch(f, pat) for pat in ALLOWED):
            continue
        path = ROOT / f
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for num, line in enumerate(text.splitlines(), 1):
            if OLD.search(GIT_SHOW.sub("", line)):
                out.append(f"{f}:{num}: {line.strip()[:120]}")
    return out


def test_no_live_file_holds_a_path_like_old_name() -> None:
    found = leftovers()
    assert found == [], "\n".join(found)


def test_the_pattern_finds_paths_and_skips_prose_and_git_show() -> None:
    old_dir = "hw/kicad/" + "spike" + "-gate/src/x.py"
    assert OLD.search(old_dir)
    assert OLD.search('BOARD = KICAD / "board-p1' + '"')
    assert not OLD.search("the first board-p1 failed this")
    line = "see `git show 0f999ea:hw/kicad/" + "spike" + "-gate/board-p1/b.kicad_pcb`"
    assert not OLD.search(GIT_SHOW.sub("", line))
