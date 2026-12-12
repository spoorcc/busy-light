# SPDX-License-Identifier: Apache-2.0
"""GND copper coverage of the back layer and the return path of the USB pair (plan 22 S3 item 9; criterion 5 of the S4 trial).

Usage: python3 gnd_coverage.py <board.kicad_pcb> [--min-fraction 0.80]   prints the numbers; exit 1 below the limit, an island
or a pair part not over GND; exit 2 on a usage error.

`coverage(board)` refills the zones of the board object in memory (the file is not written) and returns:
- `fraction`: filled GND copper area on B.Cu (KiCad filled polygons) divided by the board area minus the antenna strip (the
  rule area named `antenna_strip`, HW-005, cut to the board outline);
- `islands`: the number of GND filled polygons (outlines) on B.Cu other than the largest one that no GND track on B.Cu joins to
  the largest one (a chain of such tracks counts). Vias and pads on other layers do not join (the question is the pour of this
  layer);
- `usb_pair_over_gnd`: True when every point of the tracks of the nets of the USB pair, sampled every 0.1 mm, lies over filled
  GND on an adjacent copper layer (the layer next to it in the stack; on two layers the other outer layer). Points inside a pad
  or via of the pair itself, within 0.35 mm of their edge (`RING_MM`), and inside the field of through-hole pads (bounding box of the
  through-hole pads plus the same ring) of a part that carries a pair pad (the connector) are skipped: the plane has a clearance
  hole there by construction (HW-025 amendment, owner decision D81 of 2026-12-11). The pair nets are found with and without
  the sheet prefix (`/USB_DP`); when no pair track is found at all, the value is False (nothing was checked; `pair_tracks` says how many
  were found). Plan 24 part B, owner decision P24-D3 of 2026-12-11.
Needs pcbnew (the KiCad container or a venv with system packages)."""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass

import pcbnew

GND = "GND"
PAIR_NETS = ("USB_DP", "USB_DN")      # the names of the pair without the sheet prefix; `_is_pair` also takes "/USB_DP" and "/USB_DN" (plan 24 part B)
SAMPLE_MM = 0.1
ANTENNA_RULE_AREA = "antenna_strip"
MIN_FRACTION = 0.80
RING_MM = 0.35          # exempt ring around the vias and pads of the pair: the plane has a clearance hole there (HW-025 amendment, owner decision D81)


@dataclass(frozen=True)
class Coverage:
    fraction: float
    islands: int
    usb_pair_over_gnd: bool
    gnd_area_mm2: float
    board_area_mm2: float
    antenna_area_mm2: float
    pair_points_not_over_gnd: int
    pair_tracks: int          # track segments of the pair nets found on the copper layers (plan 24 part B): 0 means nothing was checked, and the check fails


def _mm(v: int) -> float:
    return pcbnew.ToMM(v)


def _area_mm2(poly) -> float:
    return poly.Area() / 1e12                  # nm^2 to mm^2


def _is_pair(net: str, pair_nets) -> bool:
    """True when `net` is one of `pair_nets`, with or without a leading slash (the generated and the stored board name the pair `/USB_DP` and `/USB_DN`)."""
    names = {n.lstrip("/") for n in pair_nets}
    return net.lstrip("/") in names


def _stack(board) -> list[int]:
    n = board.GetCopperLayerCount()
    inner = [pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu][: max(0, n - 2)]
    return [pcbnew.F_Cu, *inner, pcbnew.B_Cu]


def _gnd_fills(board, layer: int, net: str = GND) -> list:
    """Filled polygon sets of the zones of `net` on `layer`."""
    out = []
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(layer):
            continue
        out.append(z.GetFilledPolysList(layer))
    return out


