# SPDX-License-Identifier: Apache-2.0
"""Spike: post-route clean-up. Connects the pairs that the DRC reports as `unconnected_items` after Freerouting and the
stitcher, with a small deterministic A* grid router on four layers.

Each pair is routed on its own: obstacles are the copper of other nets (pads, tracks, vias, board edge, slot, rule areas)
grown by the clearance plus half the track width; the copper of the same net is free. Vias are through vias and keep the
hole-to-hole distance; no via touches an SMD pad of any net, the same net included (pcb_rules.via_hits_smd_pad; plan 08
section 4.3, HW-008). New copper is added to the obstacle maps before the next pair. No random numbers; pairs in report
order. The result is checked by `kicad-cli pcb drc`, which this script does not replace.

Usage: python3 pcb_fix.py <in.kicad_pcb> <drc.json> <out.kicad_pcb>            route the unconnected pairs
       python3 pcb_fix.py auto <folder>                                        rounds of ripup, route and DRC on <folder>/stitched.kicad_pcb
       python3 pcb_fix.py ripup <in.kicad_pcb> <drc.json> <out.kicad_pcb>      remove a track at each clearance finding
Exit code 1 when a pair could not be routed.
"""
import heapq
import json
import math
import re
import sys

import numpy as np
import pcbnew
from scipy import ndimage

import mech_outline as MO
import pcb_full as P
import pcb_rules as R
import pcb_stitch as S

RES = 0.05                    # grid step, mm
SIGHT = 0.06                  # extra margin against grid rounding and diagonal moves, mm (about 1.2 grid steps)
VIA_COST = 24.0               # in grid steps (1.2 mm)
INNER_COST = 2.5              # cost factor on In1 and In2 (the planes): the outer layers are preferred
WINDOW = 8.0                  # mm around the two end points that the search may use
LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
LAYER_ID = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}
COST = {"F.Cu": 1.0, "In1.Cu": INNER_COST, "In2.Cu": INNER_COST, "B.Cu": 1.0}


def mmf(v):
    return pcbnew.ToMM(v)


def seg_points(x0, y0, x1, y1, step):
    n = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step)))
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]


def via_dia(via):
    """Via diameter in mm (the SWIG binding takes a layer argument or none, depending on the KiCad build)."""
    try:
        return mmf(via.GetWidth(pcbnew.F_Cu))
    except TypeError:
        return mmf(via.GetWidth())


def parse_item(desc):
    """('pad', ref, number, net, layer) | ('track', net, layer) | ('via', net) from a DRC item description."""
    m = re.match(r"(?:PTH |SMD )?[Pp]ad (\S+) \[(.*?)\] of (\S+)(?: on (\S+))?", desc)
    if m:
        return ("pad", m.group(3), m.group(1), m.group(2), m.group(4))
    m = re.match(r"Track \[(.*?)\] on (\S+?),", desc)
    if m:
        return ("track", m.group(1), m.group(2))
    m = re.match(r"Via \[(.*?)\]", desc)
    if m:
        return ("via", m.group(1))
    return None


