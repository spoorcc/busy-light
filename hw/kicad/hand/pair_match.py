# SPDX-License-Identifier: Apache-2.0
"""Length matching of the USB pair: 45 degree bumps in a straight run of the shorter leg (quality gate RQ-06).

Usage: python3 pair_match.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
The gate wants the lengths of the two legs of the pair (sum of the track lengths of the nets) to differ by at most 0.5 mm (full speed USB
does not need it; the project rule is stricter than the standard, hw-quality-rules.md RQ-06). The shorter leg gets n equal bumps (a
trapezoid of height h with 45 degree flanks and a flat top) in its longest straight run that is long enough and has the clearance
(kit.CL) on one side; they add 2 h (sqrt 2 - 1) each. The target is a skew of at most AIM_MM.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

PAIR = ("/USB_DP", "/USB_DN")
MAX_SKEW_MM = 0.5     # the limit of RQ-06
AIM_MM = 0.15         # the skew this step aims for
H_MAX = 1.0           # tallest bump
TOP_MM = 0.4          # flat top of a bump
GAP_MM = 0.6          # flat piece between two bumps
EDGE_MM = 0.8         # flat piece left at both ends of the run
STEP_MM = 0.5         # positions tried along the run
EXTRA = 2.0 * (math.sqrt(2.0) - 1.0)      # extra length per bump = EXTRA * h


def bump_plan(add):
    """(n, h): the number of bumps and their height for an added length `add` (mm), h <= H_MAX."""
    n = max(1, math.ceil(add / (EXTRA * H_MAX) - 1e-9))
    return n, add / (EXTRA * n)


def bump_path(a, b, n, h, side, top=TOP_MM, gap=GAP_MM, edge=EDGE_MM):
    """Polyline from a to b (a straight run at a multiple of 45 degrees) with n bumps of height h on `side` (+1 or -1)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy * side, ux * side
    pts = [a]
    pos = edge
    for i in range(n):
        x0 = (a[0] + ux * pos, a[1] + uy * pos)
        p1 = (x0[0] + h * (ux + nx), x0[1] + h * (uy + ny))
        p2 = (p1[0] + ux * top, p1[1] + uy * top)
        p3 = (p2[0] + h * (ux - nx), p2[1] + h * (uy - ny))
        pts += [x0, p1, p2, p3]
        pos += 2 * h + top + (gap if i < n - 1 else 0.0)
    pts.append(b)
    return pts


def drop_collinear(pts):
    """The polyline without the vertices that lie on a straight line between their neighbours (one piece, not two: RQ-04)."""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-9]       # no zero-length piece
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        n1, n2 = math.hypot(*v1), math.hypot(*v2)
        if n1 > 1e-9 and n2 > 1e-9 and abs(v1[0] * v2[1] - v1[1] * v2[0]) / (n1 * n2) < 1e-6 and v1[0] * v2[0] + v1[1] * v2[1] > 0:
            continue
        out.append(b)
    out.append(pts[-1])
    return out


def span(n, h, top=TOP_MM, gap=GAP_MM, edge=EDGE_MM):
    return 2 * edge + n * (2 * h + top) + (n - 1) * gap


def lengths(board):
    import pcbnew

    out = {n: 0.0 for n in PAIR}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() in out:
            out[t.GetNetname()] += pcbnew.ToMM(t.GetLength())
    return out


def match(board):
    """Adds the bumps to the board. Returns a dict with the lengths before and after and what was done."""
    import pcbnew

    import kit

    mm = pcbnew.ToMM
    before = lengths(board)
    skew = abs(before[PAIR[0]] - before[PAIR[1]])
    res = {"before": {k: round(v, 3) for k, v in before.items()}, "done": None}
    if skew <= MAX_SKEW_MM:
        res["after"] = res["before"]
        return res, None
    short = min(PAIR, key=lambda n: before[n])
    add = skew - AIM_MM
    n, h = bump_plan(add)
    model = kit.Model(board)
    runs = []
    for k, (net, layer, a, b, w) in enumerate(model.tracks):
        if net != short:
            continue
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        dx, dy = b[0] - a[0], b[1] - a[1]
        on_grid = abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6
        if on_grid and L >= span(n, h) + STEP_MM:
            runs.append((L, k))
    runs.sort(reverse=True)
    for L, k in runs:
        net, layer, a, b, w = model.tracks[k]
        for side in (1, -1):
            for off in [i * STEP_MM for i in range(int((L - span(n, h)) / STEP_MM) + 1)]:
                ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                a2 = (a[0] + ux * off, a[1] + uy * off)
                b2 = (a2[0] + ux * span(n, h), a2[1] + uy * span(n, h))
                pts = bump_path(a2, b2, n, h, side)
                # no tighter than the straight run was (the other leg of the pair runs beside it at the coupling spacing), and at least CL
                if model.path_gap(net, layer, pts, w) < kit.pull_need(model, net, layer, [a2, b2], w):
                    continue
                return res, (k, a, b, a2, b2, pts, net, layer, w, n, h)
    res["done"] = "no run with room for %d bumps of %.2f mm" % (n, h)
    res["after"] = res["before"]
    return res, None


def main(src, dst, report=None):
    import pcbnew

    import kit

    board = pcbnew.LoadBoard(src)
    res, plan = match(board)
    if plan is not None:
        k, a, b, a2, b2, pts, net, layer, w, n, h = plan
        model = kit.Model(board)
        old = None
        for t in board.GetTracks():
            if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and board.GetLayerName(t.GetLayer()) == layer:
                s, e = t.GetStart(), t.GetEnd()
                p, q = (pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)), (pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))
                if {kit.r4(p), kit.r4(q)} == {kit.r4(a), kit.r4(b)}:
                    old = t
                    break
        if old is None:
            res["done"] = "run not found"
        else:
            board.Remove(old)
            model.add_track(net, layer, drop_collinear([a, a2] + pts + [b2, b]), w)
            res["done"] = "%d bumps of %.2f mm on %s %s" % (n, h, net, layer)
            res["after"] = {k_: round(v, 3) for k_, v in lengths(board).items()}
    res.setdefault("after", res["before"])
    pcbnew.SaveBoard(dst, board)
    print(json.dumps(res))
    if report:
        json.dump(res, open(report, "w"), indent=1)
    sys.stdout.flush()
    os._exit(0)                       # as simplify.py: the object of the removed track is not safe to use afterwards


if __name__ == "__main__":
    main(*sys.argv[1:4])
