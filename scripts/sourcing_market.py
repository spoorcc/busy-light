#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read stock, price, class and RoHS mark of every part from the shops (HW-008, HW-029).

The part records (sourcing/avl/) and the candidates (sourcing/alternates.yaml) name the order
numbers. This script reads the public part page of LCSC and of JLCPCB for each number, one request
per second to each shop, and writes one dated file `sourcing/snapshots/market-<date>.json`. The
documentation site shows the newest file, so this command is the only step to refresh the prices:

  python3 -I scripts/sourcing_market.py                    all parts and candidates, live
  python3 -I scripts/sourcing_market.py --pages-dir DIR    use and fill a cache of pages
  python3 -I scripts/sourcing_market.py --offline --pages-dir DIR    read the cache only

A page that cannot be read gives an entry `null`: nothing is guessed.
Exit: 0 every number was read at one shop or more; 1 a number was read at no shop; 2 input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avl  # noqa: E402
import sourcing_check as sc  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ALTERNATES = ROOT / "sourcing" / "alternates.yaml"
SNAPSHOTS = ROOT / "sourcing" / "snapshots"
RELATIONS = frozenset({"same-part", "same-name", "equal-rating", "similar"})
STATUSES = frozenset({"lead", "not-suitable"})
FIELDS = frozenset({"mpn", "lcsc", "relation", "status", "check"})
CODE = re.compile(r"^C\d+$")
URLS = {
    "lcsc": "https://www.lcsc.com/product-detail/{}.html",
    "jlc": "https://jlcpcb.com/partdetail/{}",
}


def load_alternates(path: Path = ALTERNATES) -> dict[str, Any]:
    """The candidates and the parts without one. Fails closed (AvlError)."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise avl.AvlError(f"{path.name}: cannot parse: {exc}") from exc
    keys = {"schema_version", "checked_on", "alternates", "no_candidate"}
    if not isinstance(data, dict) or set(data) != keys or data["schema_version"] != "1":
        raise avl.AvlError(f"{path.name}: expected schema 1 with the fields {sorted(keys)}")
    if not avl.DATE.match(str(data["checked_on"])):
        raise avl.AvlError(f"{path.name}: checked_on must be YYYY-MM-DD")
    for stem, items in data["alternates"].items():
        if not isinstance(items, list) or not items:
            raise avl.AvlError(f"{path.name} {stem}: expected a list of candidates")
        for item in items:
            where = f"{path.name} {stem}"
            if not isinstance(item, dict) or set(item) != FIELDS:
                raise avl.AvlError(f"{where}: a candidate has the fields {sorted(FIELDS)}")
            if item["relation"] not in RELATIONS or item["status"] not in STATUSES:
                raise avl.AvlError(f"{where} {item['mpn']}: unknown relation or status")
            if not CODE.match(str(item["lcsc"])) or not str(item["check"]).strip():
                raise avl.AvlError(f"{where} {item['mpn']}: order number or check text missing")
    both = set(data["alternates"]) & set(data["no_candidate"])
    if both:
        raise avl.AvlError(f"{path.name}: {sorted(both)} have candidates and a no-candidate text")
    return dict(data)


def coverage(stems: set[str], alternates: dict[str, Any]) -> list[str]:
    """Findings: each part record has candidates or a text that says why there is none."""
    known = set(alternates["alternates"]) | set(alternates["no_candidate"])
    return [f"{s}: no candidate and no reason" for s in sorted(stems - known)] + [
        f"{s}: names no part record" for s in sorted(known - stems)
    ]


def lcsc_entry(html: str, code: str) -> dict[str, Any] | None:
    page = sc.parse_lcsc(html, code)
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if page is None or match is None:
        return None
    web = json.loads(match.group(1))["props"]["pageProps"]["webData"]
    return {
        "model": page.model,
        "maker": str(web.get("brandNameEn") or ""),
        "package": page.package,
        "stock": page.stock,
        "lifecycle": page.lifecycle,
        "rohs": str(web["rohsCertType"])
        if web.get("isRohsCert") and web.get("rohsCertType")
        else None,
        "ladder": [list(step) for step in page.ladder],
    }


def jlc_ladder(html: str, code: str) -> list[list[float]]:
    """The price steps of the part itself, not of the related parts on the same page."""
    text = sc._flight_text(html)
    pat = (
        r'"componentCode":"' + re.escape(code) + r'","startNumber":(\d+),"endNumber":-?\d+,'
        r'"productPrice":([\d.]+)'
    )
    return sorted([int(a), float(b)] for a, b in set(re.findall(pat, text)))


def jlc_entry(html: str, code: str) -> dict[str, Any] | None:
    page = sc.parse_jlcpcb(html, code)
    if page is None:
        return None
    mode = re.search(
        r'\{"componentCode":"' + re.escape(code) + r'".*?"assemblyMode":"(\w+)"',
        sc._flight_text(html),
        re.S,
    )
    return {
        "model": page.model,
        "stock": page.stock,
        "class": page.jlc_class,
        "hand_solder": bool(mode and mode.group(1) == "manualWeld"),
        "ladder": jlc_ladder(html, code),
    }


def read_shop(shop: str, codes: list[str], cache: Path | None, offline: bool) -> dict[str, Any]:
    parse = lcsc_entry if shop == "lcsc" else jlc_entry
    out: dict[str, Any] = {}
    for code in codes:
        html = sc.page_text(cache, shop, code, URLS[shop].format(code), offline)
        out[code] = parse(html, code) if html else None
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", maxsplit=1)[0])
    ap.add_argument("--pages-dir", type=Path)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    ap.add_argument("--out-dir", type=Path, default=SNAPSHOTS)
    a = ap.parse_args(argv)
    try:
        date.fromisoformat(a.date)
        records = avl.load_records()
        alternates = load_alternates()
    except (avl.AvlError, ValueError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    codes = {r["order_numbers"]["lcsc"] for r in records.values() if "lcsc" in r["order_numbers"]}
    codes |= {c["lcsc"] for items in alternates["alternates"].values() for c in items}
    ordered = sorted(codes, key=lambda c: int(c[1:]))
    if a.pages_dir:
        a.pages_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:  # one worker for each shop
        jobs = {s: pool.submit(read_shop, s, ordered, a.pages_dir, a.offline) for s in URLS}
        shops = {s: j.result() for s, j in jobs.items()}
    parts = {c: {s: shops[s][c] for s in URLS} for c in ordered}
    unread = [c for c, p in parts.items() if not any(p.values())]
    data = {
        "schema_version": "1",
        "date": a.date,
        "currency": "USD",
        "sources": {s: u.format("<order number>") for s, u in URLS.items()},
        "parts": parts,
    }
    out = a.out_dir / f"market-{a.date}.json"
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(parts)} order numbers, {len(unread)} not read: {', '.join(unread) or '-'}")
    print(f"written: {out}")
    return 1 if unread else 0


if __name__ == "__main__":
    sys.exit(main())