class Fixer:
    only = None        # when set, the layers (names) every route may use, whatever the net

    def __init__(self, board):
        self.b = board
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = mmf(bb.GetX()) - 1.0, mmf(bb.GetY()) - 1.0
        self.nx = int(round((mmf(bb.GetRight()) - self.x0 + 1.0) / RES)) + 1
        self.ny = int(round((mmf(bb.GetBottom()) - self.y0 + 1.0) / RES)) + 1
        self.enabled = {L: board.IsLayerEnabled(LAYER_ID[L]) for L in LAYERS}    # plan 22 S3 item 8: a two-layer board has no In1, In2
        self.nets = {}                                    # name -> id
        for nm, _ in sorted(board.GetNetsByName().items(), key=lambda kv: str(kv[0])):
            if str(nm):
                self.nets[str(nm)] = len(self.nets) + 1
        self.cu = {L: np.zeros((self.ny, self.nx), dtype=np.int32) for L in LAYERS}
        self.hard = {L: np.zeros((self.ny, self.nx), dtype=bool) for L in LAYERS}   # keep-outs: nothing may enter
        self.via_pts = []
        self.segs = []                                    # (layer, x0, y0, x1, y1, w, net)
        self.pads = {}
        self.pad_boxes = []                               # (x0, y0, x1, y1, is_smd): input of pcb_rules.via_hits_smd_pad
        self.added = []
        self._load()
        self.via_in_pad = self.via_in_pad_mask()          # cells where a via centre would touch an SMD pad (any net)

    # ----------------------------------------------------------------- raster
    def cell(self, x, y):
        return int(round((x - self.x0) / RES)), int(round((y - self.y0) / RES))

    def xy(self, ix, iy):
        """Grid cell centre in mm, on the 0.1 um Specctra grid (pcb_stitch.snap): the router's tracks end on the centre of
        a via placed here (batch p1b10: off-centre ends made the clean-up rip up ring stubs)."""
        return S.snap(self.x0 + ix * RES), S.snap(self.y0 + iy * RES)

    def stamp_rect(self, arr, x0, y0, x1, y1, val, grow=0.0):
        ix0 = max(0, int(math.floor((x0 - grow - self.x0) / RES)))
        ix1 = min(self.nx - 1, int(math.ceil((x1 + grow - self.x0) / RES)))
        iy0 = max(0, int(math.floor((y0 - grow - self.y0) / RES)))
        iy1 = min(self.ny - 1, int(math.ceil((y1 + grow - self.y0) / RES)))
        if ix1 >= ix0 and iy1 >= iy0:
            sl = arr[iy0:iy1 + 1, ix0:ix1 + 1]
            if val is True:
                sl[:] = True
            else:
                sl[sl == 0] = val

    def stamp_disc(self, arr, cx, cy, r, val):
        rc = int(math.ceil(r / RES)) + 1
        ix, iy = self.cell(cx, cy)
        for dy in range(-rc, rc + 1):
            for dx in range(-rc, rc + 1):
                x, y = ix + dx, iy + dy
                if 0 <= x < self.nx and 0 <= y < self.ny:
                    px, py = self.xy(x, y)
                    if math.hypot(px - cx, py - cy) <= r + 1e-9:
                        if val is True:
                            arr[y, x] = True
                        elif arr[y, x] == 0:
                            arr[y, x] = val

    def stamp_seg(self, arr, x0, y0, x1, y1, w, val):
        for px, py in seg_points(x0, y0, x1, y1, RES / 2):
            self.stamp_disc(arr, px, py, w / 2, val)

    def _load(self):
        b = self.b
        for f in b.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                x0, y0, x1, y1 = mmf(bb.GetX()), mmf(bb.GetY()), mmf(bb.GetRight()), mmf(bb.GetBottom())
                nm = p.GetNetname()
                nid = self.nets.get(nm, 0) or -1
                tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                layers = [L for L in LAYERS if (tht or p.IsOnLayer(LAYER_ID[L]))]
                npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                for L in layers:
                    self.stamp_rect(self.cu[L], x0, y0, x1, y1, -1 if npth else nid)
                pos = p.GetPosition()
                self.pads[(f.GetReference(), p.GetNumber())] = (mmf(pos.x), mmf(pos.y), nm)
                self.pad_boxes.append((x0, y0, x1, y1, S.is_smd_pad(p)))
        tr = b.Tracks()
        for it in [tr[i] for i in range(tr.size())]:
            nid = self.nets.get(it.GetNetname(), 0) or -1
            if it.GetClass() == "PCB_VIA":
                x, y = mmf(it.GetPosition().x), mmf(it.GetPosition().y)
                self.via_pts.append((x, y))
                for L in LAYERS:
                    self.stamp_disc(self.cu[L], x, y, via_dia(it) / 2, nid)
            elif it.GetClass() == "PCB_TRACK":
                L = b.GetLayerName(it.GetLayer())
                if L in self.cu:
                    s, e = it.GetStart(), it.GetEnd()
                    self.segs.append((L, mmf(s.x), mmf(s.y), mmf(e.x), mmf(e.y), mmf(it.GetWidth()), it.GetNetname()))
                    self.stamp_seg(self.cu[L], mmf(s.x), mmf(s.y), mmf(e.x), mmf(e.y), mmf(it.GetWidth()), nid)
        for z in b.Zones():                                # rule areas: bounding boxes (conservative)
            if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
                bb = z.GetBoundingBox()
                for L in LAYERS:
                    if z.IsOnLayer(LAYER_ID[L]):
                        self.stamp_rect(self.hard[L], mmf(bb.GetX()), mmf(bb.GetY()), mmf(bb.GetRight()), mmf(bb.GetBottom()), True)

    def via_in_pad_mask(self):
        """Boolean map: True where a via (R.VIA_DIA) centred on the cell would touch an SMD pad of any net, by
        pcb_rules.via_hits_smd_pad itself, evaluated at the cell centre (the point where commit places the via).
        Only the cells near each pad are evaluated; the rest stay False."""
        mask = np.zeros((self.ny, self.nx), dtype=bool)
        reach = R.VIA_DIA / 2 + R.VIA_IN_PAD_GROW + RES
        for box in self.pad_boxes:
            if not box[4]:
                continue
            ix0, iy0 = self.cell(box[0] - reach, box[1] - reach)
            ix1, iy1 = self.cell(box[2] + reach, box[3] + reach)
            for iy in range(max(0, iy0), min(self.ny - 1, iy1) + 1):
                for ix in range(max(0, ix0), min(self.nx - 1, ix1) + 1):
                    if not mask[iy, ix] and R.via_hits_smd_pad(*self.xy(ix, iy), R.VIA_DIA, (box,)):
                        mask[iy, ix] = True
        return mask

    def inside_mask(self, margin):
        """Boolean map: cell centre inside the PCB outline (the circle minus the notch circle, as MO.inside_pcb), `margin` from the edge."""
        xs = self.x0 + np.arange(self.nx) * RES - P.CX
        ys = P.CY - (self.y0 + np.arange(self.ny) * RES)
        X, Y = np.meshgrid(xs, ys)
        circle = np.hypot(X, Y) <= MO.R_PCB - margin
        ncx, ncy = MO.polar(MO.R_PCB, MO.m("NOTCH_AZ"))
        return circle & (np.hypot(X - ncx, Y - ncy) >= MO.m("NOTCH_R") + margin)

    # ----------------------------------------------------------------- one connection
    def route(self, net, p0, l0, p1, l1, width, sight=SIGHT, window=WINDOW):
        """Route net from p0 (layer l0) to p1 (layer l1). Returns list of ('seg', layer, a, b) / ('via', xy) or None."""
        nid = self.nets[net]
        clr = R.CLEARANCE + sight
        ok, via_ok = {}, None
        inside_t = self.inside_mask(R.EDGE_CLEARANCE + width / 2 + sight)
        inside_v = self.inside_mask(R.EDGE_CLEARANCE + R.VIA_DIA / 2 + sight)
        def disc(r):
            n = int(math.ceil(r / RES))
            yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
            return (xx * xx + yy * yy) * RES * RES <= r * r + 1e-9
        for L in LAYERS:
            other = (self.cu[L] != 0) & (self.cu[L] != nid)
            dist = ndimage.distance_transform_edt(~other, sampling=RES) if other.any() else np.full((self.ny, self.nx), 1e9)
            hard_t = ndimage.binary_dilation(self.hard[L], structure=disc(width / 2 + sight)) if self.hard[L].any() else self.hard[L]
            hard_v = ndimage.binary_dilation(self.hard[L], structure=disc(R.VIA_DIA / 2 + sight)) if self.hard[L].any() else self.hard[L]
            ok[L] = (dist >= clr + width / 2) & inside_t & ~hard_t
            if L not in (self.only or R.layers_allowed(net, LAYERS)) or not self.enabled[L]:    # plane layers are closed to the outer-only nets
                ok[L] = np.zeros_like(ok[L])                                                     # and every layer the board does not have
            vo = (dist >= clr + R.VIA_DIA / 2) & inside_v & ~hard_v
            via_ok = vo if via_ok is None else (via_ok & vo)
        hole = np.zeros((self.ny, self.nx), dtype=bool)
        for vx, vy in self.via_pts:                            # hole-to-hole: centre distance
            self.stamp_disc(hole, vx, vy, R.VIA_DRILL + R.HOLE_TO_HOLE + sight, True)
        via_ok &= ~hole
        via_ok &= ~self.via_in_pad                             # no via-in-pad, any net (plan 08 section 4.3)
        s = self.cell(*p0) + (LAYERS.index(l0),)
        g = self.cell(*p1) + (LAYERS.index(l1),)
        if R.via_hits_smd_pad(p0[0], p0[1], R.VIA_DIA, self.pad_boxes):
            via_ok[s[1], s[0]] = False                         # a via on the start cell sits at p0 itself (commit)
        for lay in (s, g):                                     # the end points are on same-net copper: always free
            ok[LAYERS[lay[2]]][lay[1], lay[0]] = True
        wx0, wx1 = sorted((s[0], g[0]))
        wy0, wy1 = sorted((s[1], g[1]))
        m = int(window / RES)
        wx0, wy0, wx1, wy1 = max(0, wx0 - m), max(0, wy0 - m), min(self.nx - 1, wx1 + m), min(self.ny - 1, wy1 + m)
        dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]

        def h(x, y):
            dx, dy = abs(x - g[0]), abs(y - g[1])
            return (dx + dy) + (1.414 - 2.0) * min(dx, dy)
        openq = [(h(s[0], s[1]), 0.0, s)]
        best = {s: 0.0}
        came = {}
        while openq:
            f, cost, cur = heapq.heappop(openq)
            if cur == g:
                break
            if cost > best.get(cur, 1e18):
                continue
            x, y, li = cur
            L = LAYERS[li]
            for dx, dy, c in dirs:
                nx_, ny_ = x + dx, y + dy
                if not (wx0 <= nx_ <= wx1 and wy0 <= ny_ <= wy1) or not ok[L][ny_, nx_]:
                    continue
                if dx and dy and not (ok[L][y, nx_] and ok[L][ny_, x]):      # no corner cutting
                    continue
                st = (nx_, ny_, li)
                nc = cost + c * COST[L]
                if nc < best.get(st, 1e18):
                    best[st] = nc
                    came[st] = cur
                    heapq.heappush(openq, (nc + h(nx_, ny_), nc, st))
            if via_ok[y, x]:
                for lj, L2 in enumerate(LAYERS):
                    if lj != li and ok[L2][y, x]:
                        st = (x, y, lj)
                        nc = cost + VIA_COST
                        if nc < best.get(st, 1e18):
                            best[st] = nc
                            came[st] = cur
                            heapq.heappush(openq, (nc + h(x, y), nc, st))
        if g not in came and s != g:
            return None
        path = [g]
        while path[-1] != s:
            path.append(came[path[-1]])
        path.reverse()
        return path

    def commit(self, net, path, p0, p1, width):
        """Add tracks and vias for a path. Plan 22 S3 item 3 (RQ-02, RQ-03, RQ-04): the grid path has 45 degree steps; its
        runs are merged, and the two end points p0 and p1 (pad centres, off the grid) are reached by moving the first and the
        last corner (`pcb_rules.anchor_ends`), so that every segment stays on the 45 degree grid and no short stub with an
        odd angle is left at a pad. When the ends are too close for that, the old way is used: the end replaces the first
        or last grid point."""
        nid = self.nets[net]
        ni = self.b.GetNetsByName()[net]
        grid = [(self.xy(x, y), LAYERS[li]) for x, y, li in path]
        groups, cur = [], [grid[0]]                            # runs of one layer; a layer change at one point is a via
        for k in range(1, len(grid)):
            if grid[k][1] != grid[k - 1][1]:
                groups.append(cur)
                cur = []
            cur.append(grid[k])
        groups.append(cur)
        n_seg = 0
        pos = 0                                                # index of the group's first point in `grid`
        for gi, grp in enumerate(groups):
            la = grp[0][1]
            if gi > 0:                                         # the via between the groups sits at the group's first point
                a = p0 if pos == 0 else grid[pos][0]
                if R.via_hits_smd_pad(a[0], a[1], R.VIA_DIA, self.pad_boxes):     # guard: route() keeps vias off pads
                    raise ValueError("via in an SMD pad at (%.3f, %.3f) on net %s" % (a[0], a[1], net))
                self.add_via(net, a, ni, nid, n_seg)
            if gi == 0 and len(groups) > 1 and len(grp) == 1:  # a path that starts with a via: the via sits at p0 itself
                pos += len(grp)
                continue
            start = p0 if gi == 0 else grp[0][0]
            end = p1 if gi == len(groups) - 1 else grp[-1][0]
            verts = [grp[0][0]]
            def heading(p, q):                                 # the grid step as one of the eight directions (the cell
                return tuple((q[i] - p[i] > 1e-3) - (q[i] - p[i] < -1e-3) for i in (0, 1))      # centres are rounded to 0.1 um)
            for k in range(1, len(grp) - 1):
                if heading(grp[k - 1][0], grp[k][0]) != heading(grp[k][0], grp[k + 1][0]):
                    verts.append(grp[k][0])
            if len(grp) > 1:
                verts.append(grp[-1][0])
            else:
                verts = [start, end]
            line = R.anchor_ends(verts, start, end) if len(verts) >= 2 else None
            if line is None:
                line = [start] + verts[1:-1] + [end]
            for q0, q1 in zip(line, line[1:]):
                if abs(q0[0] - q1[0]) < 1e-6 and abs(q0[1] - q1[1]) < 1e-6:
                    continue
                t = pcbnew.PCB_TRACK(self.b)
                t.SetStart(P.vec(*q0))
                t.SetEnd(P.vec(*q1))
                t.SetWidth(P.mm(width))
                t.SetLayer(LAYER_ID[la])
                t.SetNet(ni)
                t.SetUuid(P.det_uuid("fix:trk:%s:%d:%d" % (net, len(self.added), n_seg)))
                n_seg += 1
                self.b.Add(t)
                self.stamp_seg(self.cu[la], q0[0], q0[1], q1[0], q1[1], width, nid)
                self.segs.append((la, q0[0], q0[1], q1[0], q1[1], width, net))
                self.added.append(("track", net, la, q0, q1))
            pos += len(grp)

    def add_via(self, net, a, ni, nid, i):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P.vec(*a))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(pcbnew.PADSTACK.ALL_LAYERS, P.mm(R.VIA_DIA)) if hasattr(pcbnew, "PADSTACK") else v.SetWidth(P.mm(R.VIA_DIA))
        v.SetDrill(P.mm(R.VIA_DRILL))
        v.SetNet(ni)
        v.SetUuid(P.det_uuid("fix:via:%s:%d:%d" % (net, len(self.added), i)))
        self.b.Add(v)
        self.via_pts.append(a)
        for L in LAYERS:
            self.stamp_disc(self.cu[L], a[0], a[1], R.VIA_DIA / 2, nid)
        self.added.append(("via", net, a))

    # ----------------------------------------------------------------- items of the report
    def locate(self, item, other_pt):
        """(point, layer, net) of a DRC item: a pad centre, or the nearest point of the item's track."""
        kind = parse_item(item["description"])
        if kind is None:
            return None
        pos = (item["pos"]["x"], item["pos"]["y"])
        if kind[0] == "pad":
            _, ref, num, net, lname = kind
            x, y, nm = self.pads[(ref, num)]
            lay = lname if lname in LAYERS else "F.Cu"
            return (x, y), lay, net
        if kind[0] == "track":
            _, net, lname = kind
            best, bp = 1e9, None
            for L, x0, y0, x1, y1, w, n in self.segs:
                if n != net or L != lname:
                    continue
                for px, py in seg_points(x0, y0, x1, y1, RES):
                    d = math.hypot(px - pos[0], py - pos[1])
                    if d < best:
                        best, bp = d, (px, py)
            return (bp, lname, net) if bp and best < 1.0 else None
        if kind[0] == "via":                               # a through via: any layer; the caller takes the other end's layer
            best, bp = 0.5, None
            for vx, vy in self.via_pts:
                d = math.hypot(vx - pos[0], vy - pos[1])
                if d < best:
                    best, bp = d, (vx, vy)
            return (bp, None, kind[1]) if bp else None
        return None


