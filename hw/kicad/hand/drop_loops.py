# SPDX-License-Identifier: Apache-2.0
"""Closed loops of tracks of one net lose their longest chain.

Usage: python3 drop_loops.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
Two stages of the flow can connect the same two points (two pads, or a pad and a trunk) with two separate paths of one net. The copper then
forms a loop that carries nothing extra, looks like a mistake and takes clearance from the neighbours (owner review 2026-12-11). Pads and
vias are the nodes of the graph; a chain is a run of tracks between two nodes of degree other than 2. The longest chain whose two ends stay
connected without it is removed, until no chain is left that has an alternative (a chain that starts and ends in the same node is no loop:
a short track inside a pad stays). The USB pair is left alone.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

SKIP_PREFIX = ("/USB_D",)


def chains(edges, fixed):
    """edges: {id: (node_a, node_b, length)}; fixed: nodes that always end a chain (pads, vias).
    Returns [(length, [edge ids], end_a, end_b)] of the maximal runs through nodes of degree 2."""
    inc = {}
    for eid, (a, b, _) in edges.items():
        inc.setdefault(a, []).append(eid)
        inc.setdefault(b, []).append(eid)
    junction = {n for n, es in inc.items() if n in fixed or len(es) != 2}
    seen = set()
    out = []
    for start in junction:
        for eid in inc[start]:
            if eid in seen:
                continue
            ids, node, cur, total = [], start, eid, 0.0
            while True:
                seen.add(cur)
                ids.append(cur)
                a, b, ln = edges[cur]
                total += ln
                node = b if a == node else a
                if node in junction:
                    break
                nxt = [e for e in inc[node] if e != cur]
                if len(nxt) != 1 or nxt[0] in seen:
                    break
                cur = nxt[0]
            out.append((total, ids, start, node))
    return out


def connected(edges, skip, u, v):
    if u == v:
        return True
    adj = {}
    for eid, (a, b, _) in edges.items():
        if eid in skip:
            continue
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    todo, seen = [u], {u}
    while todo:
        n = todo.pop()
        if n == v:
            return True
        for m in adj.get(n, ()):
            if m not in seen:
                seen.add(m)
                todo.append(m)
    return False


def redundant(edges, fixed):
    """Ids of the edges to remove: repeatedly the longest chain whose ends stay connected without it."""
    edges = dict(edges)
    removed = []
    while True:
        for total, ids, a, b in sorted(chains(edges, fixed), key=lambda c: -c[0]):
            if a != b and connected(edges, set(ids), a, b):          # a chain that starts and ends in one node (a stub inside a pad) is not a loop
                removed.extend(ids)
                for i in ids:
                    del edges[i]
                break
        else:
            return removed


def main(src, dst, report=None):
    import pcbnew

    board = pcbnew.LoadBoard(src)
    mm = pcbnew.ToMM
    pads = [(fp.GetReference(), p) for fp in board.GetFootprints() for p in fp.Pads()]
    vias = {(round(mm(v.GetPosition().x), 3), round(mm(v.GetPosition().y), 3)) for v in board.GetTracks() if v.GetClass() == "PCB_VIA"}

    def node(layer, p):
        for ref, pd in pads:
            if pd.IsOnLayer(layer) and pd.HitTest(p, 0):
                return ("pad", ref, pd.GetNumber(), pd.GetPosition().x, pd.GetPosition().y)
        k = (round(mm(p.x), 3), round(mm(p.y), 3))
        return ("via",) + k if k in vias else (layer, k[0], k[1])

    per_net = {}
    objs = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" or t.GetNetname().startswith(SKIP_PREFIX) or not t.GetNetname():
            continue
        L = t.GetLayer()
        a, b = node(L, t.GetStart()), node(L, t.GetEnd())
        per_net.setdefault(t.GetNetname(), {})[id(t)] = (a, b, mm(t.GetLength()))
        objs[id(t)] = t
    gone = []
    for name, edges in per_net.items():
        fixed = {n for a, b, _ in edges.values() for n in (a, b) if n[0] in ("pad", "via")}
        for eid in redundant(edges, fixed):
            gone.append((name, objs[eid]))
    rep = [
        {"net": n, "layer": t.GetLayerName(), "from": [round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)],
         "to": [round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3)]}
        for n, t in gone
    ]
    for _, t in gone:
        board.Remove(t)
    pcbnew.SaveBoard(dst, board)
    print(json.dumps({"removed": len(rep)}))
    if report:
        json.dump({"removed": rep}, open(report, "w"), indent=1)
    sys.stdout.flush()
    os._exit(0)                       # as simplify.py: the objects of the removed tracks are not safe to use afterwards


if __name__ == "__main__":
    main(*sys.argv[1:4])
