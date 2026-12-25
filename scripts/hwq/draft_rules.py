# SPDX-License-Identifier: Apache-2.0
"""DRAFT quality rules of plan 34: RQ-15 to RQ-17 and SQ-21 to SQ-23.

They report only: the owner decides when a rule blocks. They have their own policy file, so the
approved policy, thresholds and gate stay as they are. Rule text:
`docs/standards/hw-quality-rules.md`, section 2a.

Usage: python3 -I scripts/hwq/draft_rules.py --policy <json> [--sch <file>] [--pcb <file>]
       [--blocking]
Exit: 0 (report only); with --blocking 1 for a finding; 2 when a file cannot be read.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hwq import pcb, sch
from hwq.findings import Finding
from hwq.sexpr import as_float, as_str, child, children, parse

VIA_RING_MIN_MM = 0.18
PROBE_GROUND_MAX_MM = 10.0
MARK_PAD_CLEAR_MM = 0.15
MARK_MAX_MM = 2.0  # pad edge to mark
SERIES_MIN_OHM = 330.0
EPS = 1e-6
SILK = "F.SilkS"
FAB = "F.Fab"
KEYS = {
    "schema",
    "polarised",
    "ground_nets",
    "probe_pads",
    "mcu",
    "open_drain",
    "removed_parts",
    "enable_pin",
}
VALUE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([kKMRm]?)")
UNIT = {"": 1.0, "R": 1.0, "k": 1e3, "K": 1e3, "M": 1e6, "m": 1e-3}


class DraftPolicyError(ValueError):
    """The draft policy cannot be used."""


def load_draft_policy(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DraftPolicyError(f"cannot read {path}: {exc}") from exc
    found = {k for k in data if not k.startswith("_")}
    if found != KEYS or data["schema"] != 1:
        raise DraftPolicyError(f"keys differ: {sorted(found ^ KEYS)}")
    for name in ("polarised", "probe_pads", "open_drain", "removed_parts"):
        if not data[name]:
            raise DraftPolicyError(f"{name} is empty (an empty list turns its rule off)")
    return dict(data)


@dataclass(frozen=True)
class Mark:
    """A board-level shape on the top silkscreen: a dot (radius > 0) or a line."""

    ax: float
    ay: float
    bx: float
    by: float
    half: float  # dot radius or half of the line width

    @property
    def mid(self) -> tuple[float, float]:
        return (self.ax + self.bx) / 2, (self.ay + self.by) / 2


@dataclass(frozen=True)
class Box:
    x0: float
    y0: float
    x1: float
    y1: float

    def dist(self, x: float, y: float) -> float:
        return math.hypot(max(self.x0 - x, 0, x - self.x1), max(self.y0 - y, 0, y - self.y1))


def read_marks(root: list[Any]) -> list[Mark]:
    out = []
    for n in children(root, "gr_circle"):
        lay = child(n, "layer")
        if lay and as_str(lay[1]) == SILK:
            c, e = child(n, "center"), child(n, "end")
            if c and e:
                x, y = as_float(c[1]), as_float(c[2])
                r = math.hypot(as_float(e[1]) - x, as_float(e[2]) - y)
                out.append(Mark(x, y, x, y, r + _stroke(n) / 2))
    for n in children(root, "gr_line"):
        lay = child(n, "layer")
        s, e = child(n, "start"), child(n, "end")
        if lay and as_str(lay[1]) == SILK and s and e:
            out.append(
                Mark(as_float(s[1]), as_float(s[2]), as_float(e[1]), as_float(e[2]), _stroke(n) / 2)
            )
    return out


def _stroke(n: list[Any]) -> float:
    st = child(n, "stroke")
    w = child(st, "width") if st else None
    return as_float(w[1]) if w else 0.0


def _local(f: pcb.Footprint, x: float, y: float) -> tuple[float, float]:
    """Board point in the footprint frame (inverse of the pad transform of `hwq.pcb`)."""
    t = math.radians(f.rot)
    dx, dy = x - f.x, y - f.y
    return dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t)


def _pad_box(f: pcb.Footprint, p: pcb.Pad) -> Box:
    x, y = _local(f, p.x, p.y)
    return Box(x - p.w / 2, y - p.h / 2, x + p.w / 2, y + p.h / 2)


def bodies(root: list[Any]) -> dict[str, Box]:
    """Body of each footprint in its own frame: the fabrication-layer drawing."""
    out = {}
    for fp in children(root, "footprint"):
        ref = next(
            (as_str(p[2]) for p in children(fp, "property") if as_str(p[1]) == "Reference"), ""
        )
        xs: list[float] = []
        ys: list[float] = []
        for kind in ("fp_line", "fp_rect", "fp_poly"):
            for n in children(fp, kind):
                lay = child(n, "layer")
                if not lay or as_str(lay[1]) != FAB:
                    continue
                pts = child(n, "pts")
                ends = children(pts, "xy") if pts else [child(n, "start"), child(n, "end")]
                for e in ends:
                    if e:
                        xs.append(as_float(e[1]))
                        ys.append(as_float(e[2]))
        if xs:
            out[ref] = Box(min(xs), min(ys), max(xs), max(ys))
    return out


def rq15_marks(board: pcb.Board, root: list[Any], policy: dict[str, Any]) -> list[Finding]:
    """A visible mark whose nearest pad, over all pads of polarised parts, is the right one."""
    marks, body = read_marks(root), bodies(root)
    wanted: dict[str, str] = {}
    for f in board.footprints:
        for rule in policy["polarised"]:
            if re.fullmatch(rule["refs"], f.ref):
                wanted[f.ref] = str(rule["pad"])
    parts = [f for f in board.footprints if f.ref in wanted]
    pads = [(f, p, _pad_box(f, p)) for f in parts for p in f.pads]
    open_pads = [  # the marks are on the top silkscreen: a pad on the bottom does not matter
        (f, _pad_box(f, p))
        for f in board.footprints
        for p in f.pads
        if any(layer in ("F.Cu", "*.Cu") for layer in p.layers)
    ]
    good: set[str] = set()
    for m in marks:
        x, y = m.mid
        near = min(((b.dist(*_local(f, x, y)), f, p) for f, p, b in pads), key=lambda t: t[0])
        dist, f, p = near
        if p.num != wanted[f.ref] or dist > MARK_MAX_MM:
            continue
        shape = [(m.ax, m.ay), m.mid, (m.bx, m.by)]
        own = body.get(f.ref)
        if own and any(own.dist(*_local(f, *q)) < m.half - EPS for q in shape):
            continue  # under the part: not visible after assembly
        if any(
            b.dist(*_local(g, *q)) - m.half < MARK_PAD_CLEAR_MM - EPS
            for g, b in open_pads
            for q in shape
        ):
            continue
        good.add(f.ref)
    return [
        Finding("RQ-15", ref, f"no visible mark at pad {pad}")
        for ref, pad in sorted(wanted.items())
        if ref not in good
    ]


def rq16_via_ring(board: pcb.Board, root: list[Any], policy: dict[str, Any]) -> list[Finding]:
    del root, policy
    return [
        Finding("RQ-16", f"{v.net}@{v.x:.3f},{v.y:.3f}", f"ring {(v.size - v.drill) / 2:.3f} mm")
        for v in board.vias
        if (v.size - v.drill) / 2 < VIA_RING_MIN_MM - EPS
    ]


def rq17_probe_ground(board: pcb.Board, root: list[Any], policy: dict[str, Any]) -> list[Finding]:
    del root
    points = [f for f in board.footprints if f.ref.startswith("TP")]
    ground = [p for f in points for p in f.pads if p.net in policy["ground_nets"]]
    out = []
    for ref in policy["probe_pads"]:
        own = [p for f in points if f.ref == ref for p in f.pads]
        if not own:
            out.append(Finding("RQ-17", ref, "test pad not found"))
            continue
        d = min((math.hypot(g.x - own[0].x, g.y - own[0].y) for g in ground), default=math.inf)
        if d > PROBE_GROUND_MAX_MM:
            out.append(Finding("RQ-17", ref, f"nearest ground test pad at {d:.1f} mm"))
    return out


def ohms(value: str) -> float | None:
    m = VALUE_RE.match(value)
    return float(m.group(1)) * UNIT[m.group(2)] if m else None


def _resistor(s: sch.Symbol) -> bool:
    return s.lib_id.split(":")[-1].startswith("R") and len(s.pins) == 2  # noqa: PLR2004


def sq21_open_drain(s: sch.Schematic, nets: sch.Nets, policy: dict[str, Any]) -> list[Finding]:
    """No processor pin on the net of an open-drain output, nor behind a too small resistor."""
    by_ref = {x.ref: x for x in s.symbols}
    out = []
    for od in policy["open_drain"]:
        where = f"{od['ref']}.{od['pin']}"
        net = nets.net_of(od["ref"], od["pin"])
        if net is None:
            out.append(Finding("SQ-21", where, "open-drain pin not found"))
            continue
        if any(m.ref == policy["mcu"] for m in nets.members(net)):
            out.append(Finding("SQ-21", where, "processor pin without a series resistor"))
        for m in nets.members(net):
            r = by_ref.get(m.ref)
            if r is None or not _resistor(r):
                continue
            far = nets.net_of(r.ref, next(p.num for p in r.pins if p.num != m.pin))
            value = ohms(r.value)
            if far is None or not any(x.ref == policy["mcu"] for x in nets.members(far)):
                continue
            if nets.name_of(far) in ("+3V3", "+5V", "GND"):
                continue
            if value is None or value < SERIES_MIN_OHM:
                out.append(Finding("SQ-21", where, f"{r.ref} is {r.value}, below 330 ohm"))
    return out


def sq22_removed(s: sch.Schematic, nets: sch.Nets, policy: dict[str, Any]) -> list[Finding]:
    del nets
    out = []
    for x in s.symbols:
        for r in policy["removed_parts"]:
            if x.ref == r["ref"] or (r["value"] and x.value == r["value"]):
                out.append(Finding("SQ-22", x.ref, "the owner removed this part"))
                break
    return out


def sq23_enable(s: sch.Schematic, nets: sch.Nets, policy: dict[str, Any]) -> list[Finding]:
    """The enable net holds the pin and one resistor of enough ohms to the supply, no more."""
    by_ref = {x.ref: x for x in s.symbols}
    e = policy["enable_pin"]
    where = f"{e['ref']}.{e['pin']}"
    net = nets.net_of(e["ref"], e["pin"])
    if net is None:
        return [Finding("SQ-23", where, "enable pin not found")]
    others = [m for m in nets.members(net) if (m.ref, m.pin) != (e["ref"], e["pin"])]
    if len(others) != 1 or others[0].ref not in by_ref or not _resistor(by_ref[others[0].ref]):
        names = ", ".join(sorted(f"{m.ref}.{m.pin}" for m in others)) or "nothing"
        return [Finding("SQ-23", where, f"not behind one resistor: {names}")]
    r = by_ref[others[0].ref]
    far = nets.net_of(r.ref, next(p.num for p in r.pins if p.num != others[0].pin))
    value = ohms(r.value)
    if far is None or nets.name_of(far) != e["supply"]:
        return [Finding("SQ-23", where, f"{r.ref} does not go to {e['supply']}")]
    if value is None or value < e["min_ohm"]:
        return [Finding("SQ-23", where, f"{r.ref} is {r.value}, below {e['min_ohm'] / 1000:g}k")]
    return []


BOARD_RULES: dict[str, Callable[[pcb.Board, list[Any], dict[str, Any]], list[Finding]]] = {
    "RQ-15": rq15_marks,
    "RQ-16": rq16_via_ring,
    "RQ-17": rq17_probe_ground,
}
SHEET_RULES: dict[str, Callable[[sch.Schematic, sch.Nets, dict[str, Any]], list[Finding]]] = {
    "SQ-21": sq21_open_drain,
    "SQ-22": sq22_removed,
    "SQ-23": sq23_enable,
}


def check_board(path: Path, policy: dict[str, Any]) -> dict[str, list[Finding]]:
    board = pcb.load(path)
    root = parse(path.read_text(encoding="utf-8"))
    return {k: fn(board, root, policy) for k, fn in BOARD_RULES.items()}


def check_sheet(path: Path, policy: dict[str, Any]) -> dict[str, list[Finding]]:
    s = sch.load(path)
    nets = sch.Nets(s)
    return {k: fn(s, nets, policy) for k, fn in SHEET_RULES.items()}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="draft quality rules of plan 34 (report only)")
    ap.add_argument("--policy", type=Path, required=True)
    ap.add_argument("--sch", type=Path)
    ap.add_argument("--pcb", type=Path)
    ap.add_argument("--blocking", action="store_true")
    args = ap.parse_args(argv)
    found: dict[str, list[Finding]] = {}
    try:
        policy = load_draft_policy(args.policy)
        if args.sch:
            found.update(check_sheet(args.sch, policy))
        if args.pcb:
            found.update(check_board(args.pcb, policy))
    except (OSError, ValueError) as exc:
        print(f"draft rules: NOT RUN - {exc}")
        return 2
    for rule in (*SHEET_RULES, *BOARD_RULES):
        if rule not in found:
            print(f"{rule} NOT RUN (no input file)")
            continue
        items = found[rule]
        print(f"{rule} {'FAIL' if items else 'PASS'} ({len(items)})")
        for f in items[:10]:
            print(f"    {f.where}: {f.message}")
        if len(items) > 10:  # noqa: PLR2004
            print(f"    and {len(items) - 10} more")
    bad = any(found.values())
    return 1 if bad and args.blocking else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
