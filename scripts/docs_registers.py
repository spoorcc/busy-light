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

Fitted = dict[str, tuple[str, str]]  # evidence part -> BOM line, references on the board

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
    parameter: str
    category: str
    vmin: str  # the numbers are text, so that 0 and 0.0 show as written
    vtyp: str
    vmax: str
    unit: str
    text: str  # a statement or a formula; empty for a number claim
    condition: str
    doc: str  # the document ID inside the part file; empty when no source is in hand
    page: str
    status: str


@dataclass(frozen=True)
class PartInfo:
    key: str
    mpn: str
    manufacturer: str
    package: str
    documents: tuple[tuple[str, str, str], ...]  # (ID, document number, title)


_UNIT_TEXT = {
    "degC": "°C",
    "uA": "µA",
    "ohm": "Ω",
    "mohm": "mΩ",
    "kohm": "kΩ",
    "Mohm": "MΩ",
    "uF": "µF",
    "us": "µs",
}


def _unit(unit: object) -> str:
    return " ".join(_UNIT_TEXT.get(w, w) for w in str(unit or "").split())


def _num(v: object) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


def _cond_value(v: object) -> str:
    if isinstance(v, dict):
        unit = _unit(v.get("unit"))
        if "value" in v:
            return f"{_num(v['value'])} {unit}".strip()
        lo, typ, hi = (_num(v[k]) if k in v else "" for k in ("min", "typ", "max"))
        if lo and hi:
            text = f"{lo} to {hi}"
        elif lo:
            text = f"≥ {lo}"
        elif hi:
            text = f"≤ {hi}"
        else:
            text = ""
        if typ:
            text = f"{text}, typ {typ}" if text else f"typ {typ}"
        return f"{text} {unit}".strip()
    return _num(v)


def _words(text: object) -> str:
    return " ".join(str(text).split()).lower()


def _text(c: dict[str, Any]) -> str:
    """A statement or a formula. A statement in the words of the document is not shown."""
    if "statement" in c:
        quote = _words((c.get("source") or {}).get("quote", ""))
        if len(quote) > QUOTE_MIN and quote.rstrip(".") in _words(c["statement"]):
            return "(the statement repeats the document; not shown)"
        return " ".join(str(c["statement"]).split())
    if "formula" in c:
        f = c["formula"]
        return f"{f['expression']} ({_unit(f['unit'])})"
    return ""


def _condition(c: dict[str, Any]) -> str:
    cond = c.get("condition") or {}
    return ", ".join(f"{k.replace('_', ' ')} {_cond_value(v)}" for k, v in cond.items())


