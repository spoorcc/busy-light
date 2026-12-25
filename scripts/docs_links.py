#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""What the project knows about each fitted part, joined at each site build (SYS-054, HW-008).

Nobody types a link. The joining key is the manufacturer part number (MPN), which the part record,
the evidence file and the running text have already:

  sourcing/avl/<line>.yaml       the BOM line; its file name is the ID of the line
  hw/evidence/parts/<key>.yaml   the longest MPN that starts the MPN of the record is the match
  docs/requirements, docs/decisions, docs/risk, docs/verification
                                 an entry belongs to a part when its text has the name of the part

The names and addresses are in docs/contributing/documents.md ("Names and links"). In the other
direction, link_generated() turns each part name in the generated copies into a link to the part.
"""

from __future__ import annotations

import functools
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_registers as registers  # noqa: E402
import docs_requirement_refs as refs  # noqa: E402
import docs_trace as trace  # noqa: E402

ROOT = registers.ROOT
KINDS = {
    "requirements": "Requirements",
    "decisions": "Decisions",
    "risks": "Risks",
    "tests": "Tests",
}
# designator letters of parts that must have datasheet facts: chips, LEDs, protection, switch, plug
NEEDS_EVIDENCE = re.compile(r"^(U|D|TVS|SW|J)\d+$")
GENERATED = {"requirements": "..", "tests": ".."}  # folder -> way back to the reference pages


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    url: str  # from the reference pages; `repo:` stands for a file of the repository
    text: str


def evidence_key(mpn: str) -> str:
    """The evidence file of a part: the longest part name in the register that starts the MPN."""
    found = {
        i.key: len(i.mpn)
        for i in registers.part_infos().values()
        if " " not in i.mpn and mpn.split(",", maxsplit=1)[0].startswith(i.mpn.split(",")[0])
    }
    best = [k for k, n in found.items() if n == max(found.values())]
    if len(best) > 1:
        raise ValueError(f"{mpn}: more than one evidence file matches: {', '.join(best)}")
    return best[0] if best else ""


def part_names(mpn: str) -> set[str]:
    """The names of a part in running text: its MPN, and the shorter MPN of its evidence file."""
    names = {mpn.split(",", maxsplit=1)[0]}
    key = evidence_key(mpn)
    if key:
        names.add(registers.part_infos()[key].mpn.split(",")[0])
        if mpn.startswith(key):
            names.add(key)
    return names


def _sections(path: Path, head: re.Pattern[str]) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    return {m.group(1): m.group(2) + block for m, block in trace._parts(text, head)}


@functools.cache
def entries() -> dict[str, tuple[Entry, ...]]:
    """Every entry of the four kinds that is in force; a superseded one is left out."""
    req_text: dict[str, str] = {}
    for name in trace.REQ_FILES:
        req_text |= _sections(trace.REQ_SRC / name, trace.REQ_HEAD)
    tc_text: dict[str, str] = {}
    for name in trace.TC_FILES:
        tc_text |= _sections(trace.TC_SRC / name, trace.TC_HEAD)
    risk_text = _sections(registers.RISK_SRC, registers.RISK_HEADING)
    risk_urls = registers.risk_urls(".")
    decisions = []
    for path in sorted((ROOT / "docs" / "decisions").glob("ADR-*.md")):
        text = path.read_text(encoding="utf-8")
        number, _, title = text.split("\n", 1)[0].lstrip("# ").partition(":")
        if "- **Status:** Superseded" not in text:
            url = f"repo:docs/decisions/{path.name}"
            decisions.append(Entry(number, title.strip(), url, text))
    return {
        "requirements": tuple(
            Entry(r.id, r.title, f"requirements/{r.href}", req_text[r.id])
            for r in trace.requirements().values()
            if r.status != "superseded"
        ),
        "decisions": tuple(decisions),
        "risks": tuple(
            Entry(r.rid, r.title, risk_urls[r.rid].replace(".md#", ".html#"), risk_text[r.rid])
            for r in registers.risks()
        ),
        "tests": tuple(
            Entry(c.id, c.title, f"tests/{c.page}.html#{c.anchor}", tc_text[c.id])
            for c in trace.cases().values()
        ),
    }


@functools.cache
def records(mpn: str) -> dict[str, tuple[Entry, ...]]:
    """The entries of each kind whose text names the part."""
    pattern = registers.claim_pattern(sorted(part_names(mpn)))
    return {
        kind: tuple(e for e in found if pattern.search(e.text)) for kind, found in entries().items()
    }


def facts(mpn: str) -> tuple[int, int]:
    """The number of datasheet facts of a part, and how many of them are not verified."""
    key = evidence_key(mpn)
    rows = [c for c in registers.claims() if key and c.part == key]
    return len(rows), sum(c.status != "verified" for c in rows)


def missing(lines: Iterable[tuple[str, list[str], str]]) -> list[str]:
    """BOM lines (ID, references, MPN) that must have datasheet facts and have none."""
    return [
        f"{stem}: {mpn} has no file in hw/evidence/parts"
        for stem, refs, mpn in lines
        if any(NEEDS_EVIDENCE.match(r) for r in refs) and not evidence_key(mpn)
    ]


def link_parts(text: str, names: dict[str, str], base: str) -> str:
    """Each part name in running text links to its line on the parts page."""
    urls = {n: f"evidence:{base}/parts.html#part-{stem}" for n, stem in names.items()}
    return refs.link_text(text, urls, registers.claim_pattern(sorted(urls)))


def link_generated(names: dict[str, str], out: Path) -> None:
    """The generated requirement, test and risk copies, with a link at each part name."""
    pages = [(p, base) for folder, base in GENERATED.items() for p in (out / folder).glob("*.md")]
    pages = [(p, b) for p, b in pages if not p.name.startswith("overview-")]
    pages.append((out / "registers" / "risk-register.md", "."))
    for path, base in pages:
        text = path.read_text(encoding="utf-8")
        path.write_text(link_parts(text, names, base), encoding="utf-8")
