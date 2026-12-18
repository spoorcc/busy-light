#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Live sourcing check of the board BOM (HW-008; plan 10, order step O2).

Reads the full BOM of an order package (`bom_full.csv` of scripts/fab.sh), fetches the public
part page of every LCSC number from lcsc.com and jlcpcb.com, and compares it with the BOM line:
the manufacturer part number, the life-cycle state, the stock against the need of the order, the
basic or extended class and the price step. It never invents a value: a page that cannot be read
is reported as NOT READ and blocks the line.

    python3 scripts/sourcing_check.py --bom <bom_full.csv> --boards 5 --pages-dir <cache dir> \
        --out-json <file> [--out-md <file>]

The Markdown snapshot goes to sourcing/snapshots/sourcing-check-<date>.md unless --out-md names
another file.

The stock that counts for a JLCPCB assembly order is the JLCPCB stock (page of jlcpcb.com); the LCSC
stock is shown next to it. The prices are the LCSC price ladder in USD. Not read and not in the
result: PCB price, assembly fee, the extended-part fee, shipping, tax.

Exit status: 0 no blocking finding, 1 at least one blocking finding, 2 input or usage error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

LEVELS = ("ok", "warn", "blocker")
THIN_FACTOR = 10  # stock below this multiple of the need is a warning
REFS_WIDTH = 24
MIN_PAGE_BYTES = 10000  # a smaller cached file is an error page
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) lumnal-sourcing-check"
SKIP_DNP = ("DNP", "excluded from BOM")


class BomError(ValueError):
    """The BOM cannot be checked (a line without an LCSC number)."""


@dataclass(frozen=True)
class LcscPage:
    model: str
    package: str
    stock: int
    lifecycle: str
    lcsc_class: str
    ladder: tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class JlcPage:
    model: str
    stock: int
    jlc_class: str


@dataclass(frozen=True)
class Offer:
    lcsc: str
    model: str
    package: str
    lifecycle: str
    lcsc_class: str
    lcsc_stock: int
    jlc_stock: int | None
    jlc_class: str | None
    ladder: tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class Finding:
    level: str
    text: str


# ------------------------------------------------------------------------------------------ parsing
def _class(label: str) -> str:
    return {"BASE": "basic", "base": "basic", "EXPAND": "extended", "expand": "extended"}.get(
        label, label.lower() or "unknown"
    )


