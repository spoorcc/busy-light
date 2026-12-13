# SPDX-License-Identifier: Apache-2.0
"""The old product name in live files (plan 25 section 4.2).

Rules (patterns and scope in scripts/product_name.toml): PN-01 the old name in the content of a
tracked file; PN-02 the old name in a tracked path; PN-00 an allow entry that matches no finding
(a stale entry; not reported with --paths).

The phrase "busy light" (with a space) names the first use case. It is allowed on a line that
carries the marker "use case" and in the soft files of the config. Files are read as UTF-8 text
(an SVG is text); a file with a NUL byte is skipped. Accepted and Superseded ADRs are immutable
and are skipped; a Proposed ADR is checked.

Usage: python3 -I scripts/check_product_name.py [--paths PATH ...]
Output: `path:line: PN-nn text`. Exit 0 clean, 1 findings, 2 usage error or no git.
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
CONFIG = "scripts/product_name.toml"
ADR_STATUS = re.compile(r"^\s*-\s*\*\*Status:\*\*\s*\**\s*(Accepted|Superseded)", re.IGNORECASE)
ADR_HEAD_LINES = 20
USAGE_ERROR = 2
PATHS_ARGS_MIN = 2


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

    def covers(self, f: Finding) -> bool:
        return fnmatch.fnmatch(f.path, self.glob) and self.regex.search(f.text) is not None


@dataclass(frozen=True)
class Config:
    hard: tuple[re.Pattern[str], ...]
    soft: tuple[re.Pattern[str], ...]
    marker: str
    soft_files: tuple[str, ...]
    exclude: tuple[str, ...]
    allow: tuple[Allow, ...]


def load_config(path: Path) -> Config:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    allow = []
    for entry in data.get("allow", []):
        if not str(entry.get("reason", "")).strip():
            raise ValueError(f"{path}: allow entry {entry.get('glob')!r} has no reason")
        allow.append(Allow(entry["glob"], re.compile(entry["regex"]), entry["reason"]))
    scope = data["scope"]
    return Config(
        tuple(re.compile(p) for p in data["patterns"]["hard"]),
        tuple(re.compile(p) for p in data["patterns"]["soft"]),
        scope["marker"].lower(),
        tuple(scope["soft_files"]),
        tuple(scope["exclude"]),
        tuple(allow),
    )


def excluded(rel: str, cfg: Config) -> bool:
    return any(fnmatch.fnmatch(rel, g) for g in cfg.exclude)


def immutable_adr(rel: str, text: str) -> bool:
    """An Accepted or Superseded ADR is immutable (process section 6)."""
    if not (rel.startswith("docs/decisions/ADR-") and rel.endswith(".md")):
        return False
    return any(ADR_STATUS.search(line) for line in text.splitlines()[:ADR_HEAD_LINES])


def scan_line(rel: str, line: str, cfg: Config) -> bool:
    """True when the line is a finding."""
    if any(p.search(line) for p in cfg.hard):
        return True
    if any(p.search(line) for p in cfg.soft):
        return rel not in cfg.soft_files and cfg.marker not in line.lower()
    return False


def scan_text(rel: str, text: str, cfg: Config) -> list[Finding]:
    return [
        Finding(rel, n, "PN-01", line.strip())
        for n, line in enumerate(text.splitlines(), 1)
        if scan_line(rel, line, cfg)
    ]


def scan_path(rel: str, cfg: Config) -> list[Finding]:
    hit = any(p.search(rel) for p in cfg.hard) or any(p.search(rel) for p in cfg.soft)
    return [Finding(rel, 0, "PN-02", rel)] if hit else []


def tracked(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True
    ).stdout
    return sorted(p for p in out.split("\0") if p)


def in_paths(rel: str, paths: list[str]) -> bool:
    return not paths or any(
        rel == p.rstrip("/") or rel.startswith(p.rstrip("/") + "/") for p in paths
    )


def check(root: Path, paths: list[str] | None = None) -> list[Finding]:
    cfg = load_config(root / CONFIG)
    paths = paths or []
    found: list[Finding] = []
    for rel in tracked(root):
        if excluded(rel, cfg) or not in_paths(rel, paths):
            continue
        file = root / rel
        if not file.is_file():
            continue
        data = file.read_bytes()
        if b"\0" in data[:8192]:
            found += scan_path(rel, cfg)
            continue
        text = data.decode("utf-8", errors="replace")
        if immutable_adr(rel, text):
            continue
        found += scan_path(rel, cfg) + scan_text(rel, text, cfg)
    kept = [f for f in found if not any(a.covers(f) for a in cfg.allow)]
    if not paths:
        kept += [
            Finding(CONFIG, 0, "PN-00", f"stale allow entry: {a.glob} {a.regex.pattern}")
            for a in cfg.allow
            if not any(a.covers(f) for f in found)
        ]
    return kept


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    paths: list[str] = []
    if args:
        if args[0] != "--paths" or len(args) < PATHS_ARGS_MIN:
            print(__doc__, file=sys.stderr)
            return USAGE_ERROR
        paths = args[1:]
    try:
        found = check(ROOT, paths)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"check_product_name: git ls-files failed: {exc}", file=sys.stderr)
        return USAGE_ERROR
    except (ValueError, KeyError, tomllib.TOMLDecodeError) as exc:
        print(f"check_product_name: bad config: {exc}", file=sys.stderr)
        return USAGE_ERROR
    for f in found:
        print(f.render())
    print(f"check_product_name: {len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