def _components(fills: list) -> list[tuple[object, int, float]]:
    """(poly set, outline index, area in mm2) of every outline of the filled polygons; the area is that of the outline minus its
    holes, found through a one-outline copy."""
    out = []
    for ps in fills:
        for k in range(ps.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(ps.Outline(k))
            for h in range(ps.HoleCount(k)):
                one.AddHole(ps.Hole(k, h))
            out.append((one, k, _area_mm2(one)))
    return out


def _contains(ps, x_mm: float, y_mm: float) -> bool:
    return bool(ps.Contains(pcbnew.VECTOR2I(int(round(x_mm * 1e6)), int(round(y_mm * 1e6)))))


def _islands(board, layer: int) -> int:
    comps = _components(_gnd_fills(board, layer))
    if len(comps) <= 1:
        return 0
    parent = list(range(len(comps)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != GND or t.GetLayer() != layer:
            continue
        ends = (_mm(t.GetStart().x), _mm(t.GetStart().y)), (_mm(t.GetEnd().x), _mm(t.GetEnd().y))
        hit = [{i for i, (ps, _, _) in enumerate(comps) if _contains(ps, *e)} for e in ends]
        joined = hit[0] | hit[1]
        for a in joined:
            parent[find(a)] = find(next(iter(joined)))
    main = max(range(len(comps)), key=lambda i: comps[i][2])
    return len({find(i) for i in range(len(comps))} - {find(main)})


def _board_polygon(board):
    ps = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(ps, False):
        raise ValueError("the board has no closed outline on Edge.Cuts")
    return ps


def _antenna_area(board, outline) -> float:
    total = 0.0
    for z in board.Zones():
        if z.GetIsRuleArea() and z.GetZoneName() == ANTENNA_RULE_AREA:
            strip = pcbnew.SHAPE_POLY_SET(z.Outline())
            strip.BooleanIntersection(outline)
            total += _area_mm2(strip)
    return total


def _over_gnd(board, pair_nets, stack: list[int]) -> tuple[bool, int, int]:
    fills = {lay: [ps for ps in _gnd_fills(board, lay)] for lay in stack}
    skip = []                                          # (net, x, y, radius) of the pads and vias of the pair
    for f in board.GetFootprints():
        for p in f.Pads():
            if _is_pair(p.GetNetname(), pair_nets):
                bb = p.GetBoundingBox()
                skip.append((p.GetNetname(), _mm(p.GetPosition().x), _mm(p.GetPosition().y), max(_mm(bb.GetWidth()), _mm(bb.GetHeight())) / 2))
    items = list(board.GetTracks())
    for v in items:
        if v.GetClass() == "PCB_VIA" and _is_pair(v.GetNetname(), pair_nets):
            skip.append((v.GetNetname(), _mm(v.GetPosition().x), _mm(v.GetPosition().y), _mm(v.GetWidth(pcbnew.F_Cu)) / 2))
    skip = [(net, x, y, r + RING_MM) for net, x, y, r in skip]
    fields = []                                        # (x0, y0, x1, y1) of the through-hole pad field of each part that carries a pair pad
    for f in board.GetFootprints():
        if any(_is_pair(p.GetNetname(), pair_nets) and p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in f.Pads()):
            xs, ys = [], []
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    bb = p.GetBoundingBox()
                    xs += [_mm(bb.GetLeft()), _mm(bb.GetRight())]
                    ys += [_mm(bb.GetTop()), _mm(bb.GetBottom())]
            if xs:
                fields.append((min(xs) - RING_MM, min(ys) - RING_MM, max(xs) + RING_MM, max(ys) + RING_MM))
    bad = 0
    found = 0
    for t in items:
        if t.GetClass() != "PCB_TRACK" or not _is_pair(t.GetNetname(), pair_nets) or t.GetLayer() not in stack:
            continue
        found += 1
        i = stack.index(t.GetLayer())
        adjacent = [stack[j] for j in (i - 1, i + 1) if 0 <= j < len(stack)]
        x0, y0, x1, y1 = _mm(t.GetStart().x), _mm(t.GetStart().y), _mm(t.GetEnd().x), _mm(t.GetEnd().y)
        n = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / SAMPLE_MM)))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            if any(net == t.GetNetname() and math.hypot(x - sx, y - sy) <= r for net, sx, sy, r in skip):
                continue
            if any(fx0 <= x <= fx1 and fy0 <= y <= fy1 for fx0, fy0, fx1, fy1 in fields):
                continue
            if not any(_contains(ps, x, y) for lay in adjacent for ps in fills[lay]):
                bad += 1
    return bad == 0 and found > 0, bad, found          # no pair track found: nothing was checked, so the check fails (plan 24 part B)


def coverage(board, pair_nets: tuple[str, ...] = PAIR_NETS, layer: int = pcbnew.B_Cu) -> Coverage:
    """See the module text. Refills the zones of `board` in memory first."""
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    outline = _board_polygon(board)
    board_area = _area_mm2(outline)
    antenna = _antenna_area(board, outline)
    gnd = sum(c[2] for c in _components(_gnd_fills(board, layer)))
    usable = board_area - antenna
    ok, bad, found = _over_gnd(board, pair_nets, _stack(board))
    return Coverage(
        fraction=gnd / usable if usable > 0 else 0.0,
        islands=_islands(board, layer),
        usb_pair_over_gnd=ok,
        gnd_area_mm2=gnd,
        board_area_mm2=board_area,
        antenna_area_mm2=antenna,
        pair_points_not_over_gnd=bad,
        pair_tracks=found,
    )


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    limit = MIN_FRACTION
    if "--min-fraction" in argv:
        limit = float(argv[argv.index("--min-fraction") + 1])
        args = [a for a in args if a != argv[argv.index("--min-fraction") + 1]]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    c = coverage(pcbnew.LoadBoard(args[0]))
    print(f"gnd_coverage: fraction {c.fraction:.3f} (limit {limit:.2f}), islands {c.islands}, "
          f"usb_pair_over_gnd {c.usb_pair_over_gnd} ({c.pair_points_not_over_gnd} points not over GND, {c.pair_tracks} pair tracks found); "
          f"GND {c.gnd_area_mm2:.1f} mm2 of {c.board_area_mm2:.1f} mm2 minus antenna strip {c.antenna_area_mm2:.1f} mm2")
    return 0 if c.fraction >= limit and c.islands == 0 and c.usb_pair_over_gnd else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
