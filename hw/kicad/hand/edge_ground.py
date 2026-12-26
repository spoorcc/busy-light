# SPDX-License-Identifier: Apache-2.0
"""Ground frame at the board edge (plan 34 L4, L5): a narrow GND zone on B.Cu with a row of GND vias to the In1 plane.

Usage: python3 edge_ground.py <in.kicad_pcb> <out.kicad_pcb> [report.json]      (needs pcbnew; fill the zones afterwards)
A row of vias on the In1 plane alone joins nothing, so the row gets a frame of 1.2 mm on B.Cu. The rest of B.Cu stays without a pour
(ADR-0028). The frame ends at the antenna strip and the connector. The report lists the gaps along the edge above GAP_MAX (L4) and
the signal vias without a GND via within RETURN_MAX (L5)."""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

GAP_MAX = 10.0             # mm along the via row
STEP_MM = 7.0              # mm wanted between two vias, so a blocked spot leaves room for the next one
R_OUT, R_IN = 28.9, 27.7   # frame radii: copper to edge 0.35 mm at the edge radius 29.25 mm
R_VIA = (28.45, 28.35, 28.25, 28.15)
ZONE_NAME = "edge_gnd"
RETURN_MAX = 2.0
PAD_GAP = 0.45             # mm from the middle of a via to a pad: via radius 0.30 and 0.15 of solder mask
SUPPLY = ("GND", "+5V")


def row(free, step_deg: float, fine_deg: float = 0.5) -> list[tuple[float, float]]:
    """(angle, radius) of the vias: every `step_deg` the free spot nearest to the wanted angle; `free(angle)` gives a radius or None."""
    out = []
    n = round(360 / step_deg)
    for k in range(n):
        want = k * 360 / n
        for i in range(int(360 / n / 2 / fine_deg) + 1):
            hit = next(((a % 360, r) for a in (want + i * fine_deg, want - i * fine_deg) for r in (free(a % 360),) if r is not None), None)
            if hit:
                if not any(abs((hit[0] - a + 180) % 360 - 180) < 2 for a, _ in out):
                    out.append(hit)
                break
    return sorted(out)


def gaps(angles: list[float], radius: float, limit: float = GAP_MAX) -> list[tuple[float, float, float]]:
    """(from, to, mm) of every gap along the row above `limit`, angles in degrees."""
    a = sorted(angles)
    return [(p, q, round(math.radians((q - p) % 360) * radius, 1)) for p, q in zip(a, a[1:] + a[:1]) if math.radians((q - p) % 360) * radius > limit]


def lonely(vias: list[tuple[str, tuple[float, float]]], reach: float = RETURN_MAX) -> list[tuple[str, float, float, float]]:
    """(net, x, y, distance) of the signal vias without a GND via within `reach`."""
    gnd = [c for n, c in vias if n == "GND"]
    out = []
    for n, c in vias:
        if n in SUPPLY:
            continue
        d = min((math.dist(c, g) for g in gnd), default=math.inf)
        if d > reach:
            out.append((n, c[0], c[1], round(d, 2)))
    return sorted(out)


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        sys.exit(__doc__)
    import kit  # noqa: PLC0415
    import pcbnew  # noqa: PLC0415
    import pcb_full as P  # noqa: PLC0415
    from pcb_finish import in_board_test  # noqa: PLC0415
    board = pcbnew.LoadBoard(argv[1])
    model = kit.Model(board)
    in_board = in_board_test(board)
    rules = []
    for z in board.Zones():
        if z.GetIsRuleArea() and (z.GetDoNotAllowVias() or z.GetDoNotAllowZoneFills()):
            rules.append(z)

    def at(a, r):
        return P.CX + r * math.cos(math.radians(a)), P.CY - r * math.sin(math.radians(a))

    def free(a):
        for r in R_VIA:
            c = kit.r4(at(a, r))
            if not in_board(c[0], c[1], 0.65) or model.via_gap("GND", c) < kit.CL + 0.02:
                continue
            if any(kit.inside(c, poly) or min(kit.pt_seg(c, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))) < PAD_GAP for _, poly, *_ in model.pads):
                continue                                  # not in or at an open pad, also a ground pad: solder would flow into the via
            q = pcbnew.VECTOR2I(kit.mm(c[0]), kit.mm(c[1]))
            if any(z.Outline().Collide(q, kit.mm(0.35)) for z in rules):
                continue
            return r
        return None

    spots = row(free, math.degrees(STEP_MM / R_VIA[0]))
    for a, r in spots:
        model.add_via("GND", kit.r4(at(a, r)))
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(board.FindNet("GND"))
    zone.SetZoneName(ZONE_NAME)
    zone.SetMinThickness(kit.mm(0.25))
    zone.SetLocalClearance(kit.mm(0.2))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.SetAssignedPriority(5)
    outline = zone.Outline()
    outline.NewOutline()
    for k in range(360):
        outline.Append(*(kit.mm(v) for v in at(k, R_OUT)))
    outline.NewHole()
    for k in range(360):
        outline.Append(*(kit.mm(v) for v in at(-k, R_IN)), -1, 0)          # hole 0; without the index the points go to the outer line
    board.Add(zone)
    pcbnew.SaveBoard(argv[2], board)
    res = {"vias": len(spots), "gaps": gaps([a for a, _ in spots], R_VIA[0]), "signal_vias_without_ground": lonely([(n, c) for n, c, _, _ in model.vias])}
    if len(argv) == 4:
        with open(argv[3], "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
            f.write("\n")
    print(json.dumps(res))
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