def run_of(seg, same, stop):
    """The chain of track segments around `seg` (same net and layer) up to junctions, vias and pads.
    same: segments of that net and layer as (item, a, b) with rounded end points; stop: rounded points that end a run."""
    pts = {}
    for it, a, b in same:
        pts.setdefault(a, []).append(it)
        pts.setdefault(b, []).append(it)
    chain, todo = [seg], [seg]
    ends = {id(it): (a, b) for it, a, b in same}
    while todo:
        cur = todo.pop()
        for p in ends[id(cur)]:
            if p in stop or len(pts[p]) != 2:
                continue
            for other in pts[p]:
                if other is not cur and all(other is not c for c in chain):
                    chain.append(other)
                    todo.append(other)
    return chain


def ripup_clearance(src, drc, dst):
    """Remove the whole track run (up to junctions, vias and pads) of one track for each `clearance` finding, so that
    `main` routes the connection again by its own rules. Prefers the net that is not GND. Returns the count of segments."""
    board = pcbnew.LoadBoard(src)
    rep = json.load(open(drc, encoding="utf-8"))
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    rnd = lambda v: round(mmf(v), 3)              # noqa: E731
    stop = set()
    for it in items:
        if it.GetClass() == "PCB_VIA":
            stop.add((rnd(it.GetPosition().x), rnd(it.GetPosition().y)))
    for f in board.GetFootprints():
        for p in f.Pads():
            stop.add((rnd(p.GetPosition().x), rnd(p.GetPosition().y)))
    removed, gone = 0, []
    for v in rep["violations"]:
        if v["type"] not in RIPUP_KINDS:
            continue
        for vi in [i for i in v["items"] if i["description"].startswith("Via")]:     # a via at fault goes with its tracks
            vx, vy = vi["pos"]["x"], vi["pos"]["y"]
            for it in items:
                if all(it is not g for g in gone) and (
                        (it.GetClass() == "PCB_VIA" and math.hypot(mmf(it.GetPosition().x) - vx, mmf(it.GetPosition().y) - vy) < 0.02)
                        or (it.GetClass() == "PCB_TRACK" and any(math.hypot(mmf(e.x) - vx, mmf(e.y) - vy) < 0.02
                                                                  for e in (it.GetStart(), it.GetEnd())))):
                    gone.append(it)
                    board.Remove(it)
                    removed += 1
        cand = [i for i in v["items"] if i["description"].startswith("Track")]
        cand.sort(key=lambda i: i["description"].startswith("Track [GND]"))
        if not cand:
            continue
        kind = parse_item(cand[0]["description"])
        same = [(it, (rnd(it.GetStart().x), rnd(it.GetStart().y)), (rnd(it.GetEnd().x), rnd(it.GetEnd().y)))
                for it in items if it.GetClass() == "PCB_TRACK" and it.GetNetname() == kind[1]
                and board.GetLayerName(it.GetLayer()) == kind[2] and all(it is not g for g in gone)]
        best, bit = 0.2, None
        for it, a, b in same:
            d = min(math.hypot(px - cand[0]["pos"]["x"], py - cand[0]["pos"]["y"])
                    for px, py in seg_points(a[0], a[1], b[0], b[1], 0.05))
            if d < best:
                best, bit = d, it
        if bit is None:
            continue
        for it in run_of(bit, same, stop):
            gone.append(it)
            board.Remove(it)
            removed += 1
    _KEEP.extend(gone)
    pcbnew.SaveBoard(dst, board)
    P.normalise_uuids(dst)
    print(json.dumps({"ripped_up_segments": removed}))
    return removed


RIPUP_KINDS = ("clearance", "copper_edge_clearance", "hole_clearance", "track_not_centered_on_via", "connection_width")
_KEEP = []     # removed items stay referenced (the Python wrapper would free them twice)


def reroute_nets(board, nets):
    """Rip up every track and via of the given nets (a list; the first is routed first; never the plane nets) and route each
    net again from its pads: a minimum spanning tree over the pad centres, each link by the A* router.
    Returns (routed nets, failed nets)."""
    gone = []
    tr = board.Tracks()
    for it in [tr[i] for i in range(tr.size())]:
        if it.GetNetname() in nets:
            gone.append(it)
            board.Remove(it)
    _KEEP.extend(gone)
    fx = Fixer(board)
    ok, bad = [], []
    for net in nets:
        pads = sorted((ref, num, x, y) for (ref, num), (x, y, n) in fx.pads.items() if n == net)
        layer = {}
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == net:
                    layer[(f.GetReference(), p.GetNumber())] = "B.Cu" if (p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu)) else "F.Cu"
        if len(pads) < 2:
            continue
        w = width_for(net, None)
        done, todo, failed = [pads[0]], pads[1:], False
        while todo:                                         # Prim: the nearest unconnected pad to the connected set
            d, a, b = min((math.hypot(p[2] - q[2], p[3] - q[3]), q, p) for q in done for p in todo)
            path = fx.route(net, (a[2], a[3]), layer[(a[0], a[1])], (b[2], b[3]), layer[(b[0], b[1])], w)
            if path is None:
                path = fx.route(net, (a[2], a[3]), layer[(a[0], a[1])], (b[2], b[3]), layer[(b[0], b[1])], w, window=2 * WINDOW)
            if path is None:
                failed = True
                break
            fx.commit(net, path, (a[2], a[3]), (b[2], b[3]), w)
            done.append(b)
            todo.remove(b)
        (bad if failed else ok).append(net)
    return ok, bad


