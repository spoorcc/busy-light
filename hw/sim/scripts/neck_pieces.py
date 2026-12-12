# SPDX-License-Identifier: Apache-2.0
"""Narrow pieces of power rails and what the proposed RQ-01 change (plan 23, A) would accept.

Usage: python3 neck_pieces.py <board.kicad_pcb>... [--variant current|share] [--json out.json]

Reads each board as text with the gate's own loader (`scripts/hwq`, no KiCad needed, nothing is written). For every
width step that `hwq.rules_pcb.rq01_width_continuity` reports on a rail, it finds the narrow *piece*: the maximal chain of
segments of one net, layer and width that meet in plain two-segment nodes (no pad, via or branch). It reports the pieces and
their summed length (the finding count of the gate counts nodes: a piece between two wide tracks is two findings).

A piece qualifies for rule A of plan 23 when it lies on an outer layer, its width reaches the minimum of its rail and its summed
length is at most the limit of the rail. Variant `current` (default) is the revised proposal (+3V3 only, a current-based minimum
width); variant `share` is the first draft (75 % of the class width, four rails). The class widths are a copy of
`hw/kicad/gen/pcb_rules.NET_WIDTH` for the analysis (a test compares the two texts). This is an analysis of what a rule would
accept; it does not judge current or heat (see `ampacity.py`, which is a screening only).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from hwq import pcb as hwpcb  # noqa: E402
from hwq.rules_pcb import WIDTH_EPS, Nodes, _pt  # noqa: E402
from hwq.thresholds import DEFAULT  # noqa: E402

CLASS_WIDTH = {
    "VBUS": 0.65,
    "VBUS_IC": 0.65,
    "+5V": 0.6,
    "+3V3": 0.3,
}  # copy of pcb_rules.NET_WIDTH
TOL_MM = 0.001
# Variant "share" (first draft of plan 23, A): a piece of at least 75 % of the class width, all four rails.
SHARE = 0.75
SHARE_LIMIT_MM = {"VBUS": 1.0, "VBUS_IC": 1.0, "+5V": 2.0, "+3V3": 2.0}
# Variant "current" (plan 23, revised A): +3V3 only; the minimum width is 1.5 times the IPC-2221 width for the +3V3 case
# current of `pcb_power_check` (0.5 A, 10 K rise, outer layer: 0.115 mm, see ampacity.width_mm), the limit 2.0 mm.
CURRENT_RULE = {
    "+3V3": (0.173, 2.0)
}  # rail: (minimum width in mm, limit of the summed piece length in mm)
OUTER = ("F.Cu", "B.Cu")


def _chain(nodes: Nodes, board: hwpcb.Board, start: int) -> list[int]:
    """The segments of the piece that contains segment `start`."""
    seg = board.segments
    seen = {start}
    todo = [start]
    while todo:
        i = todo.pop()
        for end in ((seg[i].ax, seg[i].ay), (seg[i].bx, seg[i].by)):
            key = (seg[i].net, seg[i].layer, *_pt(*end))
            ends = nodes.ends.get(key, [])
            if len(ends) != 2 or nodes.touches(key):  # noqa: PLR2004
                continue
            for j, _which in ends:
                if j not in seen and abs(seg[j].width - seg[i].width) <= WIDTH_EPS:
                    seen.add(j)
                    todo.append(j)
    return sorted(seen)


def _qualifies(piece: dict, variant: str) -> bool:
    net = piece["net"]
    if variant == "share":
        return (
            piece["width"] >= SHARE * piece["class_width"] - TOL_MM
            and piece["length_mm"] <= SHARE_LIMIT_MM[net] + 1e-9
        )
    if net not in CURRENT_RULE:
        return False
    min_w, limit = CURRENT_RULE[net]
    return piece["width"] >= min_w - 1e-9 and piece["length_mm"] <= limit + 1e-9


def analyse(path: Path, variant: str = "current") -> dict:
    board = hwpcb.load(path)
    nodes = Nodes(board, DEFAULT)
    pieces: dict[tuple[int, ...], dict] = {}
    findings = 0
    for key, s1, s2 in nodes.two_end_nodes():
        net = key[0]
        if net not in CLASS_WIDTH or abs(s1.width - s2.width) <= WIDTH_EPS or nodes.touches(key):
            continue
        narrow = s1 if s1.width < s2.width else s2
        far = (
            (narrow.bx, narrow.by)
            if _pt(narrow.ax, narrow.ay) == _pt(key[2], key[3])
            else (narrow.ax, narrow.ay)
        )
        if narrow.length <= DEFAULT.neck_max_mm and nodes.pad_at(net, key[1], *far) is not None:
            continue  # the neck at a pad that RQ-01 already allows
        findings += 1
        idx = board.segments.index(narrow)
        chain = tuple(_chain(nodes, board, idx))
        piece = pieces.setdefault(
            chain, {"net": net, "layer": key[1], "width": narrow.width, "findings": 0}
        )
        piece["findings"] += 1
        piece["length_mm"] = sum(board.segments[i].length for i in chain)
        piece["segments"] = len(chain)
    out = []
    for piece in pieces.values():
        cls = CLASS_WIDTH[piece["net"]]
        piece["class_width"] = cls
        piece["ratio"] = piece["width"] / cls
        piece["qualifies"] = piece["layer"] in OUTER and _qualifies(piece, variant)
        out.append(piece)
    return {
        "board": str(path),
        "findings": findings,
        "pieces": len(out),
        "findings_left_after_A": sum(p["findings"] for p in out if not p["qualifies"]),
        "detail": sorted(out, key=lambda p: (p["net"], -p["length_mm"])),
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("boards", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--variant", choices=("current", "share"), default="current")
    args = ap.parse_args(argv)
    results = [analyse(p, args.variant) for p in args.boards]
    by_net: dict[str, int] = defaultdict(int)
    for r in results:
        print(
            f"{r['board']}: findings {r['findings']}, pieces {r['pieces']}, left after A {r['findings_left_after_A']}"
        )
        for p in r["detail"]:
            by_net[p["net"]] += p["findings"]
    print(
        "findings per net:",
        dict(by_net),
        "total",
        sum(r["findings"] for r in results),
        "pieces",
        sum(r["pieces"] for r in results),
        "left",
        sum(r["findings_left_after_A"] for r in results),
    )
    if args.json:
        args.json.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
