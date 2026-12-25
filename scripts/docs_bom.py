#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The parts dashboard of the documentation site (SYS-054, HW-008, HW-029).

Everything on the page comes from files that the project keeps for another reason:

  hw/kicad/board/lumnal.kicad_pcb    places, outlines, pads, do-not-populate marks
  hw/kicad/tests/data/board.net      references, values, purpose of each part
  docs/site/circuits/blocks.py       how a part works, by circuit block
  sourcing/avl/                      maker, part number, order number, lifecycle
  sourcing/alternates.yaml           candidates and what to check before a change
  sourcing/shop-fees.yaml            assembly fees of the shop
  sourcing/snapshots/market-*.json   stock and price; the newest file counts
  hw/evidence/parts/                 the datasheet facts of a part
  docs_links.py                      requirements, decisions, risks and tests that name a part

At each site build generate() writes the page body and a CSV file. No price is typed by hand:
`scripts/sourcing_market.py` refreshes the snapshot. docs/site/_static/bom.js adds the interaction.
"""

from __future__ import annotations

import csv
import html
import io
import json
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avl  # noqa: E402
import docs_art as art  # noqa: E402
import docs_circuits as dc  # noqa: E402
import docs_links as links  # noqa: E402
import docs_requirement_refs as requirement_refs  # noqa: E402
import sourcing_market as market  # noqa: E402
import yaml  # noqa: E402
from docs_links import evidence_key  # noqa: E402

ROOT = dc.ROOT
FEES = ROOT / "sourcing" / "shop-fees.yaml"
QUANTITIES = (5, 10, 30)  # the shop makes at most 30 single boards in its economic service
REPO = "https://github.com/spoorcc/busy-light/blob/main/"  # conf.py gives the built commit
THIN = 10  # stock below this many times the need is low
RELATION = {
    "same-part": "Same part, other version",
    "same-name": "Same name, other maker",
    "equal-rating": "Same rating, other maker",
    "similar": "Similar part",
}
LEVELS = {  # supply level: sign, words
    "low": ("▲", "Low stock"),
    "single": ("!", "No candidate in stock"),
    "ok": ("✓", "Candidate in stock"),
}


@dataclass
class Line:
    """One BOM line: the parts of the board that share one part record."""

    stem: str
    record: dict[str, Any]
    refs: list[str] = field(default_factory=list)
    values: list[str] = field(default_factory=list)
    blocks: list[str] = field(default_factory=list)
    texts: list[tuple[str, str]] = field(default_factory=list)  # references, how they work
    joints: int = 0
    shops: dict[str, Any] = field(default_factory=dict)
    candidates: list[dict[str, Any]] = field(default_factory=list)
    reason: str = ""  # why there is no candidate

    @property
    def mpn(self) -> str:
        return str(self.record["part"]["mpn"])

    @property
    def order(self) -> str:
        return str(self.record["order_numbers"]["lcsc"])

    @property
    def hand(self) -> bool:
        return bool(self.shops["jlc"]["hand_solder"])

    @property
    def extended(self) -> bool:
        return bool(self.shops["jlc"]["class"] != "basic")


def newest_snapshot(folder: Path = market.SNAPSHOTS) -> dict[str, Any]:
    files = sorted(folder.glob("market-*.json"))
    if not files:
        raise ValueError(f"{folder}: no market snapshot; run scripts/sourcing_market.py")
    data: dict[str, Any] = json.loads(files[-1].read_text(encoding="utf-8"))
    date.fromisoformat(data["date"])
    return data


def load_fees(path: Path = FEES) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != "1":
        raise ValueError(f"{path.name}: expected schema 1")
    date.fromisoformat(data["read_on"])
    return data


def board_parts(board: Path = art.BOARD) -> dict[str, tuple[bool, int]]:
    """Reference -> is it fitted, and the number of its solder joints."""
    tree = dc.parse_sexp(board.read_text(encoding="utf-8"))[0]
    assert isinstance(tree, list)
    out: dict[str, tuple[bool, int]] = {}
    for fp in dc._children(tree, "footprint"):
        ref = str(next(p[2] for p in dc._children(fp, "property") if p[1] == "Reference"))
        marks = {str(m) for a in dc._children(fp, "attr") for m in a[1:]}
        joints = 0
        for pad in dc._children(fp, "pad"):
            layers = {str(x) for ls in dc._children(pad, "layers") for x in ls[1:]}
            joints += pad[2] != "np_thru_hole" and bool(layers & {"F.Cu", "B.Cu", "*.Cu"})
        out[ref] = (not marks & {"dnp", "exclude_from_bom"}, joints)
    return out


def netlist_lines() -> dict[str, Line]:
    """The fitted parts of the netlist by part record, with what each one does."""
    net = dc.read_netlist(dc.NETLIST)
    records = avl.load_records()
    fitted = board_parts()
    by_order = {r["order_numbers"]["lcsc"]: r for r in records.values()}
    tree = dc.parse_sexp(dc.NETLIST.read_text(encoding="utf-8"))
    comps = dc._children(dc._children(dc._children(tree, "export")[0], "components")[0], "comp")
    order_of = {dc._atom(c, "ref"): dc._field(c, "LCSC") for c in comps}
    lines: dict[str, Line] = {}
    for ref in sorted(net.parts, key=dc.natural):
        if ref not in fitted:
            raise ValueError(f"{ref}: in the netlist, not on the board")
        if not fitted[ref][0]:
            continue
        record = by_order.get(order_of[ref])
        if record is None:
            raise ValueError(f"{ref}: order number {order_of[ref]!r} has no part record")
        stem = avl.record_file_name(record["key"], record["footprint"])[:-5]
        line = lines.setdefault(stem, Line(stem, record))
        line.refs.append(ref)
        line.joints += fitted[ref][1]
        if net.parts[ref].value not in line.values:
            line.values.append(net.parts[ref].value)
    for block in dc.load_blocks():
        for refs, text in block.groups:
            for line in lines.values():
                same = [r for r in refs if r in line.refs]
                if same:
                    line.texts.append((ref_list(same), text))
                    if block.key not in line.blocks:
                        line.blocks.append(block.key)
    return lines


def load_lines(snapshot: dict[str, Any] | None = None) -> list[Line]:
    """Every BOM line, joined over all sources. A missing link is an error, not an empty cell."""
    data = snapshot or newest_snapshot()
    alternates = market.load_alternates()
    lines = netlist_lines()
    findings = market.coverage(set(lines), alternates)
    for line in lines.values():
        line.shops = data["parts"].get(line.order) or {}
        if not line.shops.get("jlc") or not line.shops.get("lcsc"):
            findings.append(f"{line.stem}: {line.order} is not in the snapshot of {data['date']}")
        line.reason = alternates["no_candidate"].get(line.stem, "")
        for c in alternates["alternates"].get(line.stem, []):
            shops = data["parts"].get(c["lcsc"])
            if not shops or not any(shops.values()):
                findings.append(f"{line.stem}: candidate {c['lcsc']} is not in the snapshot")
                continue
            line.candidates.append({**c, "shops": shops})
    findings += links.missing((x.stem, x.refs, x.mpn) for x in lines.values())
    if findings:
        raise ValueError("parts dashboard:\n" + "\n".join(findings))
    return list(lines.values())


def ref_list(refs: list[str]) -> str:
    """D1, D2, D3, D5 -> D1 to D3, D5."""
    out: list[str] = []
    run: list[str] = []
    for ref in [*sorted(refs, key=dc.natural), ""]:
        if run and ref:
            (a, i), (b, j) = dc.natural(run[-1]), dc.natural(ref)
            if a == b and i and j == i + 1:
                run.append(ref)
                continue
        if run:
            short = len(run) > 2  # noqa: PLR2004 - two parts are named, not a range
            out += [f"{run[0]} to {run[-1]}"] if short else run
        run = [ref]
    return ", ".join(out)


# ---- figures ---------------------------------------------------------------------------------


def unit_price(ladder: list[list[float]], quantity: int) -> float:
    price = ladder[0][1]
    for start, value in ladder:
        if quantity >= start:
            price = value
    return price


def estimate(lines: list[Line], fees: dict[str, Any], boards: int) -> dict[str, float]:
    """The cost of one order in USD. bom.js does the same sum; a browser test compares them."""
    parts = sum(
        unit_price(x.shops["jlc"]["ladder"], len(x.refs) * boards) * len(x.refs) * boards
        for x in lines
    )
    order = fees["per_order"]
    joints = {
        hand: boards * sum(x.joints for x in lines if x.hand is hand) for hand in (False, True)
    }
    machine = joints[False] * fees["per_joint"]["machine"]
    hand = joints[True] * fees["per_joint"]["hand"]
    if joints[True]:
        hand += order["hand_solder_labour"]
    fixed = order["setup"] + order["stencil"] + order["placement_confirmation"]
    feeders = sum(x.extended for x in lines) * fees["per_extended_part"]
    out = {"parts": parts, "feeders": feeders, "fixed": fixed, "joints": machine + hand}
    out["total"] = sum(out.values())
    return out


def supply(line: Line, boards: int = QUANTITIES[0]) -> str:
    """low: under ten times the need. single: no usable candidate in stock. ok: the rest."""
    need = len(line.refs) * boards * THIN
    if int(line.shops["jlc"]["stock"]) < need:
        return "low"
    for c in line.candidates:
        if c["status"] == "lead" and candidate_stock(c) >= need:
            return "ok"
    return "single"


def candidate_stock(c: dict[str, Any]) -> int:
    return max((int(s["stock"]) for s in c["shops"].values() if s), default=0)


def fitted(lines: list[Line]) -> dict[str, tuple[str, str]]:
    """Evidence part -> the BOM line that uses it, and its references on the board."""
    keys = {evidence_key(x.mpn): (x.stem, ref_list(x.refs)) for x in lines}
    return {k: v for k, v in keys.items() if k}


def part_index(lines: list[Line]) -> dict[str, str]:
    """Each name of a fitted part in running text -> its BOM line."""
    return {name: x.stem for x in lines for name in links.part_names(x.mpn)}


# ---- output ----------------------------------------------------------------------------------


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def payload(
    lines: list[Line], fees: dict[str, Any], snapshot: dict[str, Any], repo: str = REPO
) -> dict[str, Any]:
    def shop(entry: dict[str, Any] | None, *keys: str) -> dict[str, Any] | None:
        return {k: entry[k] for k in keys} if entry else None

    def order(shops: dict[str, Any]) -> dict[str, Any]:
        return {
            "jlc": shop(shops["jlc"], "stock", "class", "ladder"),
            "lcsc": shop(shops["lcsc"], "stock", "ladder", "lifecycle", "rohs"),
        }

    return {
        "date": snapshot["date"],
        "sources": snapshot["sources"],
        "fees": {k: fees[k] for k in ("per_order", "per_extended_part", "per_joint")},
        "thin": THIN,
        "blocks": {k: v[0] for k, v in art.BLOCKS.items()},
        "relations": RELATION,
        "kinds": links.KINDS,
        "levels": LEVELS,
        "lines": [
            {
                "id": x.stem,
                "refs": x.refs,
                "refText": ref_list(x.refs),
                "value": " / ".join(x.values),
                "mpn": x.record["part"]["mpn"],
                "maker": x.record["part"]["manufacturer"],
                "order": x.order,
                "blocks": x.blocks,
                "texts": x.texts,
                "joints": x.joints,
                "hand": x.hand,
                "lifecycle": x.record["lifecycle"],
                "evidence": evidence_key(x.mpn),
                "facts": links.facts(x.mpn),
                "records": {
                    kind: [[e.id, e.title, e.url.replace("repo:", repo)] for e in found]
                    for kind, found in links.records(x.mpn).items()
                    if found
                },
                "shops": order(x.shops),
                "reason": x.reason,
                "candidates": [
                    {
                        **{k: c[k] for k in ("mpn", "lcsc", "relation", "status", "check")},
                        "maker": (c["shops"]["lcsc"] or {}).get("maker", ""),
                        "evidence": evidence_key(c["mpn"]),
                        "shops": order(c["shops"]),
                    }
                    for c in x.candidates
                ],
            }
            for x in lines
        ],
    }


def board_svg(lines: list[Line], base: str) -> str:
    """The board with one mark for each fitted part. A mark is a mouse target; the cards are the
    keyboard path, so 117 marks do not stand in the tab order."""
    marks = []
    shapes = art.outlines()
    for line in lines:
        for ref in line.refs:
            points = " ".join(f"{x:.0f},{y:.0f}" for x, y in shapes[ref])
            marks.append(
                f'<polygon class="bom-mark" data-line="{_esc(line.stem)}" data-ref="{_esc(ref)}" '
                f'points="{points}"><title>{_esc(ref)}: {_esc(line.values[0])}</title></polygon>'
            )
    return (
        '<svg viewBox="0 0 1400 1400" role="img" aria-label="Top of the board, with a mark on '
        'each fitted part">\n'
        + art._board_image(base, "top")
        + '<rect class="bom-dim" width="1400" height="1400" clip-path="url(#c-top)"/>\n'
        + "\n".join(marks)
        + "\n</svg>"
    )


def _money(value: float) -> str:
    return f"${value:,.2f}" if value >= 1 else f"${value:.4f}"


def card(line: Line) -> str:
    n = len(line.refs)
    price = unit_price(line.shops["jlc"]["ladder"], n * QUANTITIES[0])
    sign, words = LEVELS[supply(line)]
    search = " ".join(
        [*line.refs, *line.values, line.record["part"]["mpn"], line.record["part"]["manufacturer"]]
        + [line.order]
        + [c["mpn"] for c in line.candidates]
    )
    return (
        f'<button type="button" class="bom-card" id="part-{_esc(line.stem)}" '
        f'data-line="{_esc(line.stem)}" data-blocks="{" ".join(line.blocks)}" '
        f'data-level="{supply(line)}" data-search="{_esc(search.lower())}" aria-pressed="false">\n'
        f'<span class="bom-value">{_esc(" / ".join(line.values))}</span>'
        f'<span class="bom-mpn">{_esc(line.record["part"]["mpn"])}</span>'
        f'<span class="bom-refs">{_esc(ref_list(line.refs))}</span>'
        f'<span class="bom-cost" data-cost>{_money(price * n)} per board</span>'
        f'<span class="bom-chip" data-chip{" hidden" if supply(line) == "ok" else ""}>'
        f'<b aria-hidden="true">{sign}</b> {words}</span>\n'
        "</button>"
    )


def dashboard(
    lines: list[Line],
    fees: dict[str, Any],
    snapshot: dict[str, Any],
    base: str,
    repo: str = REPO,
) -> str:
    total = estimate(lines, fees, QUANTITIES[0])
    # "</" must not end the data block early
    data = json.dumps(payload(lines, fees, snapshot, repo), ensure_ascii=False).replace(
        "</", "<\\/"
    )
    boards = "".join(
        f'<button type="button" data-boards="{q}" aria-pressed="{str(i == 0).lower()}">{q}</button>'
        for i, q in enumerate(QUANTITIES)
    )
    chips = "".join(
        f'<button type="button" data-block="{k}" aria-pressed="false">{_esc(t[0])}</button>'
        for k, t in art.BLOCKS.items()
        if any(k in x.blocks for x in lines)
    )
    ordered = sorted(
        lines,
        key=lambda x: (
            -unit_price(x.shops["jlc"]["ladder"], len(x.refs) * QUANTITIES[0]) * len(x.refs)
        ),
    )
    return "\n".join(
        [
            "```{raw} html",
            '<div class="bom" id="bom">',
            '<div class="bom-tiles">',
            f'<div><strong data-kpi="board">{_money(total["total"] / QUANTITIES[0])}</strong>'
            "<span>per board: parts and assembly, "
            '<span data-kpi="qty">5</span> boards</span></div>',
            f'<div><strong data-kpi="risk">{sum(supply(x) != "ok" for x in lines)}</strong>'
            "<span>parts without a candidate in stock</span></div>",
            "</div>",
            '<div class="bom-controls">',
            f'<div role="group" aria-label="Boards in the order"><span>Boards</span>{boards}</div>',
            '<div role="group" aria-label="Colour of the board"><span>Show</span>'
            '<button type="button" data-view="supply" aria-pressed="true">Supply</button>'
            '<button type="button" data-view="cost" aria-pressed="false">Cost</button></div>',
            '<label><span>Find</span><input type="search" data-find '
            'placeholder="U7, TPS25200, 10k"></label>',
            "</div>",
            f'<div class="bom-chips" role="group" aria-label="Function">{chips}</div>',
            '<div class="bom-stage">',
            f'<div class="bom-board">{board_svg(lines, base)}'
            '<div class="bom-legend" data-legend></div></div>',
            '<section class="bom-detail" data-detail aria-live="polite" tabindex="-1" '
            'aria-label="Selected part">'
            "<p>Select a part on the board or a card below.</p></section>",
            "</div>",
            '<p class="bom-found" data-found></p>',
            '<div class="bom-shelf">',
            *(card(x) for x in ordered),
            "</div>",
            f'<script type="application/json" id="bom-data">{data}</script>',
            f'<script src="{base}bom.js" defer></script>',
            "</div>",
            "```",
            "",
        ]
    )


def _cell(text: object) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def table(lines: list[Line]) -> str:
    """The same facts as plain tables, for search, print and readers without a script."""
    head = "| Parts | Value | Maker and part number | Order number | Each | JLCPCB stock | Supply |"
    rows = [head, "|---|---|---|---|--:|--:|---|"]
    for x in sorted(lines, key=lambda x: dc.natural(x.refs[0])):
        price = unit_price(x.shops["jlc"]["ladder"], len(x.refs) * QUANTITIES[0])
        cells = [
            ref_list(x.refs),
            " / ".join(x.values),
            f"{x.record['part']['manufacturer']} {x.record['part']['mpn']}",
            x.order,
            f"{price:.4f}",
            f"{x.shops['jlc']['stock']:,}",
            LEVELS[supply(x)][1],
        ]
        rows.append("| " + " | ".join(_cell(c) for c in cells) + " |")
    alt = ["| Replaces | Candidate | Order number | Stock | Relation | Before use |"]
    alt.append("|---|---|---|--:|---|---|")
    for x in sorted(lines, key=lambda x: dc.natural(x.refs[0])):
        for c in x.candidates:
            use = c["check"] if c["status"] == "lead" else f"Not suitable. {c['check']}"
            cells = [
                ref_list(x.refs),
                c["mpn"],
                c["lcsc"],
                f"{candidate_stock(c):,}",
                RELATION[c["relation"]],
                use,
            ]
            alt.append("| " + " | ".join(_cell(v) for v in cells) + " |")
        if x.reason:
            alt.append(f"| {ref_list(x.refs)} | none | | | | {_cell(x.reason)} |")
    return "\n".join(
        ["### Parts", "", *rows, "", "### Records of each part", "", *record_rows(lines), ""]
        + ["### Candidates", "", *alt, ""]
    )


def record_rows(lines: list[Line]) -> list[str]:
    """Where the project names each part: its datasheet facts and the entries of each kind."""
    rows = ["| Parts | Part number | Datasheet facts | " + " | ".join(links.KINDS.values()) + " |"]
    rows.append("|---|---|---|" + "---|" * len(links.KINDS))
    for x in sorted(lines, key=lambda x: dc.natural(x.refs[0])):
        key, (n, unverified) = evidence_key(x.mpn), links.facts(x.mpn)
        note = f", {unverified} not verified" if unverified else ""
        slug = requirement_refs.slug(key)
        cells = [ref_list(x.refs), _cell(x.mpn)]
        cells.append(
            f"[{n} facts{note}](evidence:evidence-register.html#{slug})" if key else "none"
        )
        for found in links.records(x.mpn).values():
            urls = [
                (e.id, e.url if e.url.startswith("repo:") else f"evidence:{e.url}") for e in found
            ]
            cells.append(", ".join(f"[{i}]({u})" for i, u in urls))
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def cost_text(lines: list[Line], fees: dict[str, Any]) -> str:
    rows = ["| Cost in USD | " + " | ".join(f"{q} boards" for q in QUANTITIES) + " |"]
    rows.append("|---|" + "--:|" * len(QUANTITIES))
    sums = [estimate(lines, fees, q) for q in QUANTITIES]
    for key, name in (
        ("parts", "Parts"),
        ("feeders", f"Feeder fee for {sum(x.extended for x in lines)} extended parts"),
        ("joints", "Solder joints and hand soldering"),
        ("fixed", "Setup, stencil and placement check"),
        ("total", "**Total order**"),
    ):
        rows.append(f"| {name} | " + " | ".join(f"{s[key]:.2f}" for s in sums) + " |")
    per = [f"{s['total'] / q:.2f}" for s, q in zip(sums, QUANTITIES, strict=True)]
    rows.append("| **For each board** | " + " | ".join(per) + " |")
    return (
        "\n".join(rows)
        + f"\n\nNot in the figures: {', '.join(fees['not_included'])}. Fees: "
        + f"[JLCPCB]({fees['source']}), read on {fees['read_on']}.\n"
    )


def bom_csv(lines: list[Line], snapshot: dict[str, Any]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        ["References", "Quantity", "Value", "Manufacturer", "MPN", "LCSC", "JLCPCB class"]
        + ["JLCPCB stock", "Unit price USD (5 boards)", "Candidates to check", "Read on"]
    )
    for x in sorted(lines, key=lambda x: dc.natural(x.refs[0])):
        part = x.record["part"]
        price = unit_price(x.shops["jlc"]["ladder"], len(x.refs) * QUANTITIES[0])
        leads = [f"{c['mpn']} ({c['lcsc']})" for c in x.candidates if c["status"] == "lead"]
        writer.writerow(
            [" ".join(x.refs), len(x.refs), " / ".join(x.values), part["manufacturer"], part["mpn"]]
            + [x.order, x.shops["jlc"]["class"], x.shops["jlc"]["stock"], price]
            + ["; ".join(leads), snapshot["date"]]
        )
    return out.getvalue()


def generate(out: Path = dc.OUT, static: Path = art.ART, repo: str = REPO) -> None:
    snapshot, fees = newest_snapshot(), load_fees()
    lines = load_lines(snapshot)
    out.mkdir(parents=True, exist_ok=True)
    static.mkdir(parents=True, exist_ok=True)
    body = dashboard(lines, fees, snapshot, "../_static/", repo)
    (out / "bom-dashboard.md").write_text(body, encoding="utf-8")
    (out / "bom-table.md").write_text(table(lines), encoding="utf-8")
    (out / "bom-cost.md").write_text(cost_text(lines, fees), encoding="utf-8")
    (out / "bom-date.md").write_text(
        f"Stock and prices: public part pages of JLCPCB and LCSC, read on {snapshot['date']}.\n",
        encoding="utf-8",
    )
    (static / "lumnal-bom.csv").write_text(bom_csv(lines, snapshot), encoding="utf-8")


if __name__ == "__main__":
    generate()