def blockers(board, net, pairs, fx, margin=2.5, limit=5):
    """Small nets (not plane nets, not the main VBUS path) with copper near the failed connection, nearest first."""
    pts = []
    for p in pairs:
        for d in p[1:]:
            pass
    lo = [1e9, 1e9]
    hi = [-1e9, -1e9]
    for (ref, num), (x, y, n) in fx.pads.items():
        if n == net:
            lo = [min(lo[0], x), min(lo[1], y)]
            hi = [max(hi[0], x), max(hi[1], y)]
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    near = {}
    for L, x0, y0, x1, y1, w, n in fx.segs:
        if n == net or n in R.PLANE_NETS or n in R.MAIN_PATH_NETS or not n:
            continue
        if min(x0, x1) - margin <= hi[0] and max(x0, x1) + margin >= lo[0] and min(y0, y1) - margin <= hi[1] and max(y0, y1) + margin >= lo[1]:
            d = math.hypot((x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy)
            near[n] = min(near.get(n, 1e9), d)
    return [n for n, _ in sorted(near.items(), key=lambda kv: (kv[1], kv[0]))][:limit]


def prune_stubs(board, tol=0.01):
    """Remove track segments with a free end until none is left: an end is held when a via, a pad of the same net (its box),
    or another segment of the same net and layer (end or middle) is there. Returns the count removed."""
    total = 0
    while True:
        tr = board.Tracks()
        items = [tr[i] for i in range(tr.size())]
        vias = [(mmf(i.GetPosition().x), mmf(i.GetPosition().y)) for i in items if i.GetClass() == "PCB_VIA"]
        segs = [(i, i.GetNetname(), board.GetLayerName(i.GetLayer()),
                 (mmf(i.GetStart().x), mmf(i.GetStart().y)), (mmf(i.GetEnd().x), mmf(i.GetEnd().y)))
                for i in items if i.GetClass() == "PCB_TRACK"]
        pads = [(p.GetNetname(), mmf(p.GetBoundingBox().GetX()), mmf(p.GetBoundingBox().GetY()),
                 mmf(p.GetBoundingBox().GetRight()), mmf(p.GetBoundingBox().GetBottom()))
                for f in board.GetFootprints() for p in f.Pads()]

        def held(seg, pt):
            for vx, vy in vias:
                if math.hypot(vx - pt[0], vy - pt[1]) < 0.3:
                    return True
            for n, x0, y0, x1, y1 in pads:
                if n == seg[1] and x0 - tol <= pt[0] <= x1 + tol and y0 - tol <= pt[1] <= y1 + tol:
                    return True
            for o in segs:
                if o[0] is seg[0] or o[1] != seg[1] or o[2] != seg[2]:
                    continue
                (ax, ay), (bx, by) = o[3], o[4]
                L2 = (bx - ax) ** 2 + (by - ay) ** 2
                t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((pt[0] - ax) * (bx - ax) + (pt[1] - ay) * (by - ay)) / L2))
                if math.hypot(pt[0] - (ax + t * (bx - ax)), pt[1] - (ay + t * (by - ay))) < tol:
                    return True
            return False
        dead = [s for s in segs if not held(s, s[3]) or not held(s, s[4])]
        if not dead:
            return total
        for s in dead:
            _KEEP.append(s[0])
            board.Remove(s[0])
            total += 1


def remove_stubs(board, drc):
    """Remove the track segments that the DRC reports as `track_dangling` (a free end) and the vias it reports as
    `via_dangling` when `joins_nothing` holds. Returns the count."""
    n = 0
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    for v in drc.get("violations", []):
        if v["type"] != "track_dangling":
            continue
        for i in v["items"]:
            kind = parse_item(i["description"])
            if not kind or kind[0] != "track":
                continue
            best, bit = 0.3, None
            for it in items:
                if it.GetClass() != "PCB_TRACK" or it.GetNetname() != kind[1] or board.GetLayerName(it.GetLayer()) != kind[2]:
                    continue
                d = min(math.hypot(px - i["pos"]["x"], py - i["pos"]["y"])
                        for px, py in seg_points(mmf(it.GetStart().x), mmf(it.GetStart().y), mmf(it.GetEnd().x), mmf(it.GetEnd().y), 0.05))
                if d < best:
                    best, bit = d, it
            if bit is not None and all(bit is not g for g in _KEEP):
                _KEEP.append(bit)
                board.Remove(bit)
                n += 1
    return n


def count(drc_path, kinds):
    d = json.load(open(drc_path, encoding="utf-8"))
    return sum(1 for v in d.get("violations", []) if v["type"] in kinds) + (len(d["unconnected_items"]) if "unconnected_items" in kinds else 0)


def snap_to_vias(board, tol=0.06, near=None):
    """Move a track end that lies within `tol` of a via of the same net onto the via centre (grid rounding of the router).
    With `near` (points in mm) only ends within 0.2 mm of a point move: the DRC finding sites, because a snap elsewhere can
    break a clearance (ring12 run 8: 0.093 against 0.100 mm). A track that has no length after the move is removed. Returns the count of moved ends and removed tracks."""
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    vias = [(it.GetNetname(), it.GetPosition()) for it in items if it.GetClass() == "PCB_VIA"]
    moved = 0
    for t in items:
        if t.GetClass() != "PCB_TRACK":
            continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            e = get()
            for net, pos in vias:
                d = math.hypot(mmf(e.x - pos.x), mmf(e.y - pos.y))
                if net == t.GetNetname() and 1e-4 < d <= tol and (
                        near is None or any(math.hypot(mmf(e.x) - q[0], mmf(e.y) - q[1]) <= 0.2 for q in near)):
                    put(pos)
                    moved += 1
                    break
    for t in items:
        if t.GetClass() == "PCB_TRACK" and t.GetStart() == t.GetEnd() and (
                near is None or any(math.hypot(mmf(t.GetStart().x) - q[0], mmf(t.GetStart().y) - q[1]) <= 0.2 for q in near)):
            _KEEP.append(t)
            board.Remove(t)
            moved += 1
    return moved


TAIL_MM = 0.5     # a track with a free end shorter than this (a tail beyond a bend) is removed by the last pass (plan 11 S5)


def last_pass(folder, cur, aux, drc):
    """One more pass on the last board: remove stubs, dangling
    vias, and tracks with a free end that are short (under TAIL_MM) or on a plane net (the plane carries the net). Kept only
    when the DRC findings of the kinds below did not rise. Returns the stem of the board to use."""
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    js = "%s/drc_%s.json" % (folder, cur)
    if not count(js, ("track_dangling", "via_dangling", "track_not_centered_on_via")):
        return cur
    board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
    rep = json.load(open(js, encoding="utf-8"))
    sites = [(i["pos"]["x"], i["pos"]["y"]) for v in rep["violations"] if v["type"] == "track_not_centered_on_via"
             for i in v["items"]]
    n = snap_to_vias(board, near=sites)            # ring12 run 8: ends 0.01 to 0.05 mm beside a via made track_not_centered_on_via
    n += prune_stubs(board)
    import pcb_stitch
    n += pcb_stitch.remove_dangling_vias(board, rep)
    for v in rep["violations"]:
        if v["type"] != "track_dangling":
            continue
        for it in v["items"]:
            k = parse_item(it["description"])
            if not k or k[0] != "track":
                continue
            tr = board.Tracks()
            for t in [tr[i] for i in range(tr.size())]:
                if t.GetClass() != "PCB_TRACK" or t.GetNetname() != k[1] or board.GetLayerName(t.GetLayer()) != k[2]:
                    continue
                ends = [(mmf(t.GetStart().x), mmf(t.GetStart().y)), (mmf(t.GetEnd().x), mmf(t.GetEnd().y))]
                if any(math.hypot(e[0] - it["pos"]["x"], e[1] - it["pos"]["y"]) < 0.05 for e in ends) and (
                        k[1] in R.PLANE_NETS or mmf(t.GetLength()) < TAIL_MM):
                    _KEEP.append(t)
                    board.Remove(t)
                    n += 1
                    break
    if not n:
        return cur
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard("%s/fixp.kicad_pcb" % folder, board)
    P.normalise_uuids("%s/fixp.kicad_pcb" % folder)
    aux("fixp")
    drc("%s/fixp.kicad_pcb" % folder, "%s/drc_fixp.json" % folder)
    # kept only when the findings did not rise AND no connection was lost: a dangling finding traded for an unconnected item
    # leaves the total equal, and the track would have been a link (plan 11 S5)
    ok = (count("%s/drc_fixp.json" % folder, kinds) <= count(js, kinds)
          and count("%s/drc_fixp.json" % folder, ("unconnected_items",)) <= count(js, ("unconnected_items",)))
    return "fixp" if ok else cur


