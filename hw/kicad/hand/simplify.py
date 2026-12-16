# SPDX-License-Identifier: Apache-2.0
"""Kink remover: rebuild every chain of segments with the fewest corners.

Usage: python3 simplify.py <in.kicad_pcb> <out.kicad_pcb> [report.json] [--skip-ring]
A chain is a run of segments of one net, layer and width that meets only in plain two-segment nodes (no pad, via, branch or T contact).
Its end points and every contact point inside it stay. Between two such points the chain is replaced by the candidate with the
fewest legs (kit.octi_paths: 45 degree legs, turns of at most 90 degrees) that keeps the clearance to other copper and is not longer than
the old route by more than a small margin. String pulling: from each vertex the farthest vertex that can be reached with a plainer
path is taken, so a staircase becomes one diagonal and one straight leg.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))

import pcbnew  # noqa: E402

import kit  # noqa: E402

TOL = 0.002
SKIP_NETS = set() if "--pair" in sys.argv else {"/USB_DP", "/USB_DN"}   # the pair keeps its length matching unless asked
RING = re.compile(r"^(D(\d+)|C(\d+))$")


def rnd(p):
    return (round(p[0], 3), round(p[1], 3))


def on_interior(p, a, b, tol=0.02):
    """p lies on the segment a-b but not at its ends."""
    if math.hypot(p[0] - a[0], p[1] - a[1]) < tol or math.hypot(p[0] - b[0], p[1] - b[1]) < tol:
        return False
    return kit.pt_seg(p, a, b) < tol


def interior_angle_ok(d_prev, d_next):
    """Turn of at most 90 degrees between two directions (unit or not): the interior angle is at least 90."""
    n1, n2 = math.hypot(*d_prev), math.hypot(*d_next)
    if n1 < 1e-9 or n2 < 1e-9:
        return True
    return (d_prev[0] * d_next[0] + d_prev[1] * d_next[1]) / (n1 * n2) >= -1e-6


def prune_vias(board):
    """Remove vias of signal nets that only one copper layer uses (an escape via that the route did not need), with a dead-end stub."""
    removed = 0
    layer_of = lambda t: board.GetLayerName(t.GetLayer())
    tracks = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    pads = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            pads.append((p.GetNetname(), kit.Model._poly(p)))
    for v in vias:
        net = v.GetNetname()
        if net in ("GND", "+5V"):
            continue
        c = v.GetPosition()
        cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
        touch = []
        for t in tracks:
            if t.GetNetname() != net:
                continue
            for e in (t.GetStart(), t.GetEnd()):
                if math.hypot(pcbnew.ToMM(e.x) - cx, pcbnew.ToMM(e.y) - cy) < 0.03:
                    touch.append(t)
                    break
        layers = {layer_of(t) for t in touch}
        in_pad = any(n == net and kit.inside((cx, cy), poly) for n, poly in pads)
        if len(layers) <= 1 and not in_pad:
            board.Remove(v)
            removed += 1
            if len(touch) == 1:                              # a stub that now ends nowhere
                other = touch[0].GetEnd() if math.hypot(pcbnew.ToMM(touch[0].GetStart().x) - cx, pcbnew.ToMM(touch[0].GetStart().y) - cy) < 0.03 else touch[0].GetStart()
                ox, oy = pcbnew.ToMM(other.x), pcbnew.ToMM(other.y)
                if any(n == net and kit.inside((ox, oy), poly) for n, poly in pads):
                    board.Remove(touch[0])
    return removed


def main(src, dst, report=None, skip_ring=False):
    board = pcbnew.LoadBoard(src)
    pruned = 0
    model = kit.Model(board)
    objs = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        a, b = t.GetStart(), t.GetEnd()
        key = (t.GetNetname(), board.GetLayerName(t.GetLayer()), rnd((pcbnew.ToMM(a.x), pcbnew.ToMM(a.y))), rnd((pcbnew.ToMM(b.x), pcbnew.ToMM(b.y))))
        objs.setdefault(key, []).append(t)
    segs = [(n, ly, a, b, w) for n, ly, a, b, w in model.tracks]
    model.reserve_from_env()                            # after `segs`: the label spots block new paths, they are no track to simplify
    by_net = {}
    for s in segs:
        by_net.setdefault((s[0], s[1], round(s[4], 4)), []).append(s)
    ends = {}                                           # (net, layer, node) -> list of segment indices
    for i, s in enumerate(segs):
        for p in (s[2], s[3]):
            ends.setdefault((s[0], s[1], rnd(p)), []).append(i)
    pad_polys = {}
    for n, poly, ref, num, lay in model.pads:
        pad_polys.setdefault(n, []).append(poly)
    via_pts = {}
    for n, c, d, dr in model.vias:
        via_pts.setdefault(n, []).append(c)

    def terminal(net, layer, p):
        if len(ends.get((net, layer, rnd(p)), [])) != 2:
            return True
        if any(kit.inside(p, poly) for poly in pad_polys.get(net, [])):
            return True
        return any(math.hypot(p[0] - c[0], p[1] - c[1]) < 0.06 for c in via_pts.get(net, []))

    def contacts(net, layer, a, b):
        """Points of other copper of the net that end on the interior of the segment a-b."""
        out = []
        for j, o in enumerate(segs):
            if o[0] == net and o[1] == layer:
                for p in (o[2], o[3]):
                    if on_interior(p, a, b):
                        out.append(p)
        for c in via_pts.get(net, []):
            if on_interior(c, a, b):
                out.append(c)
        return out

    def end_ok(net, layer, point, away, own):
        """The new first or last leg makes an interior angle of at least 90 degrees with every other track of the net that ends at `point`."""
        nrm = math.hypot(*away)
        for j, o in enumerate(segs):
            if j in own or o[0] != net or o[1] != layer:
                continue
            for p, q in ((o[2], o[3]), (o[3], o[2])):
                if math.hypot(p[0] - point[0], p[1] - point[1]) < 0.02:
                    e = (q[0] - p[0], q[1] - p[1])
                    m = math.hypot(*e)
                    if m > 0 and (away[0] * e[0] + away[1] * e[1]) / (nrm * m) > 0.0087:
                        return False
        return True

    used = set()
    stats = {"chains": 0, "changed": 0, "corners_before": 0, "corners_after": 0, "skipped": 0}
    new_tracks = []
    remove = []
    for i0, s0 in enumerate(segs):
        if i0 in used:
            continue
        net, layer, a, b, w = s0
        if net in SKIP_NETS:
            used.add(i0)
            continue
        # walk to one end of the chain
        def other(i, p):
            return [j for j in ends[(segs[i][0], segs[i][1], rnd(p))] if j != i]
        chain = [i0]
        start = a
        cur = i0
        p = a
        while not terminal(net, layer, p):
            nxt = [j for j in other(cur, p) if j not in chain and abs(segs[j][4] - w) < 1e-6]
            if not nxt:
                break
            cur = nxt[0]
            chain.insert(0, cur)
            sa, sb = segs[cur][2], segs[cur][3]
            p = sb if rnd(sa) == rnd(p) else sa
        # orient: first segment's far end is the chain start
        first = chain[0]
        fa, fb = segs[first][2], segs[first][3]
        # find the chain start point: the end of the first segment that is not shared with the second
        if len(chain) > 1:
            sh = {rnd(segs[chain[1]][2]), rnd(segs[chain[1]][3])}
            start = fb if rnd(fa) in sh else fa
        else:
            start = fa
        cur = chain[-1]
        p = segs[cur][3] if rnd(segs[cur][2]) == rnd(segs[chain[-2]][2] if len(chain) > 1 else segs[cur][2]) else segs[cur][2]
        # extend forward from the last segment
        pts = [start]
        order = list(chain)
        # rebuild the ordered vertex list by following the chain from `start`
        pts = [start]
        seq = []
        here = start
        rest = set(order)
        while rest:
            nxt = None
            for j in list(rest):
                sa, sb = segs[j][2], segs[j][3]
                if rnd(sa) == rnd(here):
                    nxt, there = j, sb
                    break
                if rnd(sb) == rnd(here):
                    nxt, there = j, sa
                    break
            if nxt is None:
                break
            rest.discard(nxt)
            seq.append(nxt)
            pts.append(there)
            here = there
        # extend beyond the end while the node is plain
        while not terminal(net, layer, here):
            nxt = [j for j in ends[(net, layer, rnd(here))] if j not in seq and abs(segs[j][4] - w) < 1e-6]
            if not nxt:
                break
            j = nxt[0]
            sa, sb = segs[j][2], segs[j][3]
            there = sb if rnd(sa) == rnd(here) else sa
            seq.append(j)
            pts.append(there)
            here = there
        used.update(seq)
        stats["chains"] += 1
        corners = len(seq) - 1
        stats["corners_before"] += corners
        if len(seq) < 2:                                   # one segment has no corner; a chain of two (one corner) can become a straight leg
            stats["corners_after"] += corners
            continue
        # fixed vertices: contact points inserted into the vertex list
        verts = [pts[0]]
        fixed = [True]
        for k in range(len(pts) - 1):
            if math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) < 1e-4:
                continue                                                   # a zero-length segment: no vertex of its own
            for c in sorted(contacts(net, layer, pts[k], pts[k + 1]), key=lambda c: math.hypot(c[0] - pts[k][0], c[1] - pts[k][1])):
                verts.append(c)
                fixed.append(True)
            verts.append(pts[k + 1])
            fixed.append(False)
        fixed[-1] = True
        keep = [0] + [k for k in range(1, len(verts)) if math.hypot(verts[k][0] - verts[k - 1][0], verts[k][1] - verts[k - 1][1]) > 1e-4]
        verts = [verts[k] for k in keep]
        fixed = [fixed[k] or (k + 1 < len(fixed) and fixed[k + 1] and False) for k in keep]
        fixed[-1] = True
        if len(verts) < 3:
            stats['corners_after'] += corners
            continue
        # string pulling
        out = [verts[0]]
        i = 0
        n = len(verts)
        last_dir = None
        while i < n - 1:
            best = None
            jmax = i + 1
            for j in range(i + 1, n):
                jmax = j
                if fixed[j]:
                    break
            for j in range(jmax, i + 1, -1):                       # the farthest first
                old_len = sum(math.hypot(verts[k + 1][0] - verts[k][0], verts[k + 1][1] - verts[k][1]) for k in range(i, j))
                need = kit.pull_need(model, net, layer, verts[i:j + 1], w)
                for legs in (1, 2, 3):
                    cands = kit.octi_paths(verts[i], verts[j], legs, three_leg_max=2.0)
                    if legs == 1 and not cands and kit.direct_ok(verts[i], verts[j]):
                        cands = [[verts[i], verts[j]]]                 # a few degrees off the grid: one straight track instead of a jog
                    cands.sort(key=kit.length)
                    for c in cands:
                        if kit.length(c) > old_len * 1.12 + 0.3:
                            continue
                        d0 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
                        if i == 0 and not end_ok(net, layer, c[0], d0, seq):
                            continue
                        if j == n - 1 and not end_ok(net, layer, c[-1], (c[-2][0] - c[-1][0], c[-2][1] - c[-1][1]), seq):
                            continue
                        if last_dir is not None:
                            # interior angle at the joint: between the way back along the last leg and the way on
                            if not interior_angle_ok((last_dir[0], last_dir[1]), d0):
                                continue
                        if model.path_gap(net, layer, c, w) < need:
                            continue
                        best = c
                        break
                    if best:
                        break
                if best:
                    break
            if best is None:
                best = [verts[i], verts[i + 1]]                     # keep the old segment
                j = i + 1
            out.extend(best[1:])
            last_dir = (best[-1][0] - best[-2][0], best[-1][1] - best[-2][1])
            i = j
        new_corners = len(out) - 2
        if new_corners < corners:
            stats["changed"] += 1
            stats["corners_after"] += new_corners
            for j in seq:
                sj = segs[j]
                key = (sj[0], sj[1], rnd(sj[2]), rnd(sj[3]))
                key2 = (sj[0], sj[1], rnd(sj[3]), rnd(sj[2]))
                for kk in (key, key2):
                    if objs.get(kk):
                        board.Remove(objs[kk].pop())
                        break
                if sj in model.tracks:
                    model.tracks.remove(sj)
            model.add_track(net, layer, out, w)
        else:
            stats["corners_after"] += corners
    pcbnew.SaveBoard(dst, board)
    stats["pruned_vias"] = pruned
    print(json.dumps(stats))
    if report:
        json.dump(stats, open(report, 'w'), indent=1)
    sys.stdout.flush()
    os._exit(0)                       # zone filling is a separate step (fill_zones.py): filling an edited board crashes
    stats["pruned_vias"] = pruned
    print(json.dumps(stats))
    if report:
        json.dump(stats, open(report, "w"), indent=1)
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(*args[:3], skip_ring="--skip-ring" in sys.argv))