@functools.cache
def _load(src: Path = EVIDENCE_SRC) -> tuple[tuple[Claim, ...], tuple[PartInfo, ...]]:
    out: list[Claim] = []
    infos: list[PartInfo] = []
    for path in sorted(src.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        part = data["part"]
        defaults = data.get("defaults") or {}
        pkg = part.get("package") or {}
        infos.append(
            PartInfo(
                key=part["key"],
                mpn=part["mpn"],
                manufacturer=part.get("manufacturer", "-"),
                package=str(pkg.get("name") or pkg.get("code") or "")
                if isinstance(pkg, dict)
                else str(pkg),
                documents=tuple(
                    (d["id"], str(d.get("doc_number", "")), d.get("title", d["id"]))
                    for d in data.get("documents") or []
                ),
            )
        )
        for c in data.get("claims") or []:
            merged = {**defaults, **c}
            src_obj = c.get("source") or {}
            doc = src_obj.get("document", defaults.get("source_document"))
            if merged.get("status") == "source-missing" or not doc:
                doc = ""
            out.append(
                Claim(
                    cid=c["id"],
                    part=part["key"],
                    parameter=" ".join(str(c.get("parameter", "-")).split()),
                    category=str(c.get("category", "-")),
                    vmin=_num(c["min"]) if "min" in c else "",
                    vtyp=_num(c["typ"]) if "typ" in c else "",
                    vmax=_num(c["max"]) if "max" in c else "",
                    unit=_unit(c.get("unit")),
                    text=_text(c),
                    condition=_condition(c),
                    doc=doc,
                    page=str(src_obj.get("page", "")) if doc else "",
                    status=str(merged.get("status", "unverified")),
                )
            )
    ids = [c.cid for c in out]
    if len(ids) != len(set(ids)):
        raise ValueError("evidence register: a claim ID is used twice")
    return tuple(out), tuple(infos)


def claims(src: Path = EVIDENCE_SRC) -> tuple[Claim, ...]:
    return _load(src)[0]


def part_infos(src: Path = EVIDENCE_SRC) -> dict[str, PartInfo]:
    return {p.key: p for p in _load(src)[1]}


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


CATEGORIES = (
    ("abs_max", "Absolute maximum ratings"),
    ("recommended", "Recommended operating conditions"),
    ("electrical", "Electrical characteristics"),
    ("timing", "Timing"),
    ("thermal", "Thermal"),
    ("mechanical", "Mechanical"),
)
STATUS_MARK = {"verified": "✓", "source-missing": "no source", "disputed": "⚠ disputed"}


def _mark(status: str) -> str:
    return STATUS_MARK.get(status, status)


def _src(c: Claim, many_docs: bool) -> str:
    if not c.doc:
        return ""
    where = (f"{c.doc} " if many_docs else "") + (f"p{c.page}" if c.page else "")
    return where.strip()


def _short_id(c: Claim) -> str:
    prefix = c.part + "."
    return c.cid[len(prefix) :] if c.cid.startswith(prefix) else c.cid


def _id_cell(c: Claim) -> str:
    return f'<span id="{claim_anchor(c.cid)}"></span>`{_short_id(c)}`'


def _row(c: Claim, many_docs: bool, cells: list[str]) -> str:
    src = _src(c, many_docs)
    mark = _mark(c.status)
    return "| " + " | ".join([*cells, f"{src} {mark}".strip(), _id_cell(c)]) + " |"


def _on_board(key: str, fitted: Fitted) -> str:
    """The references of a part as a link to its BOM line; empty for a part that is not fitted."""
    if key not in fitted:
        return ""
    stem, names = fitted[key]
    return f"[{names}](evidence:parts.html#part-{stem})"


def _part_block(info: PartInfo, rows: list[Claim], fitted: Fitted) -> list[str]:
    many = len(info.documents) > 1
    place = _on_board(info.key, fitted)
    counts: dict[str, int] = {}
    for c in rows:
        counts[c.status] = counts.get(c.status, 0) + 1
    tally = ", ".join(f"{n} {_mark(k)}" for k, n in sorted(counts.items(), key=lambda kv: -kv[1]))
    facts = [info.manufacturer, info.package]
    out = [
        f"### {info.key}",
        "",
        f"**{_cell(info.mpn)}**, "
        + ", ".join(_cell(f) for f in facts if f)
        + f". {len(rows)} claims: {tally}. "
        + (f"On the board: {place}." if place else "Not on the board."),
        "",
    ]
    docs = [f"{d} {n}".strip() + f", {_cell(t)}" for d, n, t in info.documents]
    if docs:
        out += ["Source: " + ("; ".join(docs) if many else docs[0].split(" ", 1)[-1]), ""]
    numeric = [c for c in rows if c.vmin or c.vtyp or c.vmax]
    for cat, title in CATEGORIES:
        group = [c for c in numeric if c.category == cat]
        if not group:
            continue
        out += [
            f"**{title}**",
            "",
            "| Parameter | Conditions | Min | Typ | Max | Unit | Source | Claim |",
            "|---|---|--:|--:|--:|---|---|---|",
        ]
        out += [
            _row(
                c,
                many,
                [_cell(c.parameter), _cell(c.condition), c.vmin, c.vtyp, c.vmax, _cell(c.unit)],
            )
            for c in group
        ]
        out.append("")
    other = [c for c in numeric if c.category not in dict(CATEGORIES)]
    facts_rows = [c for c in rows if c not in numeric] + other
    if facts_rows:
        out += [
            "**Facts and formulas**",
            "",
            "| Parameter | Statement | Source | Claim |",
            "|---|---|---|---|",
        ]
        for c in facts_rows:
            text = (
                c.text
                or " ".join(x for x in (c.vmin, c.vtyp, c.vmax, c.unit) if x)
                or "no source in hand"
            )
            out.append(_row(c, many, [_cell(c.parameter), _cell(text)]))
        out.append("")
    return out


def evidence_page(src: Path = EVIDENCE_SRC, fitted: Fitted | None = None) -> str:
    """fitted comes from the BOM (docs_bom.fitted), so the page cannot disagree with the board."""
    fitted = fitted or {}
    items = claims(src)
    infos = part_infos(src)
    by_status: dict[str, int] = {}
    parts: dict[str, list[Claim]] = {}
    for c in items:
        by_status[c.status] = by_status.get(c.status, 0) + 1
        parts.setdefault(c.part, []).append(c)
    status_line = ", ".join(f"{n} {k}" for k, n in sorted(by_status.items(), key=lambda kv: -kv[1]))
    out = [
        "## Summary",
        "",
        f"{len(items)} claims from {len(parts)} parts: {status_line}.",
        "",
        "Each part below reads like a datasheet: one table per category, with the source page "
        "in the *Source* column. ✓ means a second reader checked the value; any other mark "
        "names the problem. An empty cell is a value that the document does not give.",
        "",
        "| Part | Manufacturer | On the board | Claims | Not verified |",
        "|---|---|---|---:|---:|",
    ]
    for key, rows in parts.items():
        info = infos[key]
        open_ = sum(1 for c in rows if c.status != "verified")
        out.append(
            f"| [{_cell(key)}](#{refs.slug(key)}) | {_cell(info.manufacturer)} "
            f"| {_on_board(key, fitted) or '-'} | {len(rows)} | {open_ or '-'} |"
        )
    out += ["", "## Parts", ""]
    for key, rows in parts.items():
        out += _part_block(infos[key], rows, fitted)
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


def generate(out: Path = OUT, fitted: Fitted | None = None) -> None:
    """The copies the register pages include: written before Sphinx reads the site."""
    out.mkdir(parents=True, exist_ok=True)
    # the copies sit in the reference folder's pages, so an ID in them links from there
    (out / "risk-register.md").write_text(link_all(risk_page(), "."), encoding="utf-8")
    page = evidence_page(fitted=fitted)
    (out / "evidence-register.md").write_text(link_all(page, "."), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    return run(ap.parse_args().check)


if __name__ == "__main__":
    sys.exit(main())
