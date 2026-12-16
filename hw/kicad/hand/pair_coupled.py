# SPDX-License-Identifier: Apache-2.0
"""The USB pair drawn as a coupled pair, flow-through at the ESD array (RQ-09, RQ-11).

Usage: python3 pair_coupled.py <placed.kicad_pcb> <out.kicad_pcb> [report.json]
A person draws the pair as two lines side by side. CENTRE is the hand-given middle line from the ESD array U16 to the module:
D+ runs COUPLE/2 to its right, D- to its left, so the two keep one gap and no line needs a length bump. Before U16 the two lines
run from J1 on B.Cu, change layer once each and enter the pads of the north row (J1_SIDE); they leave through the pads of the
south row, so the connector side and the protected side of the array do not share copper. CC1 and CC2 cross the array the same way
(a straight piece between the two pads of the line); the router joins them on both sides.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

WIDTH = 0.2
GAP = 0.2                      # edge gap of the coupled lines (mm); no impedance figure is claimed for it
COUPLE = WIDTH + GAP
THROUGH = (("1", "10"), ("2", "9"), ("3", "8"), ("4", "7"), ("5", "6"))     # pads of U16 on one net, across the part
# middle line from below U16 to the module, legs in 45 degree directions
CENTRE = [(58.0, 40.5), (54.2, 40.5), (46.05, 32.35), (26.9, 32.35)]
# first and last pieces of each line: from the pad of U16 to the offset line, and from the offset line to the module pad
START = {"/USB_DP": [(58.5, 39.75), (58.5, 40.1), (58.3, 40.3)], "/USB_DN": [(59.0, 39.75), (59.0, 40.3), (58.6, 40.7)]}
END = {"/USB_DP": [(26.1, 32.15), (24.9, 33.35), (24.9, 34.1)], "/USB_DN": [(26.27, 32.55), (25.7, 33.12), (25.7, 34.1)]}
# connector side: {net: (B.Cu points from the J1 pad to the via, F.Cu points from the via to the pad of U16)}
J1_SIDE = {
    "/USB_DN": ([(63.04, 39.58), (61.58, 39.58), (59.65, 37.65), (59.65, 37.35)],
                [(59.65, 37.35), (59.0, 38.0), (59.0, 38.65)]),
    "/USB_DP": ([(63.04, 40.42), (61.85, 40.42), (59.48, 38.05), (58.42, 38.05)],
                [(58.42, 38.05), (58.5, 38.13), (58.5, 38.65)]),
}
SIDE = {"/USB_DP": 1.0, "/USB_DN": -1.0}       # +1: right of the direction of travel


def offset(pts, d):
    """The polyline at distance d to the right of `pts` (screen axes, y down), with mitred corners."""
    lines = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        lines.append(((ax - uy * d, ay + ux * d), (ux, uy), (bx - uy * d, by + ux * d)))
    out = [lines[0][0]]
    for (p, u, pe), (q, v, _) in zip(lines, lines[1:]):
        cross = u[0] * v[1] - u[1] * v[0]
        if abs(cross) < 1e-9:
            out.append(pe)
            continue
        k = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / cross
        out.append((p[0] + k * u[0], p[1] + k * u[1]))
    out.append(lines[-1][2])
    return [(round(x, 4), round(y, 4)) for x, y in out]


def tie(a, b):
    """The tie between the two J1 pads of one line: 45 degrees through the middle between the pads of the other line, with a short
    straight piece at both ends (equal room to both neighbours, so it keeps the full width)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    end = (abs(dx) - abs(dy)) / 2
    step = math.copysign(end, dx)
    return [a, (round(a[0] + step, 4), a[1]), (round(b[0] - step, 4), b[1]), b]


def legs(pts):
    """Consecutive points without zero-length and collinear pieces."""
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 1e-3:
            continue
        if len(out) > 1:
            a, b = out[-2], out[-1]
            u, v = (b[0] - a[0], b[1] - a[1]), (p[0] - b[0], p[1] - b[1])
            if abs(u[0] * v[1] - u[1] * v[0]) < 1e-6 and u[0] * v[0] + u[1] * v[1] > 0:
                out.pop()
        out.append(p)
    return out


def line(net):
    """The F.Cu polyline of one line from its south pad of U16 to its module pad."""
    return legs(START[net] + offset(CENTRE, SIDE[net] * COUPLE / 2)[1:-1] + END[net])


def main(src, dst, report=None):
    import pcbnew

    import pcb_full as P
    import pcb_usb_pair as U

    board = pcbnew.LoadBoard(src)
    for net in U.R.USB_PAIR:                             # A6-B6 and A7-B7 through the pads of the receptacle
        pts = tie(*(U.pad_xy(board, "J1", n) for n in U.R.USB_J1_PADS[net]))
        for a, b in zip(pts, pts[1:]):
            U.add_track(board, net, U.R.USB_TIE_LAYER[net], a, b, WIDTH)
    u16 = {p.GetNumber(): p for p in board.FindFootprintByReference("U16").Pads()}

    def at(num):
        p = u16[num].GetPosition()
        return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)

    for a, b in THROUGH:
        U.add_track(board, u16[a].GetNetname(), "F.Cu", at(a), at(b), WIDTH)
    length = {}
    for net, (back, front) in J1_SIDE.items():
        for layer, pts in (("B.Cu", back), ("F.Cu", front), ("F.Cu", line(net))):
            for a, b in zip(pts, pts[1:]):
                U.add_track(board, net, layer, a, b, WIDTH)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(P.vec(*back[-1]))
        via.SetWidth(P.mm(U.R.VIA_DIA))
        via.SetDrill(P.mm(U.R.VIA_DRILL))
        via.SetNet(board.GetNetsByName()[net])
        via.SetUuid(P.det_uuid("usbpair:via:%s" % net))
        board.Add(via)
    m = U.measure(board)
    length = {n: round(m[n][0], 3) for n in m}
    res = {"length_mm": length, "skew_mm": round(abs(length["/USB_DP"] - length["/USB_DN"]), 3), "problems": U.check(board)}
    pcbnew.SaveBoard(dst, board)
    P.normalise_uuids(dst)
    print(json.dumps(res))
    if report:
        json.dump(res, open(report, "w"), indent=1)
    return 1 if res["problems"] else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