def snap_ends_into_vias(board):
    """Move a track end that lies inside the copper of a via of its own net (distance to the centre above 0.1 um and not above the
    via radius) onto the via centre. KiCad counts such an end as connected; the board's own convention is an end within 0.05 mm
    of its via (plan 11 S6). An end that sits on a pad of its net, or on another track of its net and layer, is left alone.
    Returns the count of moved ends."""
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    vias = [(it.GetNetname(), it.GetPosition(), mmf(pcbnew.Cast_to_PCB_VIA(it).GetWidth(pcbnew.F_Cu)) / 2.0)
            for it in items if it.GetClass() == "PCB_VIA"]
    pads = [(p.GetNetname(), mmf(p.GetBoundingBox().GetX()), mmf(p.GetBoundingBox().GetY()),
             mmf(p.GetBoundingBox().GetRight()), mmf(p.GetBoundingBox().GetBottom()))
            for f in board.GetFootprints() for p in f.Pads()]
    tracks = [t for t in items if t.GetClass() == "PCB_TRACK"]
    moved = 0
    for t in tracks:
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            e = get()
            ex, ey = mmf(e.x), mmf(e.y)
            if any(n == t.GetNetname() and x0 - 0.01 <= ex <= x1 + 0.01 and y0 - 0.01 <= ey <= y1 + 0.01
                   for n, x0, y0, x1, y1 in pads):
                continue
            if any(o is not t and o.GetNetname() == t.GetNetname() and o.GetLayer() == t.GetLayer() and any(
                    math.hypot(mmf(q.x) - ex, mmf(q.y) - ey) < 0.01 for q in (o.GetStart(), o.GetEnd())) for o in tracks):
                continue
            for net, pos, rad in vias:
                d = math.hypot(ex - mmf(pos.x), ey - mmf(pos.y))
                if net == t.GetNetname() and 1e-4 < d <= rad:
                    put(pos)
                    moved += 1
                    break
    return moved


def centre_ends(folder, cur, aux, drc):
    """Cleanup step after `last_pass`: snap track ends inside a via of their net onto its centre (`snap_ends_into_vias`). The new
    board `fixv` is kept only when the findings did not rise and no connection was lost; else (and when no end moves) `cur`
    stays. Returns the stem of the board to use."""
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    js = "%s/drc_%s.json" % (folder, cur)
    board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
    if not snap_ends_into_vias(board):
        return cur
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard("%s/fixv.kicad_pcb" % folder, board)
    P.normalise_uuids("%s/fixv.kicad_pcb" % folder)
    aux("fixv")
    drc("%s/fixv.kicad_pcb" % folder, "%s/drc_fixv.json" % folder)
    ok = (count("%s/drc_fixv.json" % folder, kinds) <= count(js, kinds)
          and count("%s/drc_fixv.json" % folder, ("unconnected_items",)) <= count(js, ("unconnected_items",)))
    return "fixv" if ok else cur


def default_profile(board_path):
    """Waiver profile of the strict DRC for a board: stitched-<n>l from its copper layer count (plan 22 S3 item 8)."""
    return "stitched-%dl" % pcbnew.LoadBoard(board_path).GetCopperLayerCount()


def tidy_tracks(folder, cur, aux, drc):
    """Cleanup step after `centre_ends` (plan 22 S3 item 4), in two parts so that a part that costs a finding does not take the other
    with it: `merge_collinear` (board `fixm`), then `smooth_width_steps` (board `fixw`; a wider track can touch a neighbour). Each new
    board is kept only when the findings did not rise and no connection was lost; else (and when nothing changes) the board before
    stays. Returns the stem of the board to use."""
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    for name, step in (("fixm", merge_collinear), ("fixw", smooth_width_steps)):
        js = "%s/drc_%s.json" % (folder, cur)
        board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
        if step(board) == 0:
            continue
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard("%s/%s.kicad_pcb" % (folder, name), board)
        P.normalise_uuids("%s/%s.kicad_pcb" % (folder, name))
        aux(name)
        drc("%s/%s.kicad_pcb" % (folder, name), "%s/drc_%s.json" % (folder, name))
        ok = (count("%s/drc_%s.json" % (folder, name), kinds) <= count(js, kinds)
              and count("%s/drc_%s.json" % (folder, name), ("unconnected_items",)) <= count(js, ("unconnected_items",)))
        if ok:
            cur = name
    return cur


def auto(folder, stem="stitched", profile=None, rounds=5):
    """Rounds of clean-up in `folder` starting from <stem>.kicad_pcb and <stem> DRC json: remove the track runs at clearance
    findings, route the unconnected pairs, check again. Writes fix<N>.kicad_pcb (+ project files, drc_fix<N>.json) and
    returns the stem of the last board. Stops when no clearance finding and no unconnected item is left. `profile` is the waiver
    profile of the strict DRC; None takes stitched-<n>l from the copper layer count of the board (plan 22 S3 item 8)."""
    import shutil
    import subprocess
    here = __file__.rsplit("/", 1)[0]
    if profile is None:
        profile = default_profile("%s/%s.kicad_pcb" % (folder, stem))

    def drc(board, out):
        subprocess.run([sys.executable, here + "/kicad_strict.py", "drc", board, profile, "--out", out],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    def aux(name):
        for ext in ("kicad_pro", "kicad_dru", "kicad_sch", "placement.json"):
            shutil.copyfile("%s/%s.%s" % (folder, stem, ext), "%s/%s.%s" % (folder, name, ext))

    cur = stem
    for n in range(1, rounds + 1):
        js = "%s/drc_%s.json" % (folder, cur)
        if count(js, ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS) == 0:
            break
        src = "%s/%s.kicad_pcb" % (folder, cur)
        if count(js, RIPUP_KINDS):
            rip = "fix%dr" % n
            ripup_clearance(src, js, "%s/%s.kicad_pcb" % (folder, rip))
            aux(rip)
            drc("%s/%s.kicad_pcb" % (folder, rip), "%s/drc_%s.json" % (folder, rip))
            cur, src, js = rip, "%s/%s.kicad_pcb" % (folder, rip), "%s/drc_%s.json" % (folder, rip)
        name = "fix%d" % n
        main(src, js, "%s/%s.kicad_pcb" % (folder, name))
        aux(name)
        drc("%s/%s.kicad_pcb" % (folder, name), "%s/drc_%s.json" % (folder, name))
        cur = name
    cur = last_pass(folder, cur, aux, drc)
    cur = centre_ends(folder, cur, aux, drc)
    cur = octilinear_step(folder, cur, aux, drc)
    cur = usb_pair_again(folder, cur, aux, drc)
    cur = corner_step(folder, cur, aux, drc)
    cur = tidy_tracks(folder, cur, aux, drc)
    print(json.dumps({"cleanup_final_board": cur}))
    return cur


# ---- width and fragment clean-up (plan 22 S3 item 4; RQ-01 width steps, RQ-04 collinear fragments of scripts/hwq)
_REMOVED = []
NODE_TOL = 0.05               # mm: a via or pad centre this close to a segment end touches it (RQ nodes, thresholds.node_tol_mm)


def _run_nodes(board):
    """Segments and the node table of the board's tracks: ({id: (track, net, layer name, (ax, ay), (bx, by))}, nodes), nodes
    maps (net, layer name, x_nm, y_nm) to [(segment id, 'a' or 'b')]; coordinates in nm are exact board units."""
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    segs = {}
    nodes = {}
    for k, t in enumerate([i for i in items if i.GetClass() == "PCB_TRACK"]):
        lay = board.GetLayerName(t.GetLayer())
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        segs[k] = (t, t.GetNetname(), lay, a, b)
        nodes.setdefault((t.GetNetname(), lay, a[0], a[1]), []).append((k, "a"))
        nodes.setdefault((t.GetNetname(), lay, b[0], b[1]), []).append((k, "b"))
    return segs, nodes


class _Touch:
    """Vias and pads of the board by net, read once: `at(net, layer name, x_nm, y_nm)` is True when a via of `net`, or a pad of `net` on
    the layer, is at the point (as `Nodes.touches` of scripts/hwq)."""

    def __init__(self, board):
        self.vias = {}
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                self.vias.setdefault(t.GetNetname(), []).append((mmf(t.GetPosition().x), mmf(t.GetPosition().y)))
        self.pads = {}
        for f in board.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                reach = max(max(mmf(bb.GetWidth()), mmf(bb.GetHeight())) / 2, NODE_TOL) + 0.01
                self.pads.setdefault(p.GetNetname(), []).append((mmf(p.GetPosition().x), mmf(p.GetPosition().y), reach, p))

    def pad_at(self, net, layer_name, x_nm, y_nm):
        """True when a pad of `net` on the layer is at the point."""
        x, y = mmf(x_nm), mmf(y_nm)
        lid = LAYER_ID.get(layer_name)
        return lid is not None and any(p.IsOnLayer(lid) and math.hypot(px - x, py - y) <= r for px, py, r, p in self.pads.get(net, ()))

    def at(self, net, layer_name, x_nm, y_nm):
        x, y = mmf(x_nm), mmf(y_nm)
        if any(math.hypot(vx - x, vy - y) <= NODE_TOL for vx, vy in self.vias.get(net, ())):
            return True
        return self.pad_at(net, layer_name, x_nm, y_nm)


def merge_collinear(board, min_deg=179.9):
    """Plan 22 S3 item 4 (RQ-04): two segments of one net, layer and width that meet at a node with no via, no pad and no third
    segment, and that continue in one direction (interior angle above `min_deg`), become one segment. Repeats until none is left.
    Returns the number of segments removed."""
    removed = 0
    while True:
        segs, nodes = _run_nodes(board)
        touch = _Touch(board)
        used = set()                                   # segments changed in this pass: their nodes are read again in the next one
        merged = 0
        for (net, lay, x, y), ends in sorted(nodes.items(), key=lambda kv: kv[0]):
            if len(ends) != 2 or ends[0][0] == ends[1][0]:
                continue
            (i, ei), (j, ej) = ends
            if i in used or j in used:
                continue
            ti, tj = segs[i][0], segs[j][0]
            if ti.GetWidth() != tj.GetWidth() or touch.at(net, lay, x, y):
                continue
            far_i = segs[i][4] if ei == "a" else segs[i][3]
            far_j = segs[j][4] if ej == "a" else segs[j][3]
            u, v = (far_i[0] - x, far_i[1] - y), (far_j[0] - x, far_j[1] - y)
            nu, nv = math.hypot(*u), math.hypot(*v)
            if nu == 0 or nv == 0:
                continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (nu * nv)))))
            if ang <= min_deg:
                continue
            if ei == "a":                              # keep segment i, move its end at the node to the far end of j
                ti.SetStart(pcbnew.VECTOR2I(*far_j))
            else:
                ti.SetEnd(pcbnew.VECTOR2I(*far_j))
            board.Remove(tj)
            _REMOVED.append(tj)                        # a removed item stays referenced (the Python wrapper would free it twice)
            used.update((i, j))
            merged += 1
        removed += merged
        if not merged:
            return removed


