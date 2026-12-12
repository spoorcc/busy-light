# SPDX-License-Identifier: Apache-2.0
"""Committed golden fixtures of plan 22 (S0 item 10): the S0 netlist graph and the fixed parts.

Usage: python3 golden_fixtures.py <full dir or netlist file> <board.kicad_pcb> <out dir> [--tag golden-22-s0]
Writes <out dir>/<tag>-netgraph.json and <out dir>/<tag>-fixed.json.

- netgraph: for every net of the KiCad netlist (the `kicad.net` written by run_full.sh, or a copy such as
  tests/data/board.net), the sorted list of "ref.pin"; net names with the leading "/" stripped. The S2a/S2b/S3
  equivalence tests compare a new netlist with it through an explicit allow list.
- fixed: position (mm), rotation (degrees) and side of the parts the housing fixes (plan 22 C3: J1, U9, SW1, D1 to
  D36) and every Edge.Cuts item of the board (outline and notches), as read from the board file.

The board and the netlist are read as text with scripts/hwq/sexpr.py (no pcbnew), so the script runs on the host.
Exit 0 written; 2 usage error or a fixed part missing from the board.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from hwq import sexpr  # noqa: E402

FIXED_REFS = ("J1", "U9", "SW1", *(f"D{i}" for i in range(1, 37)))
EDGE_KINDS = ("gr_line", "gr_arc", "gr_circle", "gr_rect", "gr_poly")


def _round(v: float) -> float:
    return round(v, 6)


def netgraph(netlist_text: str) -> dict[str, list[str]]:
    """Net name (leading "/" stripped) -> sorted "ref.pin" of the KiCad s-expression netlist."""
    root = sexpr.parse(netlist_text)
    nets = sexpr.child(root, "nets")
    if nets is None:
        raise ValueError("netlist has no (nets ...)")
    out: dict[str, list[str]] = {}
    for net in sexpr.children(nets, "net"):
        name_node = sexpr.child(net, "name")
        if name_node is None:
            raise ValueError("net without a name")
        name = sexpr.as_str(name_node[1]).removeprefix("/")
        nodes = []
        for node in sexpr.children(net, "node"):
            ref, pin = sexpr.child(node, "ref"), sexpr.child(node, "pin")
            if ref is None or pin is None:
                raise ValueError(f"node without ref or pin in net {name}")
            nodes.append(f"{sexpr.as_str(ref[1])}.{sexpr.as_str(pin[1])}")
        out[name] = sorted(nodes)
    return dict(sorted(out.items()))


def _point(node: list[Any] | None) -> list[float] | None:
    return None if node is None else [_round(sexpr.as_float(node[1])), _round(sexpr.as_float(node[2]))]


def fixed(board_text: str, refs: tuple[str, ...] = FIXED_REFS) -> dict[str, Any]:
    """Poses of the fixed parts and the Edge.Cuts items of a .kicad_pcb text."""
    root = sexpr.parse(board_text)
    poses: dict[str, dict[str, Any]] = {}
    for fp in sexpr.children(root, "footprint"):
        ref = None
        for prop in sexpr.children(fp, "property"):
            if sexpr.as_str(prop[1]) == "Reference":
                ref = sexpr.as_str(prop[2])
        if ref not in refs:
            continue
        at = sexpr.child(fp, "at")
        layer = sexpr.child(fp, "layer")
        if at is None or layer is None:
            raise ValueError(f"{ref}: footprint without at or layer")
        rot = _round(sexpr.as_float(at[3])) if len(at) > 3 else 0.0
        poses[ref] = {
            "x": _round(sexpr.as_float(at[1])),
            "y": _round(sexpr.as_float(at[2])),
            "rot": rot,
            "side": "B" if sexpr.as_str(layer[1]).startswith("B.") else "F",
        }
    edges = []
    for item in root[1:]:
        kind = sexpr.head(item)
        if kind not in EDGE_KINDS:
            continue
        layer = sexpr.child(item, "layer")
        if layer is None or sexpr.as_str(layer[1]) != "Edge.Cuts":
            continue
        entry: dict[str, Any] = {"kind": kind}
        for key in ("start", "mid", "end", "center"):
            pt = _point(sexpr.child(item, key))
            if pt is not None:
                entry[key] = pt
        edges.append(entry)
    edges.sort(key=lambda e: json.dumps(e, sort_keys=True))
    return {"footprints": dict(sorted(poses.items())), "edge_cuts": edges}


def diff_fixed(actual: dict[str, Any], golden: dict[str, Any], tol: float = 0.01) -> list[str]:
    """Differences between two `fixed` records (plan 22 S3 item 11): a part missing, extra or on the other side; a position or
    an angle more than `tol` (mm, degrees) away; an Edge.Cuts item that differs by more than `tol` in any coordinate or in
    kind. Empty list when the housing-fixed parts and the outline are as in the golden record."""
    out: list[str] = []
    a_fp, g_fp = actual["footprints"], golden["footprints"]
    for ref in sorted(set(a_fp) | set(g_fp)):
        if ref not in a_fp:
            out.append(f"{ref}: missing from the board")
            continue
        if ref not in g_fp:
            out.append(f"{ref}: not in the golden record")
            continue
        a, g = a_fp[ref], g_fp[ref]
        if a["side"] != g["side"]:
            out.append(f"{ref}: side {a['side']} instead of {g['side']}")
        for key in ("x", "y"):
            if abs(a[key] - g[key]) > tol:
                out.append(f"{ref}: {key} {a[key]} instead of {g[key]}")
        turn = abs(((a["rot"] - g["rot"]) + 180.0) % 360.0 - 180.0)
        if turn > tol:
            out.append(f"{ref}: rotation {a['rot']} instead of {g['rot']}")
    a_ed, g_ed = actual["edge_cuts"], golden["edge_cuts"]
    if len(a_ed) != len(g_ed):
        out.append(f"edge cuts: {len(a_ed)} items instead of {len(g_ed)}")
        return out
    for i, (a, g) in enumerate(zip(a_ed, g_ed)):
        if a["kind"] != g["kind"] or set(a) != set(g):
            out.append(f"edge cuts item {i}: {a['kind']} instead of {g['kind']}")
            continue
        for key in ("start", "mid", "end", "center"):
            if key in a and any(abs(p - q) > tol for p, q in zip(a[key], g[key])):
                out.append(f"edge cuts item {i}: {key} {a[key]} instead of {g[key]}")
    return out


def write(netlist: Path, board: Path, out_dir: Path, tag: str) -> tuple[Path, Path]:
    graph = netgraph(netlist.read_text(encoding="utf-8"))
    fix = fixed(board.read_text(encoding="utf-8"))
    missing = [r for r in FIXED_REFS if r not in fix["footprints"]]
    if missing:
        raise KeyError(f"fixed parts missing from the board: {', '.join(missing)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    g_path, f_path = out_dir / f"{tag}-netgraph.json", out_dir / f"{tag}-fixed.json"
    g_path.write_text(json.dumps(graph, indent=1) + "\n", encoding="utf-8")
    f_path.write_text(json.dumps(fix, indent=1) + "\n", encoding="utf-8")
    return g_path, f_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("full", type=Path, help="run_full.sh output dir (kicad.net) or a netlist file")
    ap.add_argument("board", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--tag", default="golden-22-s0")
    a = ap.parse_args(argv)
    netlist = a.full / "kicad.net" if a.full.is_dir() else a.full
    if not netlist.is_file() or not a.board.is_file():
        print(f"golden_fixtures: no such file: {netlist if not netlist.is_file() else a.board}")
        return 2
    try:
        paths = write(netlist, a.board, a.out, a.tag)
    except (KeyError, ValueError) as exc:
        print(f"golden_fixtures: {exc}")
        return 2
    for p in paths:
        print(f"golden_fixtures: wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