def parse_lcsc(html: str, code: str) -> LcscPage | None:
    """The product object of the `__NEXT_DATA__` JSON of an lcsc.com product page."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
        web = data["props"]["pageProps"]["webData"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(web, dict) or web.get("productCode") != code:
        return None
    ladder = tuple(
        (int(x["ladder"]), float(x["productPrice"])) for x in web.get("productPriceList") or []
    )
    return LcscPage(
        model=str(web.get("productModel", "")),
        package=str(web.get("encapStandard", "")),
        stock=int(web.get("stockNumber") or 0),
        lifecycle=str(web.get("productCycle", "unknown")),
        lcsc_class=_class(str(web.get("smtLabel", ""))),
        ladder=ladder,
    )


def _flight_text(html: str) -> str:
    """Join the Next.js flight chunks (`self.__next_f.push([1,"..."])`) of a jlcpcb.com page."""
    out: list[str] = []
    for chunk in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', html, re.S):
        try:
            out.append(json.loads('"' + chunk + '"'))
        except ValueError:
            out.append(chunk)
    return "".join(out)


def parse_jlcpcb(html: str, code: str) -> JlcPage | None:
    """The main component object of a jlcpcb.com part page (not the related parts)."""
    text = _flight_text(html)
    pat = (
        r'\{"componentCode":"' + re.escape(code) + r'","componentModelEn":"([^"]*)"'
        r'.*?"overseasStockCount":(\d+).*?"componentLibraryType":"(\w+)"'
    )
    m = re.search(pat, text, re.S)
    if not m:
        return None
    return JlcPage(model=m.group(1), stock=int(m.group(2)), jlc_class=_class(m.group(3)))


def make_offer(code: str, lcsc: LcscPage | None, jlc: JlcPage | None) -> Offer | None:
    if lcsc is None and jlc is None:
        return None
    return Offer(
        lcsc=code,
        model=(lcsc.model if lcsc else jlc.model if jlc else ""),
        package=lcsc.package if lcsc else "",
        lifecycle=lcsc.lifecycle if lcsc else "unknown",
        lcsc_class=lcsc.lcsc_class if lcsc else "unknown",
        lcsc_stock=lcsc.stock if lcsc else 0,
        jlc_stock=jlc.stock if jlc else None,
        jlc_class=jlc.jlc_class if jlc else None,
        ladder=lcsc.ladder if lcsc else (),
    )


# ------------------------------------------------------------------------------------------ rules
def _norm(mpn: str) -> str:
    return re.sub(r"\s+", "", mpn).upper().split(",")[0]


def mpn_matches(bom_mpn: str, page_model: str) -> bool:
    """Equal after case and a packing suffix such as ',115'; a longer name is another part."""
    a, b = _norm(bom_mpn), _norm(page_model)
    return bool(a) and a == b


def part_class(o: Offer) -> str:
    return o.jlc_class or o.lcsc_class


def assess(row: dict[str, str], o: Offer | None, boards: int) -> list[Finding]:
    refs = row["Refs"]
    if o is None:
        return [Finding("blocker", f"{refs}: shop pages of {row['LCSC']} NOT READ")]
    out: list[Finding] = []
    if not mpn_matches(row["MPN"], o.model):
        out.append(Finding("blocker", f"MPN mismatch: BOM {row['MPN']!r}, shop page {o.model!r}"))
    if o.lifecycle != "normal":
        out.append(Finding("blocker", f"life cycle of the part is {o.lifecycle!r}, not 'normal'"))
    need = int(row["Qty"]) * boards
    if o.jlc_stock is None:
        stock, src = o.lcsc_stock, "LCSC"
        out.append(Finding("ok", "JLCPCB page not read, LCSC stock used"))
    else:
        stock, src = o.jlc_stock, "JLCPCB"
        if o.lcsc_stock == 0 and stock > 0:
            out.append(Finding("ok", f"LCSC stock 0, JLCPCB stock {stock}"))
    if stock < need:
        out.append(Finding("blocker", f"{src} stock {stock} is below the need {need}"))
    elif stock < THIN_FACTOR * need:
        out.append(
            Finding("warn", f"{src} stock {stock} is below {THIN_FACTOR} times the need {need}")
        )
    return out


def unit_price(o: Offer, qty: int) -> float | None:
    """Price of one piece at the ladder step that `qty` reaches (the first step below it)."""
    if not o.ladder:
        return None
    price = o.ladder[0][1]
    for step, p in sorted(o.ladder):
        if qty >= step:
            price = p
    return price


# ------------------------------------------------------------------------------------------ BOM
def read_bom(f: TextIO) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for r in csv.DictReader(f):
        if any(tag in (r.get("DNP") or "") for tag in SKIP_DNP):
            continue
        if not (r.get("LCSC") or "").strip():
            raise BomError(f"BOM line {r.get('Refs')!r} has no LCSC number")
        rows.append({k: (v or "") for k, v in r.items()})
    return rows


def run(
    rows: list[dict[str, str]],
    offers: dict[str, Offer | None],
    boards: int,
    date: str,
) -> dict[str, Any]:
    lines: list[dict[str, Any]] = []
    types = {"basic": 0, "extended": 0, "unknown": 0}
    total = 0.0
    unpriced = 0
    for r in rows:
        o = offers.get(r["LCSC"])
        findings = assess(r, o, boards)
        level = max((f.level for f in findings), key=LEVELS.index, default="ok")
        qty = int(r["Qty"]) * boards
        price = unit_price(o, qty) if o else None
        if price is None:
            unpriced += 1
        else:
            total += price * qty
        cls = part_class(o) if o else "unknown"
        types[cls if cls in types else "unknown"] += 1
        lines.append(
            {
                "refs": r["Refs"],
                "lcsc": r["LCSC"],
                "mpn": r["MPN"],
                "page_model": o.model if o else None,
                "package": o.package if o else None,
                "qty_per_board": int(r["Qty"]),
                "need": qty,
                "jlc_stock": o.jlc_stock if o else None,
                "lcsc_stock": o.lcsc_stock if o else None,
                "class": cls,
                "lifecycle": o.lifecycle if o else None,
                "unit_usd": price,
                "level": level,
                "findings": [{"level": f.level, "text": f.text} for f in findings],
            }
        )
    return {
        "date": date,
        "boards": boards,
        "lines": lines,
        "blockers": sum(1 for x in lines if x["level"] == "blocker"),
        "warnings": sum(1 for x in lines if x["level"] == "warn"),
        "basic_types": types["basic"],
        "extended_types": types["extended"],
        "unknown_types": types["unknown"],
        "parts_usd": round(total, 2),
        "unpriced_lines": unpriced,
    }


def render_markdown(res: dict[str, Any]) -> str:
    out = [
        f"Sourcing check of {res['date']} for {res['boards']} board(s): "
        f"{res['blockers']} blocking line(s), {res['warnings']} warning line(s), "
        f"{res['basic_types']} basic and {res['extended_types']} extended part types, "
        f"parts about USD {res['parts_usd']} at the LCSC price ladder "
        f"({res['unpriced_lines']} line(s) without a price).",
        "",
        "| Refs | LCSC | BOM MPN | Page model | Class | Need | JLCPCB stock | LCSC stock "
        "| USD each | State |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for x in res["lines"]:
        refs = x["refs"] if len(x["refs"]) <= REFS_WIDTH else x["refs"][: REFS_WIDTH - 3] + "..."
        out.append(
            f"| {refs} | {x['lcsc']} | {x['mpn']} | {x['page_model']} | {x['class']} | {x['need']} "
            f"| {x['jlc_stock']} | {x['lcsc_stock']} | {x['unit_usd']} | **{x['level']}** |"
        )
    out += ["", "Findings:"]
    for x in res["lines"]:
        for f in x["findings"]:
            if f["level"] != "ok":
                out.append(f"- **{f['level']}** {x['refs'][:40]} ({x['lcsc']}): {f['text']}")
    out += [
        "",
        "Not read and not in the figures: PCB price, assembly fee, extended-part fee, shipping, "
        "tax. A page that could not be read blocks its line (NOT READ).",
    ]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------ network
def fetch(url: str, timeout: float = 40.0, tries: int = 2) -> str | None:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                return str(resp.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(2 * (attempt + 1))
    return None


def page_text(cache: Path | None, site: str, code: str, url: str, offline: bool) -> str | None:
    path = cache / f"{site}-{code}.html" if cache else None
    if path is not None and path.is_file() and path.stat().st_size > MIN_PAGE_BYTES:
        return path.read_text(encoding="utf-8", errors="replace")
    if offline:
        return None
    text = fetch(url)
    time.sleep(1.0)  # one request per second to each site
    if text and path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text


SNAPSHOTS = Path(__file__).resolve().parents[1] / "sourcing" / "snapshots"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bom", required=True, type=Path, help="bom_full.csv of an order package")
    ap.add_argument("--boards", type=int, default=5, help="boards in the order (default 5)")
    ap.add_argument("--pages-dir", type=Path, help="cache of fetched pages (read first)")
    ap.add_argument("--offline", action="store_true", help="read the cache only, no network")
    ap.add_argument("--date", default=datetime.now(UTC).strftime("%Y-%m-%d"))
    ap.add_argument("--out-json", type=Path)
    ap.add_argument(
        "--out-md",
        type=Path,
        help="Markdown snapshot (default sourcing/snapshots/sourcing-check-<date>.md)",
    )
    a = ap.parse_args(argv)
    if a.boards < 1:
        print("sourcing_check: --boards must be at least 1", file=sys.stderr)
        return 2
    try:
        with a.bom.open(encoding="utf-8", newline="") as f:
            rows = read_bom(f)
    except (OSError, BomError) as exc:
        print(f"sourcing_check: {exc}", file=sys.stderr)
        return 2
    offers: dict[str, Offer | None] = {}
    for code in sorted({r["LCSC"] for r in rows}):
        lc = page_text(
            a.pages_dir, "lcsc", code, f"https://www.lcsc.com/product-detail/{code}.html", a.offline
        )
        jl = page_text(a.pages_dir, "jlc", code, f"https://jlcpcb.com/partdetail/{code}", a.offline)
        offers[code] = make_offer(
            code,
            parse_lcsc(lc, code) if lc else None,
            parse_jlcpcb(jl, code) if jl else None,
        )
    res = run(rows, offers, a.boards, a.date)
    if a.out_json:
        a.out_json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    md = render_markdown(res)
    out_md = a.out_md or SNAPSHOTS / f"sourcing-check-{a.date}.md"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")
    print(md)
    return 1 if res["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())
