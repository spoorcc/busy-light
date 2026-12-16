# SPDX-License-Identifier: Apache-2.0
"""Repair step of the hand-routing flow: join the islands of every net, and remove dangling track ends.

Usage: python3 repair.py <in.kicad_pcb> <out.kicad_pcb> [report.json] [--dangling]   (--dangling: only remove the dangling tracks, in its own process)

Why: `route_all.connected_pads` calls a pad connected when any track of the net ends inside it, so a pad that only touches an island (the
J1 ties, an escape stub) counts as done although the island does not reach the rest of the net. This step builds the real islands per
net (pads, tracks, vias; vias and through-hole pads of GND and +5V join their plane) and joins each island that is not the main one,
smallest first, with the same kit paths as the router. A dangling track (one end touches nothing) is removed first."""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))

import pcbnew  # noqa: E402

import kit  # noqa: E402
import route_all as RA  # noqa: E402

TOUCH = 0.03
PLANE_NETS = {"GND": "In1.Cu", "+5V": "In2.Cu"}


class Graph:
    """Islands of one net over the model of a router: nodes are ("pad", i), ("trk", i), ("via", i); the plane is ("plane", 0)."""

    def __init__(self, model, net):
        self.m, self.net = model, net
        self.pads = [(poly, ref, num, lay) for n, poly, ref, num, lay in model.pads if n == net]
        self.trks = [(ly, a, b, w) for n, ly, a, b, w in model.tracks if n == net]
        self.vias = [c for n, c, d, dr in model.vias if n == net]
        self.parent = {}
        for k in range(len(self.pads)):
            self.parent[("pad", k)] = ("pad", k)
        for k in range(len(self.trks)):
            self.parent[("trk", k)] = ("trk", k)
        for k in range(len(self.vias)):
            self.parent[("via", k)] = ("via", k)
        self.parent[("plane", 0)] = ("plane", 0)
        self.build()

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)

    def build(self):
        plane = self.net in PLANE_NETS
        for i, (ly, a, b, w) in enumerate(self.trks):
            for j, (ly2, c, d, w2) in enumerate(self.trks):
                if j <= i or ly2 != ly:
                    continue
                if min(kit.pt_seg(p, c, d) for p in (a, b)) < TOUCH or min(kit.pt_seg(p, a, b) for p in (c, d)) < TOUCH:
                    self.join(("trk", i), ("trk", j))
            for k, v in enumerate(self.vias):
                if min(math.hypot(p[0] - v[0], p[1] - v[1]) for p in (a, b)) < TOUCH + 0.05:
                    self.join(("trk", i), ("via", k))
            for k, (poly, ref, num, lay) in enumerate(self.pads):
                if ly in lay and (kit.inside(a, poly) or kit.inside(b, poly)):
                    self.join(("trk", i), ("pad", k))
        for k, (poly, ref, num, lay) in enumerate(self.pads):
            for q, v in enumerate(self.vias):
                if kit.inside(v, poly):
                    self.join(("pad", k), ("via", q))
            if plane and ("*.Cu" in lay or ("F.Cu" in lay and "B.Cu" in lay)):
                self.join(("pad", k), ("plane", 0))
        if plane:
            for q in range(len(self.vias)):
                self.join(("via", q), ("plane", 0))

    def islands(self):
        out = {}
        for x in self.parent:
            if x == ("plane", 0) and self.net not in PLANE_NETS:
                continue
            out.setdefault(self.find(x), []).append(x)
        return list(out.values())

    def points(self, island):
        """kit.r4 points of an island that a new track may end on (the same points as Router.targets)."""
        out = set()
        for kind, k in island:
            if kind == "pad":
                poly = self.pads[k][0]
                out.add(kit.r4((sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4)))
            elif kind == "via":
                out.add(kit.r4(self.vias[k]))
            elif kind == "trk":
                ly, a, b, w = self.trks[k]
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / RA.SAMPLE))
                for i in range(n + 1):
                    t = i / n
                    out.add(kit.r4((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
        return out


def drop_dangling(board):
    """Remove (1) track segments with one end that touches nothing of the same net (a pad, a via, another track end or an inner point), and
    (2) redundant T stubs: a segment whose one end lies only on the inner part of another track (KiCad's DRC calls that end dangling) and
    whose removal does not split an island of its net. The scan works on a snapshot; pcbnew hands out broken objects after board.Remove,
    so the board is queried once and the segments are removed at the end."""
    m = kit.Model(board)
    recs = []
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA":
            recs.append((t, t.GetNetname(), board.GetLayerName(t.GetLayer()), (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)), (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))))
    alive = list(range(len(recs)))
    removed = []
    while True:
        gone = None
        for i in alive:
            t, net, ly, p0, p1 = recs[i]
            if net in PLANE_NETS:
                continue
            kinds = []                        # per end: "exact" (pad, via or another track end), "inner" (on the inner part of another track) or "none"
            for e in (p0, p1):
                kind = "none"
                if any(n == net and ly in lay and kit.inside(e, poly) for n, poly, ref, num, lay in m.pads) or any(
                        n == net and math.hypot(e[0] - c[0], e[1] - c[1]) < TOUCH + 0.05 for n, c, d, dr in m.vias):
                    kind = "exact"
                else:
                    for j in alive:
                        if j == i or recs[j][1] != net or recs[j][2] != ly:
                            continue
                        a, b = recs[j][3], recs[j][4]
                        if min(math.hypot(e[0] - a[0], e[1] - a[1]), math.hypot(e[0] - b[0], e[1] - b[1])) < TOUCH:
                            kind = "exact"
                            break
                        if kit.pt_seg(e, a, b) < TOUCH:
                            kind = "inner"
                kinds.append(kind)
            if sorted(kinds) == ["exact", "none"] or sorted(kinds) == ["inner", "none"]:
                gone = i
                break
            if sorted(kinds) == ["exact", "inner"]:
                keep = lambda j: j != i
                m_all, m_rest = kit.Model.__new__(kit.Model), kit.Model.__new__(kit.Model)
                for mm_, js in ((m_all, alive), (m_rest, [j for j in alive if keep(j)])):
                    mm_.pads, mm_.vias = m.pads, m.vias
                    mm_.tracks = [(recs[j][1], recs[j][2], recs[j][3], recs[j][4], 0.2) for j in js]
                if len(Graph(m_rest, net).islands()) <= len(Graph(m_all, net).islands()):
                    gone = i
                    break
        if gone is None:
            break
        alive.remove(gone)
        removed.append(gone)
    for i in removed:
        board.Remove(recs[i][0])
    return len(removed)


def join_width(net, pads, track_widths):
    """Width of the track that joins an island to its net. A current-carrying net (MAIN_PATH_PADS) gets the branch width only when the
    island has no main-path pad and no track wider than the branch width; any other island is part of the current path (a 0.2 mm piece
    in the VBUS path of J1 to TVS1 was the fault this replaces). `pads` = [(ref, num)], `track_widths` in mm."""
    if net not in RA.R.MAIN_PATH_PADS:
        return RA.width_of(net)
    on_main = any(RA.R.is_main_path_pad(net, ref, num) for ref, num in pads)
    wide = any(w > RA.R.BRANCH_WIDTH + 1e-6 for w in track_widths)
    return RA.width_of(net) if on_main or wide else RA.width_of(net, branch=True)


def main(src, dst, report=None, dangling_only=False):
    board = pcbnew.LoadBoard(src)
    if dangling_only:                        # a separate process: after board.Remove pcbnew hands out broken objects (the router would crash)
        n = drop_dangling(board)
        pcbnew.SaveBoard(dst, board)
        print(json.dumps({"dangling_removed": n}))
        sys.stdout.flush()
        os._exit(0)
    res = {"joined": [], "failed": []}
    rt = RA.Router(board)
    for poly in RA.rt_keepouts(board):
        rt.model.keepouts.append(poly)
    if os.environ.get("LABELS"):             # the label spots that the test point stage reserved
        with open(os.environ["LABELS"], encoding="utf-8") as f:
            rt.model.reserve(json.load(f)["tps"].get("labels", []))
    failed_keys = set()
    for net in sorted({n for n, *_ in rt.model.pads if n and not n.startswith("unconnected-")}):
        for _round in range(6):
            g = Graph(rt.model, net)
            isl = g.islands()
            main_i = max(isl, key=lambda i: (("plane", 0) in i, sum(1 for x in i if x[0] == "pad"), len(i)))
            rest = [i for i in isl if i is not main_i and not (failed_keys & {(g.pads[k][1], g.pads[k][2]) for _, k in i if _ == "pad"})]
            if net in PLANE_NETS:
                rest = [i for i in rest if any(x[0] == "pad" for x in i)]                        # a bare track piece is not a pad that lacks its plane
            if not rest:
                break
            island = min(rest, key=len)
            allow = g.points(main_i)
            pads = [x for x in island if x[0] == "pad"]
            done = False
            w = join_width(net, [(g.pads[k][1], g.pads[k][2]) for _, k in pads], [g.trks[k][3] for kind, k in island if kind == "trk"])
            if net in PLANE_NETS:
                for _, k in pads:
                    poly, ref, num, lay = g.pads[k]
                    bottom = "B.Cu" in lay and "F.Cu" not in lay
                    if rt.fanout(net, ref, num, "B.Cu" if bottom else "F.Cu", center=(sum(q[0] for q in poly) / 4, sum(q[1] for q in poly) / 4)):
                        res["joined"].append("%s %s.%s fan-out" % (net, ref, num))
                        done = True
                        break
                if not done:
                    res["failed"].append("%s island %s" % (net, [(g.pads[k][1], g.pads[k][2]) for _, k in pads][:3]))
                    failed_keys |= {(g.pads[k][1], g.pads[k][2]) for _, k in pads}
                continue
            starts = []
            for _, k in pads:
                poly, ref, num, lay = g.pads[k]
                starts.append((ref, num, (sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4), lay))
            for kind, k in island:
                if kind == "trk":
                    ly, a, b, ww = g.trks[k]
                    for q, e in enumerate((a, b)):
                        starts.append(("_", "%d_%d" % (k, q), e, {ly}))
            starts.sort(key=lambda s_: min(math.hypot(s_[2][0] - p[0], s_[2][1] - p[1]) for p in allow))
            for ww in (w, RA.R.BRANCH_WIDTH) if w > RA.R.BRANCH_WIDTH else (w,):          # the full width first; a narrow neck only where it does not fit (fine-pitch pins)
                for st in starts[:6]:
                    how = rt.connect(net, st, ww, allow=allow)
                    if how:
                        res["joined"].append("%s %s.%s %s" % (net, st[0], st[1], how))
                        done = True
                        break
                if done:
                    break
            if not done:
                res["failed"].append("%s island %s" % (net, [(g.pads[k][1], g.pads[k][2]) for _, k in pads][:3] or "tracks"))
                failed_keys |= {(g.pads[k][1], g.pads[k][2]) for _, k in pads} or {("tracks", str(len(res["failed"])))}
                if not pads:
                    break
    pcbnew.SaveBoard(dst, board)
    print(json.dumps(res, indent=1))
    if report:
        json.dump(res, open(report, "w"), indent=1)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main(*[a for a in sys.argv[1:] if not a.startswith("--")][:3], dangling_only="--dangling" in sys.argv)
