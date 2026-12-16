# SPDX-License-Identifier: Apache-2.0
"""Overlapping and fragmented straight pieces of one net become clean runs (quality gate RQ-03 corner of 0 degrees, RQ-04).

Usage: python3 tidy.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
1. Two collinear pieces of one net and layer that overlap (a track drawn twice, or two exits of one pad that leave in the same direction)
   become consecutive pieces that cover the union once; the width of a piece is the larger width of those that covered it.
2. A piece that runs beside a longer parallel piece of its net closer than 0.12 mm (copper that overlaps almost wholly) is moved onto it
   when both its ends are plain nodes; its neighbours slide along their own lines. Then step 1 joins them.
3. A plain node (two pieces, no pad, no via) with two widths: the wider piece takes the narrower width (RQ-01), except on the nets of
   pcb_rules.NET_WIDTH.
4. Two collinear pieces of one net, layer and width that meet in a node with exactly two track ends, no pad, no via and no other copper of
   the net, become one piece.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

TOL = 0.005        # mm: points closer than this are the same point
LINE = 0.003       # mm: collinear when the other piece's ends are this close to the line


def collinear_overlap(p, q):
    """p, q: (a, b) pieces. Returns the sorted parameter list of the four ends along p's direction when they are collinear and overlap by
    more than TOL, else None."""
    (a, b), (c, d) = p, q
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1e-9:
        return None
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for e in (c, d):
        if abs((e[0] - a[0]) * uy - (e[1] - a[1]) * ux) > LINE:
            return None
    t = lambda e: (e[0] - a[0]) * ux + (e[1] - a[1]) * uy
    lo1, hi1 = 0.0, L
    lo2, hi2 = sorted((t(c), t(d)))
    if min(hi1, hi2) - max(lo1, lo2) <= TOL:
        return None
    return a, (ux, uy), sorted({round(v, 6) for v in (lo1, hi1, lo2, hi2)}), (lo1, hi1), (lo2, hi2)


def resolve_overlaps(pieces):
    """pieces: list of (net, layer, a, b, w). Returns the list with every overlap resolved (pieces split at the ends of the other)."""
    pieces = list(pieces)
    changed = True
    while changed:
        changed = False
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                p, q = pieces[i], pieces[j]
                if p[0] != q[0] or p[1] != q[1]:
                    continue
                got = collinear_overlap((p[2], p[3]), (q[2], q[3]))
                if got is None:
                    continue
                a, (ux, uy), ts, (lo1, hi1), (lo2, hi2) = got
                new = []
                for s, e in zip(ts, ts[1:]):
                    mid = (s + e) / 2
                    ws = [x[4] for x, (lo, hi) in ((p, (lo1, hi1)), (q, (lo2, hi2))) if lo - 1e-9 <= mid <= hi + 1e-9]
                    if not ws or e - s <= TOL:
                        continue
                    new.append((p[0], p[1], (a[0] + ux * s, a[1] + uy * s), (a[0] + ux * e, a[1] + uy * e), max(ws)))
                pieces = [x for k, x in enumerate(pieces) if k not in (i, j)] + new
                changed = True
                break
            if changed:
                break
    return pieces


def near(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= TOL


def merge_collinear(pieces, fixed):
    """fixed(net, layer, point): True where a pad or via sits. Joins collinear equal-width pieces that meet in a plain node."""
    pieces = list(pieces)
    changed = True
    while changed:
        changed = False
        for i in range(len(pieces)):
            for end in (2, 3):
                node = pieces[i][end]
                net, layer = pieces[i][0], pieces[i][1]
                if fixed(net, layer, node):
                    continue
                others = [k for k in range(len(pieces)) if k != i and pieces[k][0] == net and pieces[k][1] == layer
                          and (near(pieces[k][2], node) or near(pieces[k][3], node))]
                if len(others) != 1:
                    continue
                k = others[0]
                if abs(pieces[k][4] - pieces[i][4]) > 1e-6:
                    continue
                if any(m not in (i, k) and pieces[m][0] == net and pieces[m][1] == layer and dist_to(node, pieces[m][2], pieces[m][3]) <= TOL for m in range(len(pieces))):
                    continue
                far_i = pieces[i][5 - end]
                far_k = pieces[k][3] if near(pieces[k][2], node) else pieces[k][2]
                v1 = (node[0] - far_i[0], node[1] - far_i[1])
                v2 = (far_k[0] - node[0], far_k[1] - node[1])
                n1, n2 = math.hypot(*v1), math.hypot(*v2)
                if n1 < 1e-9 or n2 < 1e-9 or abs(v1[0] * v2[1] - v1[1] * v2[0]) / (n1 * n2) > 0.002 or v1[0] * v2[0] + v1[1] * v2[1] <= 0:
                    continue
                joined = (net, layer, far_i, far_k, pieces[i][4])
                pieces = [x for m, x in enumerate(pieces) if m not in (i, k)] + [joined]
                changed = True
                break
            if changed:
                break
    return pieces


def dist_to(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


SNAP = 0.12        # mm: a piece this close to a parallel piece of its net (overlapping copper) is moved onto it
SNAP_OVERLAP = 0.3  # mm: the pieces must run side by side for at least this length


def unit(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L, L) if L > 1e-9 else None


def snap_parallel(pieces, fixed):
    """A piece q of a net that runs beside a longer parallel piece p of the same net and layer, closer than SNAP, is translated onto the line
    of p when both its ends are plain nodes (one neighbour each, no pad, no via): the neighbours slide along their own lines. The two pieces
    then overlap exactly (resolve_overlaps) and become one. Returns the new list."""
    pieces = list(pieces)
    for _ in range(200):
        moved = False
        for qi, q in enumerate(pieces):
            uq = unit(q[2], q[3])
            if uq is None:
                continue
            for pi, p in enumerate(pieces):
                if pi == qi or p[0] != q[0] or p[1] != q[1]:
                    continue
                up = unit(p[2], p[3])
                if up is None or up[2] < uq[2] - 1e-9 or abs(up[0] * uq[1] - up[1] * uq[0]) > 0.002:
                    continue
                n = (-up[1], up[0])
                d = (q[2][0] - p[2][0]) * n[0] + (q[2][1] - p[2][1]) * n[1]
                if not (LINE < abs(d) <= SNAP):
                    continue
                tq = [(e[0] - p[2][0]) * up[0] + (e[1] - p[2][1]) * up[1] for e in (q[2], q[3])]
                if min(max(tq), up[2]) - max(min(tq), 0.0) < SNAP_OVERLAP:
                    continue
                new_ends, edits = [], []
                for end in (2, 3):
                    node = q[end]
                    if fixed(q[0], q[1], node):
                        break
                    nb = [k for k, r in enumerate(pieces) if k not in (qi,) and r[0] == q[0] and r[1] == q[1] and (near(r[2], node) or near(r[3], node))]
                    if len(nb) != 1 or nb[0] == pi:
                        break
                    r = pieces[nb[0]]
                    r_end = 2 if near(r[2], node) else 3
                    far = r[5 - r_end]
                    ur = unit(far, node)
                    # the point where r's line meets the line of p (q translated onto p)
                    den = ur[0] * n[0] + ur[1] * n[1]
                    if abs(den) < 0.3:
                        break
                    t = ((p[2][0] - far[0]) * n[0] + (p[2][1] - far[1]) * n[1]) / den
                    if t < 0.05 or math.hypot(far[0] + ur[0] * t - node[0], far[1] + ur[1] * t - node[1]) > 0.5:
                        break
                    new_ends.append((far[0] + ur[0] * t, far[1] + ur[1] * t))
                    edits.append((nb[0], r_end))
                else:
                    for (k, r_end), pt in zip(edits, new_ends):
                        r = list(pieces[k])
                        r[r_end] = pt
                        pieces[k] = tuple(r)
                    pieces[qi] = (q[0], q[1], new_ends[0], new_ends[1], q[4])
                    moved = True
                    break
            if moved:
                break
        if not moved:
            break
    return pieces


def equalise_widths(pieces, fixed, keep=()):
    """A run keeps one width (quality gate RQ-01): in a plain node with two pieces of different widths the wider piece takes the narrower
    width (less copper: the clearance cannot get worse). Nets in `keep` (the current-carrying nets, widened by widen.py) are left alone.
    A node at a pad or a via is a neck-down or a width step the rule allows."""
    pieces = list(pieces)
    for _ in range(1000):
        changed = False
        for i, p in enumerate(pieces):
            if p[0] in keep:
                continue
            for end in (2, 3):
                node = p[end]
                if fixed(p[0], p[1], node):
                    continue
                at = [k for k, q in enumerate(pieces) if k != i and q[0] == p[0] and q[1] == p[1] and (near(q[2], node) or near(q[3], node))]
                if len(at) != 1:
                    continue
                q = pieces[at[0]]
                if abs(q[4] - p[4]) > 1e-6:
                    w = min(p[4], q[4])
                    pieces[i] = p[:4] + (w,)
                    pieces[at[0]] = q[:4] + (w,)
                    changed = True
                    break
            if changed:
                break
        if not changed:
            break
    return pieces


def canonical(pieces, anchors=()):
    """Ends that lie within TOL of each other get the same coordinates , so that the quality gate, which compares
    rounded coordinates, sees one node where this script sees one."""
    reps = list(anchors)                  # via centres first: a track must end exactly on the centre of its via
    out = []
    for net, layer, a, b, w in pieces:
        ends = []
        for e in (a, b):
            r = next((q for q in reps if near(q, e)), None)
            if r is None:
                r = e
                reps.append(r)
            ends.append(r)
        if ends[0] != ends[1]:
            out.append((net, layer, ends[0], ends[1], w))
    return out


def split_at(pieces, points):
    """A piece that runs across a via ends there: the connection is then a joint in the copper, not a track that passes over it.
    (Vias of another net cannot lie on a piece; the clearance rule keeps them away.)"""
    out = []
    for net, layer, a, b, w in pieces:
        inner = [q for q in points if dist_to(q, a, b) <= TOL and not near(q, a) and not near(q, b)]
        chain = [a] + sorted(inner, key=lambda q: math.hypot(q[0] - a[0], q[1] - a[1])) + [b]
        out.extend((net, layer, p, q, w) for p, q in zip(chain, chain[1:]))
    return out


def tidy(pieces, fixed, anchors=(), keep=()):
    flat = canonical(resolve_overlaps(snap_parallel(pieces, fixed)), anchors)
    return split_at(canonical(merge_collinear(equalise_widths(flat, fixed, keep), fixed), anchors), anchors)


def main(src, dst, report=None):
    import pcbnew

    board = pcbnew.LoadBoard(src)
    mm = pcbnew.ToMM

    def nm(v):
        return int(round(v * 1e6))            # not FromMM: it can round a value like 66.542599 down by one nanometre, off the centre of a via

    lid = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu", pcbnew.In1_Cu: "In1.Cu", pcbnew.In2_Cu: "In2.Cu"}
    lnum = {v: k for k, v in lid.items()}
    objs, pieces = [], []
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" or t.GetClass() != "PCB_TRACK":
            continue
        objs.append(t)
        pieces.append((t.GetNetname(), lid[t.GetLayer()], (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth())))
    vias = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    pads = [p for f in board.GetFootprints() for p in f.Pads()]

    def fixed(net, layer, pt):
        if any(near(v, pt) for v in vias):
            return True
        pos = pcbnew.VECTOR2I(nm(pt[0]), nm(pt[1]))
        return any(p.IsOnLayer(lnum[layer]) and p.HitTest(pos, 0) for p in pads)

    def key(x):
        return (x[0], x[1], round(x[2][0], 3), round(x[2][1], 3), round(x[3][0], 3), round(x[3][1], 3), round(x[4], 3))

    import pcb_rules

    out = tidy(pieces, fixed, vias, set(pcb_rules.NET_WIDTH))
    old, new = {key(x) for x in pieces}, {key(x) for x in out}
    if old == new:
        pcbnew.SaveBoard(dst, board)
        res = {"removed": 0, "added": 0}
    else:
        for t in objs:
            board.Remove(t)
        net_of = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()} if hasattr(board.GetNetInfo(), "NetsByName") else {}
        for net, layer, a, b, w in out:
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(nm(a[0]), nm(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(nm(b[0]), nm(b[1])))
            t.SetWidth(nm(w))
            t.SetLayer(lnum[layer])
            t.SetNet(board.FindNet(net) if net else board.FindNet(""))
            board.Add(t)
        pcbnew.SaveBoard(dst, board)
        res = {"removed": len(pieces), "added": len(out)}
    print(json.dumps(res))
    if report:
        json.dump(res, open(report, "w"), indent=1)
    sys.stdout.flush()
    os._exit(0)                       # as simplify.py: the objects of the removed tracks are not safe to use afterwards


if __name__ == "__main__":
    main(*sys.argv[1:4])
