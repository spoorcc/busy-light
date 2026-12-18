#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Requirement references on the documentation site (plan 28, SYS-054).

Every page of docs/site/ that covers requirements ends with a block that lists them, each with
its title and a link to its entry on the requirement pages. The list is the IDs the page already
names plus the mapping below (topics that a page explains but does not name by ID). The block sits
between two markers, so it is replaced at each run and never duplicated.

Usage:
  python3 -I scripts/docs_requirement_refs.py          write the blocks
  python3 -I scripts/docs_requirement_refs.py --check  exit 1 when a block is missing or out of date
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "site"
REQ_DIR = SITE / "reference" / "requirements"
TEST_DIR = SITE / "reference" / "tests"
SRC = ROOT / "docs" / "requirements"

START = "<!-- requirements:start -->"
END = "<!-- requirements:end -->"
ID = re.compile(r"\b((?:NEED|SYS|SW|HW|MECH)-\d{3})\b")
HEADING = re.compile(r"^#{2,4} +((?:NEED|SYS|SW|HW|MECH)-\d{3})\b(.*)$", re.M)

# topic pages: requirements the page explains without naming them (path relative to docs/site)
MAP: dict[str, list[str]] = {
    "explanation/button.md": ["SYS-017", "HW-007", "MECH-010", "MECH-011", "MECH-012", "MECH-013"],
    "explanation/led-data.md": ["HW-002", "NEED-003"],
    "explanation/led-ring.md": ["HW-001", "NEED-003", "SYS-001", "MECH-015"],
    "explanation/power.md": ["SYS-020", "HW-004", "HW-013", "HW-014", "HW-015"],
    "explanation/processor.md": ["SYS-024", "SYS-025", "SYS-026"],
    "explanation/supply-detection.md": ["HW-020", "HW-021", "SW-009"],
    "explanation/system.md": [
        "SYS-001",
        "SYS-002",
        "SYS-003",
        "SYS-006",
        "NEED-004",
        "NEED-005",
        "NEED-006",
    ],
    "explanation/test-and-assembly.md": [
        "HW-006",
        "HW-008",
        "HW-009",
        "SYS-022",
        "SYS-023",
        "NEED-010",
    ],
    "explanation/usb-input.md": ["HW-003", "HW-010", "HW-020", "HW-025", "SW-008"],
    "explanation/radio-and-antenna.md": ["NEED-001", "SYS-038", "HW-005", "HW-018", "MECH-003"],
    "explanation/housing.md": [
        "NEED-013",
        "NEED-014",
        "NEED-022",
        "SYS-028",
        "MECH-001",
        "MECH-002",
        "MECH-003",
        "MECH-004",
        "MECH-005",
        "MECH-006",
        "MECH-007",
        "MECH-009",
        "MECH-015",
    ],
    "explanation/security.md": [
        "NEED-017",
        "NEED-019",
        "SYS-012",
        "SYS-013",
        "SYS-016",
        "SYS-027",
        "SYS-029",
        "SYS-034",
        "SYS-035",
        "SYS-039",
        "SYS-043",
        "MECH-006",
    ],
    "explanation/regulatory.md": ["NEED-011", "NEED-012", "SYS-044", "SYS-045", "SYS-049"],
    "reference/test-points.md": ["HW-006"],
    "reference/processor-pins.md": ["HW-006", "SYS-023"],
    "reference/project-status.md": [],
}


def slug(heading: str) -> str:
    """The anchor of a heading as the site builds it: lower case, no punctuation, hyphens."""
    s = re.sub(r"[^\w\s-]", "", heading.lower()).strip()
    return re.sub(r"\s+", "-", s)


def requirements(src: Path = SRC) -> dict[str, tuple[str, str, str]]:
    """ID -> (title, requirement page file name, anchor on that page)."""
    pages = {
        "needs.md": "needs",
        "system.md": "system",
        "sw.md": "software",
        "hw.md": "hardware",
        "mech.md": "mechanics",
    }
    found: dict[str, tuple[str, str, str]] = {}
    for name, page in pages.items():
        for m in HEADING.finditer((src / name).read_text(encoding="utf-8")):
            rid, rest = m.group(1), m.group(2).strip()
            title = f"{rid} {rest}".strip()
            found[rid] = (rest, f"{page}.md", slug(title))
    return found


