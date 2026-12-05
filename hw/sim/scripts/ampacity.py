# SPDX-License-Identifier: Apache-2.0
"""Track ampacity by IPC-2221 and the connector margin at a stated current (plan 13 S1; HW-020).

Usage: python3 ampacity.py <board.kicad_pcb> [--current 1.72] [--nets VBUS,VBUS_IC] [--rise 10]
       Reads the tracks of the board as text (no KiCad needed, nothing is written), prints
       one record per net, exits 1 when a
       net has a track narrower than the IPC-2221 width for the current, or has no track.

IPC-2221: I = k x dT^0.44 x A^0.725, I in A, dT in K, A in mil^2 (width x thickness); k = 0.048
external, 0.024 internal.
Screening, not a thermal result: IPC-2221 is a fit to old test data (it is conservative for external
layers at small widths); it
ignores the planes that share the current, the length of a narrow stub, vias, pads, neighbouring
heat and the housing.
Every segment of the net is judged, so a thin stub that carries one LED shows as narrow; the report
lists counts and lengths so the
reader can tell a main path from a stub. The connector rating comes from hw/evidence/parts/usb-c-
receptacle.yaml (unverified).
Copper: 35 um outer and 15.2 um inner (the stack-ups read on 2026-11-08, as in pcb_power_check.py).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "hw" / "evidence" / "parts" / "usb-c-receptacle.yaml"
K_EXTERNAL, K_INTERNAL = 0.048, 0.024
COPPER_OUTER_UM, COPPER_INNER_UM = 35.0, 15.2
RISE_K = 10.0  # [PLAN] HW-020 / plan 13 S1: a [10] K rise
MIL_MM, MIL_UM = 0.0254, 25.4
OUTER_LAYERS = ("F.Cu", "B.Cu")


def _area_mil2(width_mm: float, copper_um: float) -> float:
    return (width_mm / MIL_MM) * (copper_um / MIL_UM)


def current_a(
    width_mm: float,
    copper_um: float = COPPER_OUTER_UM,
    rise_k: float = RISE_K,
    internal: bool = False,
) -> float:
    k = K_INTERNAL if internal else K_EXTERNAL
    return k * rise_k**0.44 * _area_mil2(width_mm, copper_um) ** 0.725


def width_mm(
    current: float,
    copper_um: float = COPPER_OUTER_UM,
    rise_k: float = RISE_K,
    internal: bool = False,
) -> float:
    """Narrowest track in mm that carries `current` A at `rise_k` K rise."""
    k = K_INTERNAL if internal else K_EXTERNAL
    area = (current / (k * rise_k**0.44)) ** (1.0 / 0.725)
    return area / (copper_um / MIL_UM) * MIL_MM


def rise_k(
    current: float, width: float, copper_um: float = COPPER_OUTER_UM, internal: bool = False
) -> float:
    """Temperature rise in K of a track of `width` mm that carries `current` A."""
    k = K_INTERNAL if internal else K_EXTERNAL
    return (current / (k * _area_mil2(width, copper_um) ** 0.725)) ** (1.0 / 0.44)


_SEG = re.compile(
    r"\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)\s*"
    r"\(width ([\d.]+)\)\s*"
    r'\(layer "([^"]+)"\)\s*\(net "([^"]*)"\)'
)


def parse_tracks(text: str):
    """Segments of a .kicad_pcb text as dicts (net, layer, width_mm, length_mm). Vias, arcs and
    zones are not read."""
    out = []
    for m in _SEG.finditer(text):
        x0, y0, x1, y1, w = (float(m.group(i)) for i in range(1, 6))
        out.append(
            {
                "net": m.group(7),
                "layer": m.group(6),
                "width_mm": w,
                "length_mm": math.hypot(x1 - x0, y1 - y0),
            }
        )
    return out


def _need(layer: str, current: float, rise: float) -> float:
    inner = layer not in OUTER_LAYERS
    return width_mm(current, COPPER_INNER_UM if inner else COPPER_OUTER_UM, rise, internal=inner)


def check_net(tracks, net: str, current: float, rise: float = RISE_K) -> dict:
    """Judge every segment of `net` against the IPC-2221 width for `current` on its own layer.
    ok is None when the net has no segment."""
    segs = [t for t in tracks if t["net"] == net]
    if not segs:
        return {"net": net, "current_a": current, "segments": 0, "ok": None}
    narrow = [t for t in segs if t["width_mm"] + 1e-9 < _need(t["layer"], current, rise)]
    return {
        "net": net,
        "current_a": current,
        "rise_k": rise,
        "segments": len(segs),
        "min_width_mm": min(t["width_mm"] for t in segs),
        "required_width_mm": round(max(_need(t["layer"], current, rise) for t in segs), 4),
        "narrow_count": len(narrow),
        "narrow_length_mm": round(sum(t["length_mm"] for t in narrow), 2),
        "total_length_mm": round(sum(t["length_mm"] for t in segs), 2),
        "by_width": {
            str(w): {
                "segments": sum(1 for t in segs if t["width_mm"] == w),
                "length_mm": round(sum(t["length_mm"] for t in segs if t["width_mm"] == w), 2),
            }
            for w in sorted({t["width_mm"] for t in segs})
        },
        "ok": not narrow,
    }


def connector_rating_a(path: Path = EVIDENCE) -> float:
    """Current rating of the VBUS contacts together from the evidence file (claim USB-C-
    RECEPTACLE.vbus_current_rating, unverified)."""
    import yaml  # noqa: PLC0415

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return float(
        next(c["max"] for c in data["claims"] if c["id"] == "USB-C-RECEPTACLE.vbus_current_rating")
    )


def connector_margin(current: float, rating: float) -> float:
    """Rating divided by current."""
    return rating / current


def main(argv) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--current", type=float, default=1.72)
    ap.add_argument("--nets", default="VBUS,VBUS_IC")
    ap.add_argument("--rise", type=float, default=RISE_K)
    args = ap.parse_args(argv)
    tracks = parse_tracks(Path(args.board).read_text(encoding="utf-8"))
    res = {
        "board": args.board,
        "current_a": args.current,
        "rise_k": args.rise,
        "nets": [check_net(tracks, n, args.current, args.rise) for n in args.nets.split(",")],
    }
    rating = connector_rating_a()
    res["connector"] = {
        "rating_a": rating,
        "margin": round(connector_margin(args.current, rating), 2),
        "basis": "hw/evidence/parts/usb-c-receptacle.yaml, unverified",
    }
    print(json.dumps(res, indent=1))
    return 0 if all(n["ok"] for n in res["nets"]) and res["connector"]["margin"] >= 1.0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
