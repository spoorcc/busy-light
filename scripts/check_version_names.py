# SPDX-License-Identifier: Apache-2.0
"""Version labels in live names (process s.9 naming rule; plan 20 section 4.2).

Rules (patterns in scripts/version_names.toml): VN-01 a file path carries a label of VN-02 to
VN-05; VN-02 P1 as the board stage; VN-03 a revision label; VN-04 a profile name; VN-05 a name of
the plan 18 S2 layout. VN-00: an entry of the allow list that matches no finding (a stale entry).

Path scope: every tracked file except the historical and controlled folders. Content scope: code
and configuration under scripts/, hw/kicad/gen/, hw/kicad/sim/, hw/kicad/tests/ (not data/),
hw/sim/scripts/, mech/ and .github/, the root *.toml, four READMEs and the skills. Not linted:
docs/** content, hw/evidence/**, sw/, owner-only files, generated lock files, binary files.
Before matching, a `git show <sha>:<path>` span is removed (it names a file at an old commit).

Allow list scripts/version-names-allow.txt: `<path glob> TAB <regex on the line> TAB <reason>`.
A VN-01 finding has the path as its line.

Usage: python3 -I scripts/check_version_names.py
Output: `path:line: VN-nn message`. Exit 0 clean, 1 findings, 2 usage error or no git.
"""

from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES_FILE = "scripts/version_names.toml"
ALLOW_FILE = "scripts/version-names-allow.txt"
ALLOW_FIELDS = 3

PATH_EXCLUDE = (
    "docs/journal/*",
    "docs/reviews/*",
    "docs/plans/*",
    "docs/requirements/*",
    "docs/decisions/*",
    "docs/risk/*",
    "hw/kicad/tests/data/*",
)
REPORTS = "docs/verification/reports/"
CONTENT_DIRS = (
    "scripts/",
    "hw/kicad/gen/",
    "hw/kicad/sim/",
    "hw/kicad/tests/",
    "hw/sim/scripts/",
    "mech/",
    ".github/",
)
CONTENT_SUFFIXES = (".py", ".sh", ".yml", ".yaml", ".toml", ".json", ".txt")
CONTENT_FILES = (
    "README.md",
    "hw/kicad/README.md",
    "hw/kicad/board/README.md",
    "mech/analysis/README.md",
)
CONTENT_EXCLUDE = (
    RULES_FILE,  # the lint's own rules and allow list hold the labels
    ALLOW_FILE,
    "hw/kicad/tests/data/*",
    "sourcing/waivers/fab_owner_waivers.txt",
    "sourcing/waivers/fab_missing_lcsc.txt",
    "scripts/hwq/policy/*.json",
    "*package-lock.json",
    "*.lock",
)
GIT_SHOW = re.compile(r"git show [0-9a-f]{7,40}[~^0-9]*:\S+")


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    patterns: tuple[re.Pattern[str], ...]

    def search(self, text: str) -> bool:
        return any(p.search(text) for p in self.patterns)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    text: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.rule} {self.text}"


@dataclass(frozen=True)
class Allow:
    glob: str
    regex: re.Pattern[str]
    reason: str
    line: int

    def covers(self, f: Finding) -> bool:
        return fnmatch.fnmatch(f.path, self.glob) and self.regex.search(f.text) is not None


def load_rules(path: Path) -> list[Rule]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        Rule(r["id"], r["label"], tuple(re.compile(p) for p in r["patterns"])) for r in data["rule"]
    ]


def load_allow(path: Path) -> list[Allow]:
    out: list[Allow] = []
    if not path.is_file():
        return out
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        parts = raw.split("\t")
        if len(parts) != ALLOW_FIELDS or not parts[2].strip():
            raise ValueError(f"{path}:{n}: want <path glob> TAB <regex> TAB <reason>")
        out.append(Allow(parts[0], re.compile(parts[1]), parts[2], n))
    return out


def path_in_scope(rel: str) -> bool:
    if rel.startswith(REPORTS):
        return rel.startswith(REPORTS + "images/")
    return not any(fnmatch.fnmatch(rel, g) for g in PATH_EXCLUDE)


def content_in_scope(rel: str) -> bool:
    if any(fnmatch.fnmatch(rel, g) for g in CONTENT_EXCLUDE):
        return False
    if rel in CONTENT_FILES:
        return True
    if rel.startswith(".claude/skills/") and rel.endswith(".md"):
        return True
    if "/" not in rel and rel.endswith(".toml"):
        return True
    return rel.startswith(CONTENT_DIRS) and rel.endswith(CONTENT_SUFFIXES)


def is_binary(data: bytes) -> bool:
    return b"\0" in data[:8192]


def scan_text(rel: str, text: str, rules: list[Rule]) -> list[Finding]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        clean = GIT_SHOW.sub("", line)
        for rule in rules:
            if rule.search(clean):
                out.append(Finding(rel, n, rule.id, line.strip()))
    return out


def scan_path(rel: str, rules: list[Rule]) -> list[Finding]:
    return [Finding(rel, 0, "VN-01", rel)] if any(r.search(rel) for r in rules) else []


def tracked(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True
    ).stdout
    return sorted(p for p in out.split("\0") if p)


def check(root: Path) -> list[Finding]:
    rules = load_rules(root / RULES_FILE)
    allow = load_allow(root / ALLOW_FILE)
    found: list[Finding] = []
    for rel in tracked(root):
        if path_in_scope(rel):
            found += scan_path(rel, rules)
        path = root / rel
        if not content_in_scope(rel) or not path.is_file():
            continue
        data = path.read_bytes()
        if is_binary(data):
            continue
        found += scan_text(rel, data.decode("utf-8", errors="replace"), rules)
    kept = [f for f in found if not any(a.covers(f) for a in allow)]
    for a in allow:
        if not any(a.covers(f) for f in found):
            kept.append(Finding(ALLOW_FILE, a.line, "VN-00", f"stale allow entry: {a.glob}"))
    return kept


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        found = check(ROOT)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"check_version_names: git ls-files failed: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"check_version_names: {exc}", file=sys.stderr)
        return 2
    for f in found:
        print(f.render())
    print(f"check_version_names: {len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