NECK_MM = 0.6                 # mm: a narrower piece this short at a pad is a neck, which RQ-01 allows (thresholds.neck_max_mm of scripts/hwq)


def _widening_blocked(board_items, pads, track, net, lid, width_nm, clear):
    """True when `track` at `width_nm` comes closer than `clear` to copper of another net on layer `lid` (tracks, vias, pads)."""
    shape = pcbnew.SHAPE_SEGMENT(track.GetStart(), track.GetEnd(), width_nm)
    for it in board_items:
        if it is track or it.GetNetname() == net or not it.IsOnLayer(lid):
            continue
        if shape.Collide(item_shape(it, lid), clear):
            return True
    return any(p.GetNetname() != net and p.IsOnLayer(lid) and shape.Collide(p.GetEffectiveShape(lid), clear) for p in pads)


def smooth_width_steps(board):
    """Plan 22 S3 item 4 (RQ-01): a width changes only at a pad, a via or a branch. Segments of one net and layer that meet in
    plain two-segment nodes form a chain; every chain gets one width: the widest for a net with a current-based width
    (`pcb_rules.NET_WIDTH`, the current needs it), the narrowest for the others (the clearance was routed for it). A neck of a
    narrow segment at a pad is not a chain member (the pad node ends the chain).
    Plan 22 S5 (owner choice of 2026-12-11, width smoothing per chain): a chain is widened only when every piece that would get wider
    keeps the clearance to the copper of other nets. A piece that cannot be widened may stay narrow when it is a neck (at most
    `NECK_MM` long, one end on a pad of its net); else the chain stays as it is. One chain that does not fit no longer stops the others
    (the whole board used to be rejected by the DRC comparison of `tidy_tracks`). Returns the number of segments changed."""
    segs, nodes = _run_nodes(board)
    touch = _Touch(board)
    items = [t for t in board.GetTracks()]
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    clear = mm_to_nm(R.CLEARANCE + CLEAR_MARGIN)
    parent = {k: k for k in segs}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for (net, lay, x, y), ends in nodes.items():
        if len(ends) == 2 and ends[0][0] != ends[1][0] and not touch.at(net, lay, x, y):
            parent[find(ends[0][0])] = find(ends[1][0])
    chains = {}
    for k in segs:
        chains.setdefault(find(k), []).append(k)

    def is_neck(k):
        t, net, lay, a, b = segs[k]
        length = math.hypot(mmf(b[0] - a[0]), mmf(b[1] - a[1]))
        return length <= NECK_MM + 1e-6 and any(touch.pad_at(net, lay, *e) for e in (a, b))

    changed = 0
    for members in chains.values():
        widths = {segs[k][0].GetWidth() for k in members}
        if len(widths) < 2:
            continue
        net = segs[members[0]][1]
        if net not in R.NET_WIDTH:
            w = min(widths)
            for k in members:
                if segs[k][0].GetWidth() != w:
                    segs[k][0].SetWidth(w)
                    changed += 1
            continue
        w = max(widths)
        todo = [k for k in members if segs[k][0].GetWidth() != w]
        stuck = [k for k in todo if _widening_blocked(items, pads, segs[k][0], net, segs[k][0].GetLayer(), w, clear)]
        if any(not is_neck(k) for k in stuck):
            continue                                   # the chain stays as it is
        for k in todo:
            if k not in stuck:
                segs[k][0].SetWidth(w)
                changed += 1
    return changed


# ---- off-grid pieces and the USB pair after the clean-up (plan 22 S5, owner option 2 of 2026-12-10)
OFFGRID_MIN = 0.3             # mm: RQ-02 allows an off-grid piece up to this length (a pad jog)
OFFGRID_MAX = 1.5             # mm: a longer piece is left alone (a real detour, not a pad exit)
ANGLE_TOL = 0.5               # degrees, thresholds.angle_tol_deg of scripts/hwq (RQ-02, RQ-03)
CLEAR_MARGIN = 0.01           # mm added to the clearance when a new piece is tested against the copper around it


def _off_grid(a, b):
    """Degrees by which the line a to b is off the nearest multiple of 45 degrees."""
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 45.0
    return min(ang, 45.0 - ang)


def _interior(p, node, q):
    """Interior angle in degrees at `node` between the lines to p and q (180: straight on)."""
    u, v = (p[0] - node[0], p[1] - node[1]), (q[0] - node[0], q[1] - node[1])
    nu, nv = math.hypot(*u), math.hypot(*v)
    if nu == 0 or nv == 0:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (nu * nv)))))


