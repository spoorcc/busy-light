#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The risk register and the evidence register on the documentation site (plan 28, SYS-054).

The sources are docs/risk/risk-register.md (the risks) and hw/evidence/parts/*.yaml (the evidence
claims). At each build generate() copies them into docs/site/_generated/registers/, so a risk or a
claim is never typed twice. The copies hold no vendor quotation: a claim shows its value, its
condition, its status and the page of its document, never the quote (ADR-0015).

Every risk ID (RISK-nnn) and every claim ID (for example TPS3808G01.vit_ref) that the site names in
running text becomes a link to its entry. link_all() makes the links; link_pages() writes them into
the hand-written pages, and --check fails when a page is out of date or names an unknown risk.

Usage:
  python3 -I scripts/docs_registers.py          write the links into the hand-written site pages
  python3 -I scripts/docs_registers.py --check  exit 1 when a page is out of date
                                                or a risk is unknown
"""

from __future__ import annotations

import argparse
import functools
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_requirement_refs as refs  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "site"
REFERENCE = SITE / "reference"
OUT = SITE / "_generated" / "registers"
QUOTE_MIN = 40  # a quoted phrase at least this long is not repeated in the register
RISK_SRC = ROOT / "docs" / "risk" / "risk-register.md"
EVIDENCE_SRC = ROOT / "hw" / "evidence" / "parts"

RISK_PAGE = "risk-register.md"
EVIDENCE_PAGE = "evidence-register.md"
RISK_ID = re.compile(r"\b(RISK-\d{3})\b")
RISK_HEADING = re.compile(r"^### +(RISK-\d{3})\b(.*)$", re.M)
RISK_ENTRY = re.compile(r"(?m)^(?=### +RISK-\d{3}\b)")
INITIAL = re.compile(r"\*\*Initial risk:\*\* (\d+)")
STATUS = re.compile(r"^- \*\*Status:\*\* (.+)$", re.M)

# hand-written pages that are not scanned: generated text, circuit code, tests and assets
SKIP_DIRS = {"_generated", "circuits", "browser_tests", "_prototype", "_static", "_art"}


@dataclass(frozen=True)
class Risk:
    rid: str
    title: str
    initial: str
    status: str


def short_status(text: str) -> str:
    """The status word of a risk, without the owner, the date or the explanation after it."""
    return re.split(r" \(|;|,", text, maxsplit=1)[0].strip()


def risk_anchor(rid: str, title: str) -> str:
    return refs.slug(f"{rid} {title}".strip())


def claim_anchor(cid: str) -> str:
    return "claim-" + re.sub(r"[^a-z0-9]+", "-", cid.lower()).strip("-")


@functools.cache
def risks(src: Path = RISK_SRC) -> tuple[Risk, ...]:
    text = src.read_text(encoding="utf-8")
    out = []
    for part in RISK_ENTRY.split(text)[1:]:
        m = RISK_HEADING.match(part)
        if not m:
            continue
        initial = INITIAL.search(part)
        status = STATUS.search(part)
        out.append(
            Risk(
                m.group(1),
                m.group(2).strip(),
                initial.group(1) if initial else "-",
                short_status(status.group(1)) if status else "-",
            )
        )
    ids = [r.rid for r in out]
    if len(ids) != len(set(ids)):
        raise ValueError("risk register: a risk ID is used twice")
    return tuple(out)


def _url(base: str, page: str, anchor: str) -> str:
    target = page if base in ("", ".") else f"{base}/{page}"
    return f"{target}#{anchor}"


def risk_urls(base: str) -> dict[str, str]:
    return {r.rid: _url(base, RISK_PAGE, risk_anchor(r.rid, r.title)) for r in risks()}


# ---- evidence claims -------------------------------------------------------------------------


@dataclass(frozen=True)
class Claim:
    cid: str
    part: str
    mpn: str
    manufacturer: str
    selection: str
    parameter: str
    category: str
    value: str
    condition: str
    source: str
    status: str


def _num(v: object) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


def _cond_value(v: object) -> str:
    if isinstance(v, dict):
        if "value" in v:
            return f"{_num(v['value'])} {v.get('unit', '')}".strip()
        parts = [f"{k} {_num(v[k])}" for k in ("min", "typ", "max") if k in v]
        return ", ".join(parts) + (f" {v['unit']}" if "unit" in v else "")
    return _num(v)


def _words(text: object) -> str:
    return " ".join(str(text).split()).lower()


def _value(c: dict[str, Any]) -> str:
    if "statement" in c:
        # a statement in the words of the document is not shown: the register keeps no quotation
        quote = _words((c.get("source") or {}).get("quote", ""))
        if len(quote) > QUOTE_MIN and quote.rstrip(".") in _words(c["statement"]):
            return "(the statement repeats the document; not shown)"
        return " ".join(str(c["statement"]).split())
    if "formula" in c:
        f = c["formula"]
        return f"{f['expression']} ({f['unit']})"
    if "min" not in c and "typ" not in c and "max" not in c:
        return "-"
    parts = [f"{k} {_num(c[k])}" for k in ("min", "typ", "max") if k in c]
    return ", ".join(parts) + (f" {c['unit']}" if "unit" in c else "")


def _condition(c: dict[str, Any]) -> str:
    cond = c.get("condition") or {}
    return "; ".join(f"{k} {_cond_value(v)}" for k, v in cond.items()) or "-"


@functools.cache
def claims(src: Path = EVIDENCE_SRC) -> tuple[Claim, ...]:
    out: list[Claim] = []
    for path in sorted(src.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        part = data["part"]
        defaults = data.get("defaults") or {}
        titles = {d["id"]: d.get("title", d["id"]) for d in data.get("documents") or []}
        for c in data.get("claims") or []:
            merged = {**defaults, **c}
            src_obj = c.get("source") or {}
            doc = src_obj.get("document", defaults.get("source_document"))
            if merged.get("status") == "source-missing" or not doc:
                where = "no source in hand"
            else:
                where = titles.get(doc, doc)
                if src_obj.get("page"):
                    where = f"{where}, p. {src_obj['page']}"
            out.append(
                Claim(
                    cid=c["id"],
                    part=part["key"],
                    mpn=part["mpn"],
                    manufacturer=part.get("manufacturer", "-"),
                    selection=part.get("selection", "-"),
                    parameter=str(c.get("parameter", "-")),
                    category=str(c.get("category", "-")),
                    value=_value(c),
                    condition=_condition(c),
                    source=where,
                    status=str(merged.get("status", "unverified")),
                )
            )
    ids = [c.cid for c in out]
    if len(ids) != len(set(ids)):
        raise ValueError("evidence register: a claim ID is used twice")
    return tuple(out)


def claim_urls(base: str) -> dict[str, str]:
    # The rows carry plain HTML anchors, which the link check of Sphinx does not know. The link
    # uses the `evidence:` scheme (conf.py) and names the built page, not the source page.
    page = EVIDENCE_PAGE.replace(".md", ".html")
    return {c.cid: "evidence:" + _url(base, page, claim_anchor(c.cid)) for c in claims()}


def claim_pattern(ids: list[str]) -> re.Pattern[str]:
    """Each known claim ID, not as part of a longer name (a word, a dash or a dot-word follows)."""
    alt = "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True))
    return re.compile(r"(?<![\w.\-])(" + alt + r")(?![\w\-])(?!\.\w)")


# ---- rendering -------------------------------------------------------------------------------


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def risk_page(src: Path = RISK_SRC) -> str:
    """The risk register for the site: the summary, then every entry as the register has it."""
    text = src.read_text(encoding="utf-8")
    lines = text.split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    intro, _, rest = "\n".join(lines).lstrip("\n").partition("\n### ")
    items = risks(src)
    counts: dict[str, int] = {}
    for r in items:
        counts[r.status] = counts.get(r.status, 0) + 1
    rows = ["| Risk | Title | Initial risk | Status |", "|---|---|---:|---|"]
    for r in items:
        anchor = risk_anchor(r.rid, r.title)
        rows.append(
            f"| [{r.rid}](#{anchor}) | {_cell(r.title)} | {r.initial} | {_cell(r.status)} |"
        )
    summary = ", ".join(
        f"{n} {k.lower()}" for k, n in sorted(counts.items(), key=lambda kv: -kv[1])
    )
    out = [
        intro.rstrip(),
        "",
        "## Summary",
        "",
        f"{len(items)} risks: {summary}.",
        "",
        *rows,
        "",
        "## Entries",
        "",
        "### " + rest if rest else "",
    ]
    return "\n".join(out).rstrip() + "\n"


def evidence_page(src: Path = EVIDENCE_SRC) -> str:
    items = claims(src)
    by_status: dict[str, int] = {}
    for c in items:
        by_status[c.status] = by_status.get(c.status, 0) + 1
    parts: dict[str, list[Claim]] = {}
    for c in items:
        parts.setdefault(c.part, []).append(c)
    status_line = ", ".join(f"{n} {k}" for k, n in sorted(by_status.items(), key=lambda kv: -kv[1]))
    out = [
        "## Summary",
        "",
        f"{len(items)} claims from {len(parts)} parts: {status_line}.",
        "",
        "| Part | Manufacturer | Selection | Claims |",
        "|---|---|---|---:|",
    ]
    for key, rows in parts.items():
        first = rows[0]
        out.append(
            f"| {_cell(key)} | {_cell(first.manufacturer)} | {_cell(first.selection)} "
            f"| {len(rows)} |"
        )
    out += ["", "## Claims", ""]
    for key, rows in parts.items():
        first = rows[0]
        out += [
            f"### {key}",
            "",
            f"{_cell(first.mpn)}, {_cell(first.manufacturer)}, "
            f"selection: {_cell(first.selection)}.",
            "",
            "| Claim | Parameter | Category | Value | Condition | Source | Status |",
            "|---|---|---|---|---|---|---|",
        ]
        for c in rows:
            anchor = claim_anchor(c.cid)
            out.append(
                f'| <span id="{anchor}"></span>`{c.cid}` | {_cell(c.parameter)} '
                f"| {_cell(c.category)} | {_cell(c.value)} | {_cell(c.condition)} "
                f"| {_cell(c.source)} | {_cell(c.status)} |"
            )
        out.append("")
    return "\n".join(out).rstrip() + "\n"


# ---- links -----------------------------------------------------------------------------------


def link_all(text: str, base: str) -> str:
    """Each risk ID and each claim ID in running text links to its entry, seen from base.

    A risk ID that the register does not hold is an error: a typo would otherwise stay unlinked.
    """
    known = {r.rid for r in risks()}
    unknown = sorted(set(RISK_ID.findall(text)) - known)
    if unknown:
        raise ValueError("unknown risk IDs: " + ", ".join(unknown))
    text = refs.link_text(text, risk_urls(base), RISK_ID)
    ids = [c.cid for c in claims()]
    return refs.link_text(text, claim_urls(base), claim_pattern(ids))


def pages() -> list[Path]:
    out = []
    for page in sorted(SITE.rglob("*.md")):
        if SKIP_DIRS & set(page.relative_to(SITE).parts[:-1]):
            continue
        out.append(page)
    return out


def run(check: bool) -> int:
    stale: list[str] = []
    for page in pages():
        text = page.read_text(encoding="utf-8")
        base = os.path.relpath(REFERENCE, page.parent).replace(os.sep, "/")
        try:
            updated = link_all(text, base)
        except ValueError as err:
            print(f"{page.relative_to(ROOT).as_posix()}: {err}")
            return 1
        if updated != text:
            if check:
                stale.append(page.relative_to(ROOT).as_posix())
            else:
                page.write_text(updated, encoding="utf-8")
    if check and stale:
        print("register links out of date:", *stale, sep="\n  ")
        return 1
    print("register links:", "up to date" if check else "written")
    return 0


def generate(out: Path = OUT) -> None:
    """The copies the register pages include: written before Sphinx reads the site."""
    out.mkdir(parents=True, exist_ok=True)
    # the copies sit in the reference folder's pages, so an ID in them links from there
    (out / "risk-register.md").write_text(link_all(risk_page(), "."), encoding="utf-8")
    (out / "evidence-register.md").write_text(link_all(evidence_page(), "."), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    return run(ap.parse_args().check)


if __name__ == "__main__":
    sys.exit(main())