def page_ids(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    text = text.split(START)[0]  # the block itself is not a mention
    return sorted(set(ID.findall(text)))


def block(page: Path, reqs: dict[str, tuple[str, str, str]], ids: list[str]) -> str:
    base = os.path.relpath(REQ_DIR, page.parent).replace(os.sep, "/")
    lines = [
        START,
        "",
        "## Requirements",
        "",
        "The requirements this page covers. Their text is on the [requirement pages]"
        f"({base}/index.md).",
        "",
    ]
    for rid in ids:
        title, file, anchor = reqs[rid]
        lines.append(f"- [{rid}]({base}/{file}#{anchor}) {title}")
    lines += ["", END, ""]
    return "\n".join(lines)


def all_table(reqs: dict[str, tuple[str, str, str]]) -> str:
    """The general requirements page: every requirement, its title and its entry."""
    rows = ["| Requirement | Title |", "|---|---|"]
    for rid in sorted(reqs, key=lambda i: (i.split("-")[0], int(i.rsplit("-", 1)[1]))):
        title, file, anchor = reqs[rid]
        rows.append(f"| [{rid}]({file}#{anchor}) | {title} |")
    return "\n".join(rows) + "\n"


def targets(reqs: dict[str, tuple[str, str, str]]) -> dict[Path, list[str]]:
    out: dict[Path, list[str]] = {}
    for page in sorted(SITE.rglob("*.md")):
        if "_generated" in page.parts or page.parent in (REQ_DIR, TEST_DIR):
            continue
        rel = page.relative_to(SITE).as_posix()
        ids = set(page_ids(page)) | set(MAP.get(rel, []))
        ids = {i for i in ids if i in reqs}
        if ids:
            out[page] = sorted(ids, key=lambda i: (i.split("-")[0], int(i.rsplit("-", 1)[1])))
    return out


# not running text: code spans, links (text and target), HTML tags
SKIP = re.compile(r"(`[^`\n]*`|\[[^\]\n]*\]\([^)\n]*\)|<[^>\n]*>)")


def linkify(text: str, page: Path, reqs: dict[str, tuple[str, str, str]]) -> str:
    """Each requirement ID in running text becomes a link to its entry.

    Code, links and headings are left as they are.
    """
    base = os.path.relpath(REQ_DIR, page.parent).replace(os.sep, "/")
    return linkify_in(text, base, reqs)


def linkify_in(text: str, base: str, reqs: dict[str, tuple[str, str, str]]) -> str:
    """As linkify, with the link base given: the folder of the requirement pages, relative to
    the document the text is shown in."""
    urls = {rid: f"{base}/{file}#{anchor}" for rid, (_, file, anchor) in reqs.items()}
    return link_text(text, urls, ID)


def link_text(text: str, urls: dict[str, str], pattern: re.Pattern[str]) -> str:
    """Each ID that matches pattern and has a target in urls becomes a link to it.

    Code, links and headings are left as they are.
    """
    out = []
    for line in text.split("\n"):
        if line.lstrip().startswith("#"):
            out.append(line)
            continue
        pos = 0
        pieces = []
        for m in SKIP.finditer(line):
            pieces.append(_link_ids(line[pos : m.start()], urls, pattern))
            pieces.append(m.group(0))
            pos = m.end()
        pieces.append(_link_ids(line[pos:], urls, pattern))
        out.append("".join(pieces))
    return "\n".join(out)


def _link_ids(fragment: str, urls: dict[str, str], pattern: re.Pattern[str]) -> str:
    def repl(m: re.Match[str]) -> str:
        rid = m.group(1)
        if rid not in urls:
            return str(m.group(0))
        return f"[{rid}]({urls[rid]})"

    return pattern.sub(repl, fragment)


def apply(
    page: Path, text: str, new_block: str, reqs: dict[str, tuple[str, str, str]] | None = None
) -> str:
    head, tail = text, ""
    if START in text:
        head, rest = text.split(START, 1)
        tail = rest.split(END, 1)[1] if END in rest else ""
    if reqs is not None:
        head = linkify(head, page, reqs)
    return head.rstrip("\n") + "\n\n" + new_block + tail.lstrip("\n")


def run(check: bool) -> int:
    reqs = requirements()
    stale = []
    for page, ids in targets(reqs).items():
        new = block(page, reqs, ids)
        text = page.read_text(encoding="utf-8")
        updated = apply(page, text, new, reqs)
        if check:
            if updated != text:
                stale.append(page.relative_to(ROOT).as_posix())
        elif updated != text:
            page.write_text(updated, encoding="utf-8")
    if check and stale:
        print("requirement references out of date:", *stale, sep="\n  ")
        return 1
    print("requirement references:", "up to date" if check else "written")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    return run(ap.parse_args().check)


if __name__ == "__main__":
    sys.exit(main())