def octilinear_jogs(board):
    """Plan 22 S5 (RQ-02): a track piece of one net that is longer than `OFFGRID_MIN` and at most `OFFGRID_MAX` and off the 45 degree
    grid (the router leaves such pieces where it leaves an LED pad) becomes two pieces on the grid, one diagonal and one axis-parallel
    (`pcb_rules.octilinear`, both orders tried). The ends stay where they are, so no connection changes. A candidate is used only when
    the new pieces keep the clearance to every copper item of another net on the layer, and no corner at an end gets sharper than
    90 degrees or than it was. The pair nets are left alone (their length is matched). Returns the number of pieces replaced."""
    segs, nodes = _run_nodes(board)
    items = [t for t in board.GetTracks()]
    pads = [(p, f) for f in board.GetFootprints() for p in f.Pads()]
    clear = mm_to_nm(R.CLEARANCE + CLEAR_MARGIN)
    done = 0
    added = []                       # (net name, layer id, SHAPE) of the pieces made in this call
    for k in sorted(segs):
        t, net, lay, a, b = segs[k]
        if net in R.USB_PAIR:
            continue
        pa, pb = (mmf(a[0]), mmf(a[1])), (mmf(b[0]), mmf(b[1]))
        length = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        if not (OFFGRID_MIN + 1e-6 < length <= OFFGRID_MAX) or _off_grid(pa, pb) <= ANGLE_TOL:
            continue
        lid = t.GetLayer()
        others = {0: [], 1: []}      # the segments that meet this piece at its end a (0) and its end b (1)
        for which, pt in ((0, a), (1, b)):
            for kk, _end in nodes.get((net, lay, pt[0], pt[1]), ()):
                if kk != k:
                    q = segs[kk]
                    far = q[4] if (q[3] == pt) else q[3]
                    others[which].append((mmf(far[0]), mmf(far[1])))
        for bend_first in (True, False):
            path = R.octilinear(pa, pb, bend_first)
            if len(path) != 3:
                continue
            ok = True
            for which, node, new_far, old_far in ((0, pa, path[1], pb), (1, pb, path[1], pa)):
                for far in others[which]:
                    old = _interior(far, node, old_far)
                    new = _interior(far, node, new_far)
                    if new < min(90.0, old) - ANGLE_TOL:
                        ok = False
            if not ok:
                continue
            width = t.GetWidth()
            new_shapes = [pcbnew.SHAPE_SEGMENT(pcbnew.VECTOR2I(mm_to_nm(p[0]), mm_to_nm(p[1])),
                                               pcbnew.VECTOR2I(mm_to_nm(q[0]), mm_to_nm(q[1])), width)
                          for p, q in zip(path, path[1:])]
            blocked = False
            for it in items:
                if it is t or it.GetNetname() == net or not it.IsOnLayer(lid):
                    continue
                if any(s.Collide(item_shape(it, lid), clear) for s in new_shapes):
                    blocked = True
                    break
            if not blocked:
                for p, f in pads:
                    if p.GetNetname() != net and p.IsOnLayer(lid) and any(s.Collide(p.GetEffectiveShape(lid), clear) for s in new_shapes):
                        blocked = True
                        break
            if not blocked:
                blocked = any(n != net and l == lid and any(s.Collide(sh, clear) for s in new_shapes) for n, l, sh in added)
            if blocked:
                continue
            c = path[1]
            t.SetEnd(pcbnew.VECTOR2I(mm_to_nm(c[0]), mm_to_nm(c[1])))
            second = pcbnew.PCB_TRACK(board)
            second.SetStart(pcbnew.VECTOR2I(mm_to_nm(c[0]), mm_to_nm(c[1])))
            second.SetEnd(pcbnew.VECTOR2I(b[0], b[1]))
            second.SetWidth(width)
            second.SetLayer(lid)
            second.SetNet(t.GetNet())
            second.SetUuid(P.det_uuid("octilinear:%s:%s:%.4f:%.4f" % (net, lay, c[0], c[1])))
            board.Add(second)
            added.extend((net, lid, s) for s in new_shapes)
            done += 1
            break
    return done


def mm_to_nm(v):
    return int(round(v * 1e6))


def item_shape(it, lid):
    """Copper shape of a track or via on layer `lid` (a via from its width on that layer: `PCB_VIA.GetEffectiveShape` asks the width
    without a layer and KiCad prints a warning for each call)."""
    if it.GetClass() == "PCB_VIA":
        return pcbnew.SHAPE_SEGMENT(it.GetPosition(), it.GetPosition(), it.GetWidth(lid))     # a segment of no length: a disc
    return it.GetEffectiveShape()


def octilinear_step(folder, cur, aux, drc):
    """The step `octilinear_jogs` as a clean-up part (board `fixo`), kept only when the findings did not rise and no connection was
    lost (the rule of `tidy_tracks`). Returns the stem of the board to use."""
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    js = "%s/drc_%s.json" % (folder, cur)
    board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
    if octilinear_jogs(board) == 0:
        return cur
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard("%s/fixo.kicad_pcb" % folder, board)
    P.normalise_uuids("%s/fixo.kicad_pcb" % folder)
    aux("fixo")
    drc("%s/fixo.kicad_pcb" % folder, "%s/drc_fixo.json" % folder)
    ok = (count("%s/drc_fixo.json" % folder, kinds) <= count(js, kinds)
          and count("%s/drc_fixo.json" % folder, ("unconnected_items",)) <= count(js, ("unconnected_items",)))
    return "fixo" if ok else cur


TINY_MM = 0.1                 # mm: a piece shorter than this at a corner is a stub or a jog, not a route
ZERO_MM = 0.0005              # mm: a piece shorter than this has no length (a longer one can still be the bridge from a track end to a via centre)
FOLD_DEG = 1.0                # degrees: two pieces that leave a node this close to one direction run over each other (a fold-back)


def tidy_corners(board, moves=True):
    """Plan 22 S5 (RQ-03, owner choice of 2026-12-10): corners that the router and the clean-up leave at a node with exactly two pieces
    of one net and layer. (1) A piece shorter than `ZERO_MM` is removed, unless a via is nearby (the router leaves pieces of 0.1 micrometre that centre a
    track end on a via; without them the DRC reports `track_not_centered_on_via`). (2) A fold-back (the two pieces leave the node in one
    direction, interior angle below `FOLD_DEG`): the longer piece starts where the shorter one ends, so no copper lies twice. (3) An
    acute corner with a piece under `TINY_MM`: a dead-end stub is removed; when the far end of the tiny piece meets one other
    piece, the tiny piece is removed and that piece starts at the node. A node keeps its pad or via contact (the node itself does not
    move). The pair nets are left alone. `moves` False leaves out the move of a piece's end (the third kind of change with a
    continuation). Returns the number of changes."""
    changed = 0
    pieces = [x for x in board.GetTracks() if x.GetClass() == "PCB_TRACK"]
    touch = _Touch(board)
    vias = {}
    for x in board.GetTracks():
        if x.GetClass() == "PCB_VIA":
            vias.setdefault(x.GetNetname(), []).append(x.GetPosition())

    def near_via(net, pt):
        return any(math.hypot(mmf(v.x) - pt[0], mmf(v.y) - pt[1]) < 0.06 for v in vias.get(net, ()))

    def key(net, lay, p):
        return (net, lay, round(p.x / 1000.0), round(p.y / 1000.0))      # 1 um, as scripts/hwq groups ends

    def build():
        ends = {}
        for k, s in enumerate(pieces):
            if s is None:
                continue
            lay = s.GetLayer()
            ends.setdefault(key(s.GetNetname(), lay, s.GetStart()), []).append((k, "a"))
            ends.setdefault(key(s.GetNetname(), lay, s.GetEnd()), []).append((k, "b"))
        return ends

    def drop(k):
        _KEEP.append(pieces[k])
        board.Remove(pieces[k])
        pieces[k] = None

    for k, s in enumerate(pieces):
        if (s is not None and math.hypot(mmf(s.GetEnd().x - s.GetStart().x), mmf(s.GetEnd().y - s.GetStart().y)) < ZERO_MM
                and not near_via(s.GetNetname(), (mmf(s.GetStart().x), mmf(s.GetStart().y)))):
            drop(k)
            changed += 1
    for _round in range(6):
        again = False
        dirty = set()                       # pieces changed in this round: the node table is stale for them
        ends = build()
        for nk, es in ends.items():
            if len(es) != 2 or es[0][0] == es[1][0] or nk[0] in R.USB_PAIR:      # the pair keeps its matched length
                continue
            (k1, e1), (k2, e2) = es
            s1, s2 = pieces[k1], pieces[k2]
            if s1 is None or s2 is None or k1 in dirty or k2 in dirty:
                continue
            node = (mmf(s1.GetStart().x), mmf(s1.GetStart().y)) if e1 == "a" else (mmf(s1.GetEnd().x), mmf(s1.GetEnd().y))
            far1 = (mmf(s1.GetEnd().x), mmf(s1.GetEnd().y)) if e1 == "a" else (mmf(s1.GetStart().x), mmf(s1.GetStart().y))
            far2 = (mmf(s2.GetEnd().x), mmf(s2.GetEnd().y)) if e2 == "a" else (mmf(s2.GetStart().x), mmf(s2.GetStart().y))
            l1, l2 = math.dist(node, far1), math.dist(node, far2)
            corner = _interior(far1, node, far2)
            if corner >= 90.0 - ANGLE_TOL:
                continue
            if any(near_via(nk[0], pt) for pt in (node, far1, far2)):
                continue                                          # a via nearby: its centre and the track ends are not touched
            if corner < FOLD_DEG and min(l1, l2) > 0.0:
                # fold-back: the longer piece now starts at the far end of the shorter one; a piece of the same length is a copy
                (long_k, long_e, short_k, short_far) = (k1, e1, k2, far2) if l1 >= l2 else (k2, e2, k1, far1)
                if abs(l1 - l2) < 0.002:
                    drop(long_k)
                else:
                    pt = pcbnew.VECTOR2I(mm_to_nm(short_far[0]), mm_to_nm(short_far[1]))
                    (pieces[long_k].SetStart if long_e == "a" else pieces[long_k].SetEnd)(pt)
                dirty.update((k1, k2))
                changed += 1
                again = True
            elif min(l1, l2) < TINY_MM:
                tk, tfar, other = (k1, far1, k2) if l1 <= l2 else (k2, far2, k1)
                tiny = pieces[tk]
                tkey = key(tiny.GetNetname(), tiny.GetLayer(), pcbnew.VECTOR2I(mm_to_nm(tfar[0]), mm_to_nm(tfar[1])))
                rest = [e for e in ends.get(tkey, []) if e[0] != tk]
                if not rest and touch.at(tiny.GetNetname(), board.GetLayerName(tiny.GetLayer()), mm_to_nm(tfar[0]), mm_to_nm(tfar[1])):
                    continue                                      # it ends in a via or a pad: it is the way to it, not a stub
                if not rest:                                      # a dead-end stub
                    drop(tk)
                    dirty.update((k1, k2))
                    changed += 1
                    again = True
                elif moves and len(rest) == 1 and rest[0][0] != other and rest[0][0] not in dirty:
                    j, je = rest[0]
                    so, e_other = (s1, e1) if other == k1 else (s2, e2)        # the end of the kept piece is the node, to the nanometre
                    oe = so.GetStart() if e_other == "a" else so.GetEnd()
                    pt = pcbnew.VECTOR2I(oe.x, oe.y)
                    for v in vias.get(tiny.GetNetname(), ()):          # a via at the node: its centre, exactly
                        if math.hypot(mmf(v.x - pt.x), mmf(v.y - pt.y)) < 0.01:
                            pt = pcbnew.VECTOR2I(v.x, v.y)
                    (pieces[j].SetStart if je == "a" else pieces[j].SetEnd)(pt)
                    drop(tk)
                    dirty.update((k1, k2, j))
                    changed += 1
                    again = True
        if not again:
            break
    return changed


