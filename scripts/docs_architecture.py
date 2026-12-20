#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Architecture pages of the documentation site (plan 28).

The sources are docs/architecture/blocks.md (the ARCH-nnn entries) and docs/decisions/ADR-*.md (the
title and the status line). Nothing is typed twice: this module writes

* docs/site/_generated/architecture-blocks.md     one table of the ARCH-nnn entries, each Related
                                                 ADR linked to its record in the repository;
* docs/site/_generated/architecture-decisions.md one table of the ADR records with their status.

The output is generated, never edited by hand. The generated files are committed, as the other
pages in docs/site/_generated are.

Usage: python3 -I scripts/docs_architecture.py [--root DIR]     (exit 0 written, 2 missing source)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXIT_MISSING = 2

BLOCK_RE = re.compile(r"^### (ARCH-\d{3}) (.+)$")
FIELD_RE = re.compile(r"^- \*\*(Domain|Related|Description):\*\* (.*)$")
ADR_ID_RE = re.compile(r"\bADR-(\d{4})\b")
ADR_FILE_RE = re.compile(r"^ADR-(\d{4})-.*\.md$")
ADR_TITLE_RE = re.compile(r"^# ADR-\d{4}: (.+)$", re.MULTILINE)
ADR_STATUS_RE = re.compile(r"^- \*\*Status:\*\* (.+)$", re.MULTILINE)
# The keyword of a status line, with "by ADR-nnnn" when the record is superseded.
STATE_RE = re.compile(r"^(Proposed|Accepted|Draft|In Review|Approved|Rejected|Withdrawn|"
                      r"Superseded)(?: by ADR-\d{4})?")


def cell(text: str) -> str:
    """A table cell: no line break and no column separator inside it."""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def parse_blocks(text: str) -> list[dict[str, str]]:
    blocks: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in text.splitlines():
        head = BLOCK_RE.match(line)
        if head:
            current = {"id": head.group(1), "title": head.group(2).strip(), "Domain": "",
                       "Related": "", "Description": ""}
            blocks.append(current)
            continue
        field = FIELD_RE.match(line)
        if field and current is not None:
            current[field.group(1)] = field.group(2).strip()
    return blocks


def adr_files(decisions: Path) -> dict[str, str]:
    """ADR number (four digits) to the file name in docs/decisions."""
    found: dict[str, str] = {}
    for path in sorted(decisions.glob("ADR-*.md")):
        m = ADR_FILE_RE.match(path.name)
        if m:
            found[m.group(1)] = path.name
    return found


def link_adrs(text: str, files: dict[str, str]) -> str:
    def repl(m: re.Match[str]) -> str:
        name = files.get(m.group(1))
        if name is None:
            return m.group(0)
        return f"[{m.group(0)}](repo:docs/decisions/{name})"

    return ADR_ID_RE.sub(repl, text)


def blocks_page(blocks: list[dict[str, str]], files: dict[str, str]) -> str:
    lines = [
        "| ID | Element | Domain | Related | Description |",
        "|----|---------|--------|---------|-------------|",
    ]
    for b in blocks:
        lines.append("| {} | {} | {} | {} | {} |".format(
            cell(b["id"]), cell(b["title"]), cell(b["Domain"]),
            cell(link_adrs(b["Related"], files)), cell(b["Description"])))
    return "\n".join(lines) + "\n"


def decisions_page(decisions: Path) -> str:
    lines = [
        "| Record | Status |",
        "|--------|--------|",
    ]
    for path in sorted(decisions.glob("ADR-*.md")):
        if not ADR_FILE_RE.match(path.name):
            continue
        text = path.read_text(encoding="utf-8")
        title = ADR_TITLE_RE.search(text)
        status = ADR_STATUS_RE.search(text)
        adr_id = path.name[:8]
        name = title.group(1).strip() if title else path.stem
        state = status.group(1).strip() if status else ""
        keyword = STATE_RE.match(state)
        short = keyword.group(0) if keyword else (state[:40] or "not stated")
        label = f"[{adr_id}: {name}](repo:docs/decisions/{path.name})"
        lines.append(f"| {cell(label)} | {cell(short)} |")
    return "\n".join(lines) + "\n"


def generate(root: Path = ROOT) -> None:
    """Writes the two architecture pages under docs/site/_generated. Called by docs/site/conf.py."""
    blocks_md = root / "docs" / "architecture" / "blocks.md"
    decisions = root / "docs" / "decisions"
    if not blocks_md.is_file() or not decisions.is_dir():
        raise FileNotFoundError(f"architecture sources missing under {root}")
    blocks = parse_blocks(blocks_md.read_text(encoding="utf-8"))
    if not blocks:
        raise ValueError(f"no ARCH entries found in {blocks_md}")
    out = root / "docs" / "site" / "_generated"
    out.mkdir(parents=True, exist_ok=True)
    (out / "architecture-blocks.md").write_text(
        blocks_page(blocks, adr_files(decisions)), encoding="utf-8")
    (out / "architecture-decisions.md").write_text(decisions_page(decisions), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        generate(args.root)
    except (FileNotFoundError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return EXIT_MISSING
    print("architecture pages written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
