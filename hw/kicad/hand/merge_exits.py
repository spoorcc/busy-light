# SPDX-License-Identifier: Apache-2.0
"""Pad exits that run side by side become one exit with a branch.

Usage: python3 merge_exits.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
Two stages of the flow can draw two tracks out of one pad (for example the escape of a fine-pitch pin and a later join of an island).
They leave the pad together and run a fraction of a millimetre apart, which looks like a mistake and wastes clearance. For every pad with
two or more exit chains of one net and layer: when the second chain stays within PARALLEL_MM of the first for its first vertices, its
beginning is replaced by a short branch that starts at a corner of the first chain (kit.best_path, at most two legs, the clearance of the
kit model). The branch is used only when it is not longer than the part it replaces plus SLACK_MM. A chain that stays beside the first one
over its whole length (a short exit to a via) is replaced up to its last vertex.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

import pcbnew  # noqa: E402

import kit  # noqa: E402

PARALLEL_MM = 0.45        # a vertex closer than this to the other chain counts as running beside it
SLACK_MM = 0.5            # the branch may be this much longer than the part it replaces


def rnd(p):
    return (round(p[0], 3), round(p[1], 3))


def poly_dist(p, verts):
    return min(kit.pt_seg(p, verts[i], verts[i + 1]) for i in range(len(verts) - 1))


def plen(verts):
    return sum(math.hypot(verts[i + 1][0] - verts[i][0], verts[i + 1][1] - verts[i][1]) for i in range(len(verts) - 1))


def exit_chains(segs, pad_polys, stops):
    """{pad index: [[vertex list from the pad outwards, [segment ids]], ...]} of the chains that start inside a pad. segs: id -> (a, b);
    stops: rounded points where a chain ends (vias, pads, nodes with other than two segments). Pieces that lie wholly inside the pad
    are listed under the key (pad index, "stubs") as [(id, point of the piece that other pieces may share)]."""
    at = {}
    for i, (a, b) in segs.items():
        at.setdefault(rnd(a), []).append(i)
        at.setdefault(rnd(b), []).append(i)
    out = {}
    for pi, poly in enumerate(pad_polys):
        starts = [(i, e) for i, (a, b) in segs.items() for e in (a, b) if kit.inside(e, poly)]
        seen = set()
        for i, e in starts:
            if i in seen:
                continue
            far = segs[i][1] if rnd(segs[i][0]) == rnd(e) else segs[i][0]
            if kit.inside(far, poly):                      # a stub inside the pad
                seen.add(i)
                out.setdefault((pi, "stubs"), []).append((i, (segs[i][0], segs[i][1])))
                continue
            verts, ids, cur, here = [e, far], [i], i, far
            seen.add(i)
            while rnd(here) not in stops and len(at.get(rnd(here), [])) == 2:
                nxt = [j for j in at[rnd(here)] if j != cur][0]
                if nxt in seen:
                    break
                a, b = segs[nxt]
                there = b if rnd(a) == rnd(here) else a
                verts.append(there)
                ids.append(nxt)
                seen.add(nxt)
                cur, here = nxt, there
            out.setdefault(pi, []).append([verts, ids])
    return out


DIRS = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 45)]


def attach_points(x_verts, target):
    """(point, index of the piece of the chain, is_vertex) where a branch to `target` can start: the corners of the chain and the points where
    a 45 degree or axis-parallel line through the target meets one of its pieces."""
    out = [(v, None, True) for v in x_verts[1:]]
    for i in range(len(x_verts) - 1):
        a, b = x_verts[i], x_verts[i + 1]
        for d in DIRS:
            # intersection of the line target + t d with the piece a + u (b - a)
            ex, ey = b[0] - a[0], b[1] - a[1]
            den = d[0] * ey - d[1] * ex
            if abs(den) < 1e-9:
                continue
            u = ((target[0] - a[0]) * d[1] - (target[1] - a[1]) * d[0]) / -den        # a + u (b - a) = target + s d
            if 0.02 < u < 0.98:
                P = kit.r4((a[0] + u * ex, a[1] + u * ey))
                if math.hypot(P[0] - target[0], P[1] - target[1]) >= 0.05:
                    out.append((P, i, False))
    return out


def merge(board):
    model = kit.Model(board)
    objs = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK":
            a, b = t.GetStart(), t.GetEnd()
            objs.setdefault((t.GetNetname(), board.GetLayerName(t.GetLayer()), rnd((pcbnew.ToMM(a.x), pcbnew.ToMM(a.y))), rnd((pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)))), []).append(t)
    via_pts = {}
    for n, c, d, dr in model.vias:
        via_pts.setdefault(n, []).append(c)
    pads_by_net = {}
    for n, poly, ref, num, lay in model.pads:
        pads_by_net.setdefault(n, []).append((poly, lay))
    nets = {s[0] for s in model.tracks}
    removals, additions, merged = [], [], []
    split_done = set()
    for net in sorted(nets):
        for layer in ("F.Cu", "B.Cu"):
            ids = [k for k, s in enumerate(model.tracks) if s[0] == net and s[1] == layer]
            if len(ids) < 2:
                continue
            segs = {k: (model.tracks[k][2], model.tracks[k][3]) for k in ids}
            width = {k: model.tracks[k][4] for k in ids}
            stops = {rnd(c) for c in via_pts.get(net, [])}
            pads = [(p, l) for p, l in pads_by_net.get(net, []) if layer in l]
            for poly, lay in pads:
                stops.update(rnd(q) for q in poly)
            polys = [p for p, l in pads]
            found = exit_chains(segs, polys, stops)
            for pi, chains in found.items():
                if isinstance(pi, tuple):
                    continue
                if len(chains) < 2:
                    continue
                chains.sort(key=lambda ch: -plen(ch[0]))
                x_verts, x_ids = chains[0]
                for y_verts, y_ids in chains[1:]:
                    k = next((j for j in range(1, len(y_verts)) if poly_dist(y_verts[j], x_verts) >= PARALLEL_MM and j >= 2), None)
                    if k is None:
                        # the whole chain stays beside the first one (a short exit to a via): it is replaced up to its last vertex
                        if len(y_verts) < 3 or poly_dist(y_verts[1], x_verts) >= PARALLEL_MM:
                            continue
                        k = len(y_verts) - 1
                    elif all(poly_dist(y_verts[j], x_verts) >= PARALLEL_MM for j in range(1, k)):
                        continue                              # not side by side
                    w = width[y_ids[0]]
                    best = None
                    for j in range(k, len(y_verts)):
                        rest = plen(y_verts[j:])
                        old = plen(y_verts[: j + 1])
                        for P, piece, is_vertex in attach_points(x_verts, y_verts[j]):
                            if piece is not None and (net, layer, pi, piece) in split_done:
                                continue
                            got = kit.best_path(model, net, layer, P, y_verts[j], w, max_legs=2)
                            if not got:
                                continue
                            if kit.length(got[0]) > old + SLACK_MM:
                                continue
                            cand = (kit.length(got[0]) + rest, j, P, got[0], piece)
                            if best is None or cand[0] < best[0]:
                                best = cand
                    if best is None:
                        continue
                    _, j, P, path, piece = best
                    for sid in y_ids[:j]:
                        removals.append((net, layer, sid))
                    for sid, (sa, sb) in found.get((pi, "stubs"), []):          # a stub left inside the pad by the removed piece
                        if any(rnd(e) in {rnd(segs[r][0]) for r in y_ids[:j]} | {rnd(segs[r][1]) for r in y_ids[:j]} for e in (sa, sb)):
                            removals.append((net, layer, sid))
                    if piece is not None:
                        xid = x_ids[piece]
                        split_done.add((net, layer, pi, piece))
                        removals.append((net, layer, xid))
                        additions.append((net, layer, [segs[xid][0], P, segs[xid][1]] if rnd(segs[xid][0]) == rnd(x_verts[piece]) else [segs[xid][1], P, segs[xid][0]], width[xid]))
                    additions.append((net, layer, path, w))
                    merged.append("%s %s: %d pieces replaced by a branch at (%.2f, %.2f)" % (net, layer, j, P[0], P[1]))
    return model, objs, removals, additions, merged


def main(src, dst, report=None):
    board = pcbnew.LoadBoard(src)
    model, objs, removals, additions, merged = merge(board)
    for net, layer, sid in removals:
        s = model.tracks[sid]
        for key in ((s[0], s[1], rnd(s[2]), rnd(s[3])), (s[0], s[1], rnd(s[3]), rnd(s[2]))):
            if objs.get(key):
                board.Remove(objs[key].pop())
                break
    for net, layer, path, w in additions:
        model.add_track(net, layer, path, w)
    pcbnew.SaveBoard(dst, board)
    print(json.dumps({"merged": merged}))
    if report:
        json.dump({"merged": merged}, open(report, "w"), indent=1)
    sys.stdout.flush()
    os._exit(0)                       # as simplify.py: the objects of the removed tracks are not safe to use afterwards


if __name__ == "__main__":
    main(*sys.argv[1:4])