def corner_step(folder, cur, aux, drc):
    """The step `tidy_corners` as a clean-up part (board `fixc`), kept under the rule of `tidy_tracks`. When the full step costs a
    finding, the step without the moves of piece ends is tried (board `fixc` again). Returns the stem to use."""
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    js = "%s/drc_%s.json" % (folder, cur)
    for moves in (True, False):
        board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
        if tidy_corners(board, moves) == 0:
            return cur
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard("%s/fixc.kicad_pcb" % folder, board)
        P.normalise_uuids("%s/fixc.kicad_pcb" % folder)
        aux("fixc")
        drc("%s/fixc.kicad_pcb" % folder, "%s/drc_fixc.json" % folder)
        if (count("%s/drc_fixc.json" % folder, kinds) <= count(js, kinds)
                and count("%s/drc_fixc.json" % folder, ("unconnected_items",)) <= count(js, ("unconnected_items",))):
            return "fixc"
    return cur


def usb_pair_again(folder, cur, aux, drc):
    """Plan 22 S5 (RQ-06): the clean-up rounds rip up and re-route any run at a clearance finding, the USB pair included, and
    the pair then differs in length and via count (`run_pcb.sh` made the pair before the router, not after the rounds). When the
    pair of the board `cur` no longer meets the three RQ-06 limits (`pcb_usb_pair.check`), its tracks and vias are taken off and
    `pcb_usb_pair.build` lays it again between the copper that is there (board `fixu`). Kept only when the findings did not rise
    and no connection was lost. Returns the stem of the board to use."""
    import pcb_usb_pair as U  # noqa: PLC0415  (it imports this module)
    kinds = ("unconnected_items", "track_dangling", "via_dangling") + RIPUP_KINDS
    js = "%s/drc_%s.json" % (folder, cur)
    board = pcbnew.LoadBoard("%s/%s.kicad_pcb" % (folder, cur))
    try:
        if not U.check(board):
            return cur
    except (KeyError, ValueError):
        return cur
    gone = [t for t in board.GetTracks() if t.GetNetname() in R.USB_PAIR]
    for t in gone:
        board.Remove(t)
    _KEEP.extend(gone)
    bare = "%s/fixu_bare.kicad_pcb" % folder
    pcbnew.SaveBoard(bare, board)
    try:
        U.build(bare, "%s/fixu.kicad_pcb" % folder)
    except U.PairError:
        return cur
    board = pcbnew.LoadBoard("%s/fixu.kicad_pcb" % folder)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard("%s/fixu.kicad_pcb" % folder, board)
    P.normalise_uuids("%s/fixu.kicad_pcb" % folder)
    aux("fixu")
    drc("%s/fixu.kicad_pcb" % folder, "%s/drc_fixu.json" % folder)
    ok = (count("%s/drc_fixu.json" % folder, kinds) <= count(js, kinds)
          and count("%s/drc_fixu.json" % folder, ("unconnected_items",)) <= count(js, ("unconnected_items",)))
    return "fixu" if ok else cur


def pair_refs(v):
    """References of the pads among the two items of a DRC `unconnected_items` entry."""
    return {k[1] for k in (parse_item(i["description"]) for i in v["items"]) if k and k[0] == "pad"}


def width_for(net, refs):
    """Width of a clean-up track: the branch width on the split main-path nets (their main path is routed and locked in
    stage 1); for the other supply nets the current-based width (NET_WIDTH; batch p1b7: +5V re-routed at 0.15 mm carried
    the TPS2553 output), except a +5V piece whose pads (`refs`) are all LED ring cell parts, which keeps the ring stub width
    (pcb_ring.STUB: the In2 plane carries the ring current); else the net's own width or the default."""
    if net in R.MAIN_PATH_NETS:
        return R.BRANCH_WIDTH
    if net in R.NET_WIDTH:
        if net == "+5V" and refs:
            import pcb_ring  # noqa: PLC0415
            ring = {r for d, c in pcb_ring.cells() for r in (d, c)}
            if set(refs) <= ring:
                return pcb_ring.STUB
        return R.NET_WIDTH[net]
    return R.NET_TRACK.get(net, R.TRACK)


def main(src, drc, dst):
    board = pcbnew.LoadBoard(src)
    rep = json.load(open(drc, encoding="utf-8"))
    fx = Fixer(board)
    done, failed = [], []
    for v in rep["unconnected_items"]:
        if len(v["items"]) != 2:
            continue
        a, b = (fx.locate(i, None) for i in v["items"])
        if a is None or b is None or a[2] != b[2] or a[2] not in fx.nets:
            nets_of = [k[3] if k[0] == "pad" else k[1] for k in (parse_item(i["description"]) for i in v["items"]) if k]
            failed.append([nets_of[0] if nets_of else ""] + [i["description"][:60] for i in v["items"]])
            continue
        net = a[2]
        if a[1] is None or b[1] is None:                   # a via end takes the layer of the other end
            a = (a[0], a[1] or b[1] or "F.Cu", a[2])
            b = (b[0], b[1] or a[1], b[2])
        w = width_for(net, pair_refs(v))
        path = fx.route(net, a[0], a[1], b[0], b[1], w)
        if path is None:                                   # second try: wider window, same clearance margin
            path = fx.route(net, a[0], a[1], b[0], b[1], w, window=2 * WINDOW)
        if path is None:
            failed.append([net] + [i["description"][:50] for i in v["items"]])
            continue
        fx.commit(net, path, a[0], b[0], w)
        done.append(net)
    rerouted = []
    if failed:                                             # rip up and reroute the small nets that still fail
        nets = sorted({f[0] for f in failed if f[0] in fx.nets and f[0] not in R.PLANE_NETS})
        for net in nets:                                   # a net, then the nets that block it; all or nothing
            pcbnew.SaveBoard(dst, board)
            for group in ([net], [net] + blockers(board, net, [f for f in failed if f[0] == net], fx)):
                ok, bad = reroute_nets(board, group)
                if not bad:
                    rerouted.append(net)
                    break
                board = pcbnew.LoadBoard(dst)
        failed = [f for f in failed if f[0] not in rerouted]
    stubs = prune_stubs(board)
    import pcb_stitch
    stubs += pcb_stitch.remove_dangling_vias(board, rep)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    P.normalise_uuids(dst)
    out = {"pairs": len(rep["unconnected_items"]), "routed": len(done), "rerouted_nets": rerouted, "failed": failed,
           "added": len(fx.added), "stubs_removed": stubs}
    print(json.dumps(out, sort_keys=True))
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "auto":
        auto(sys.argv[2])
        sys.exit(0)
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    if sys.argv[1] == "ripup":
        ripup_clearance(sys.argv[2], sys.argv[3], sys.argv[4])
        sys.exit(0)
    res = main(sys.argv[1], sys.argv[2], sys.argv[3])
    sys.exit(1 if res["failed"] else 0)
