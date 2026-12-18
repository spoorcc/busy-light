# SPDX-License-Identifier: Apache-2.0
"""Reference closure of files to be deleted (plan 18 S1).

Usage: python3 -I scripts/ref_closure.py [--path-map hw/kicad/path-map.tsv] <path>...

For each given path, every tracked file that names it (by repository path, by file name, or, for
a Python module, by `import`/`from` of the module) is listed and sorted into one class by its path:
  a  code, tests and configuration (*.py, *.sh, *.yml, *.toml, .gitignore)  -> edit before deleting
  b  controlled texts (docs/requirements, docs/decisions, docs/risk)         -> never edited; the
     deleted path must have a row in the path map
  c  other live text (*.md, *.yaml, *.txt, *.json)                          -> edit before deleting
  d  historical records (journal, reviews, reports, plans, sourcing snapshots, CHANGELOG,
     hw/sim/analysis-*.md)
  e  frozen test fixtures (**/tests/data/**)
Any other file type is class "?" and stops the deletion.
Exit codes: 0 the closure holds only classes a to e and every class b path is in the path map;
1 otherwise; 2 usage error.
"""

from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = (
    "docs/journal/*",
    "docs/reviews/*",
    "docs/verification/reports/*",
    "sourcing/snapshots/*",
    "docs/plans/*",
    "CHANGELOG.md",
    "hw/sim/analysis-*.md",
)
CONTROLLED = (
    "docs/requirements/*",
    "docs/decisions/*",
    "docs/risk/*",
    # plan 20 S3: the other texts that a refactor does not edit (approved procedures, records)
    "docs/verification/test-cases-*.md",
    "docs/standards/*",
    "docs/regulatory/*",
    "docs/process/*",
)
CODE_SUFFIXES = (".py", ".sh", ".yml", ".toml")
TEXT_SUFFIXES = (".md", ".yaml", ".txt", ".json")


@dataclass(frozen=True)
class Hit:
    cls: str
    path: str
    line: int
    target: str


def classify(path: str) -> str:
    """Class of a referring file, by its repository path alone."""
    if "/tests/data/" in f"/{path}":
        return "e"
    if any(fnmatch.fnmatch(path, pat) for pat in HISTORICAL):
        return "d"
    if any(fnmatch.fnmatch(path, pat) for pat in CONTROLLED):
        return "b"
    if path.endswith(CODE_SUFFIXES) or Path(path).name == ".gitignore":
        return "a"
    if path.endswith(TEXT_SUFFIXES):
        return "c"
    return "?"


def patterns(target: str) -> list[str]:
    """Extended regular expressions that name `target`.

    Its full path and its last two path parts, with a boundary after them (so `x/board` does not
    match `x/board-p1`); for a file also its file name, and for a Python module its import.
    """
    end = r"($|[^A-Za-z0-9_-])"
    start = r"(^|[^A-Za-z0-9_.-])"
    path = target.rstrip("/")
    parts = path.split("/")
    pats = [re.escape(path) + end]
    if len(parts) > 2:  # noqa: PLR2004  the last two parts are a separate, shorter pattern
        pats.append(start + re.escape("/".join(parts[-2:])) + end)
    if not target.endswith("/"):
        pats.append(start + re.escape(parts[-1]) + end)
        if target.endswith(".py"):
            pats.append(rf"(import|from) +{re.escape(Path(target).stem)}\b")
    return pats


def load_path_map(path: Path) -> list[tuple[str, str]]:
    """Rows (old prefix, new prefix or deleted@<sha>) of the tab-separated path map; # comments."""
    if not path.exists():
        return []
    rows = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            old, new = line.split("\t", 1)
            rows.append((old, new))
    return rows


def mapped(target: str, rows: list[tuple[str, str]]) -> bool:
    return any(target == old or target.startswith(old.rstrip("/") + "/") for old, _ in rows)


def grep(pattern: str) -> list[tuple[str, int]]:
    out = subprocess.run(
        ["git", "grep", "-nE", pattern],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    hits = []
    for ln in out.splitlines():
        path, num, _ = ln.split(":", 2)
        hits.append((path, int(num)))
    return hits


def closure(targets: list[str]) -> list[Hit]:
    deleted = {t.rstrip("/") for t in targets}
    hits: dict[tuple[str, int, str], Hit] = {}
    for target in targets:
        for pat in patterns(target):
            for path, num in grep(pat):
                if path in deleted or any(path.startswith(d + "/") for d in deleted):
                    continue
                key = (path, num, target)
                hits[key] = Hit(classify(path), path, num, target)
    return sorted(hits.values(), key=lambda h: (h.cls, h.path, h.line, h.target))


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    map_path = ROOT / "hw" / "kicad" / "path-map.tsv"
    if args[:1] == ["--path-map"]:
        if len(args) < 2:  # noqa: PLR2004  option and its value
            return 2
        map_path = Path(args[1])
        args = args[2:]
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    rows = load_path_map(map_path)
    hits = closure(args)
    bad = 0
    for h in hits:
        note = ""
        if h.cls == "?":
            note = "  <- unknown file type: stops the deletion"
            bad += 1
        elif h.cls == "b" and not mapped(h.target, rows):
            note = "  <- controlled text: the target needs a path-map row"
            bad += 1
        print(f"{h.cls} {h.path}:{h.line}: {h.target}{note}")
    counts = {c: sum(1 for h in hits if h.cls == c) for c in "abcde?"}
    print("ref_closure: " + ", ".join(f"{c}={n}" for c, n in counts.items()) + f"; problems={bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
