# SPDX-License-Identifier: Apache-2.0
"""Hand-route kit (plan 22 S5): exact clearance checks and 45 degree candidate paths for pcbnew boards.

The kit does what a person does at the screen: pick a path, look whether it keeps its distance, take the next one.
Nothing is searched on a grid. Every candidate is a list of points whose legs run in the eight 45 degree directions,
at most three legs, every turn at most 90 degrees (interior angle >= 90, the gate's RQ-03), no leg shorter than MIN_LEG.
"""
from __future__ import annotations

import math

import pcbnew

import pcb_rules as R

CL = R.CLEARANCE + 0.01          # gate clearance plus a rounding margin (the ring cells use the wider margin, see ring_cells.RING_CL)
CL_PREF = 0.21                   # preferred gap of a track to other copper (owner review 2026-12-11: gaps at the 0.15 mm floor feel risky); used where it costs little
PREF_SLACK = 1.10                # a path with the preferred gap may be this much longer (plus PREF_ADD mm) than the shortest one that only keeps CL
PREF_ADD = 0.3
MIN_LEG = 0.25                   # no leg shorter than this (RQ-02 exempts legs below 0.3 mm, but short stubs are ugly)
S2 = math.sqrt(0.5)
DIRS = [(1, 0), (S2, S2), (0, 1), (-S2, S2), (-1, 0), (-S2, -S2), (0, -1), (S2, -S2)]


def r4(p):
    """Round a point to 0.1 um, the grid of the router session: a track end and the via it meets must be the same point after the session round trip."""
    return (round(p[0], 4), round(p[1], 4))


def mm(v):
    return pcbnew.FromMM(v)


def pt_seg(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _ccw(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def seg_cross(a, b, c, d):
    return _ccw(a, c, d) * _ccw(b, c, d) < 0 and _ccw(a, b, c) * _ccw(a, b, d) < 0


def seg_seg(a, b, c, d):
    if seg_cross(a, b, c, d):
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def inside(p, poly):
    s = [(poly[i][0] - p[0]) * (poly[(i + 1) % len(poly)][1] - p[1]) - (poly[(i + 1) % len(poly)][0] - p[0]) * (poly[i][1] - p[1]) for i in range(len(poly))]
    return all(v >= 0 for v in s) or all(v <= 0 for v in s)


def seg_poly(a, b, poly):
    if inside(a, poly) or inside(b, poly):
        return 0.0
    return min(seg_seg(a, b, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))


class Model:
    """Copper of the board as exact shapes: pad polygons, tracks, vias. `add_*` also writes into the pcbnew board."""

    def __init__(self, board):
        self.board = board
        self._boxes = {}
        self.pads = []     # (net, poly, ref, num, layers)
        self.tracks = []   # (net, layer, a, b, w)
        self.vias = []     # (net, (x, y), d, drill)
        self.keepouts = []  # polygons that no track or via may touch (rule areas)
        self.via_keepouts = []  # polygons that no via may touch (rule areas named usb_novia*: the GND patch under the USB pair, plan 24)
        for z in board.Zones():
            if z.GetIsRuleArea() and z.GetZoneName().startswith("usb_novia") and z.Outline().OutlineCount():
                for i in range(z.Outline().OutlineCount()):
                    ch = z.Outline().COutline(i)
                    self.via_keepouts.append([(pcbnew.ToMM(ch.CPoint(k).x), pcbnew.ToMM(ch.CPoint(k).y)) for k in range(ch.PointCount())])
        self.holes = []          # ((x, y), drill diameter) of the drilled pads: a via keeps the hole-to-hole distance to them
        self.courtyards_b = []   # (ref, (x0, y0, x1, y1)) of the courtyards of the bottom-side parts other than test points
        for fp in board.GetFootprints():
            if fp.GetLayer() == pcbnew.B_Cu and not fp.GetReference().startswith("TP"):
                bb = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
                if bb.GetWidth() > 0:
                    self.courtyards_b.append((fp.GetReference(), tuple(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))))
            for p in fp.Pads():
                if p.GetDrillSize().x > 0:
                    c = p.GetPosition()
                    self.holes.append(((pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)), pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y))))
                self.pads.append((p.GetNetname(), self._poly(p), fp.GetReference(), p.GetNumber(), {board.GetLayerName(l) for l in p.GetLayerSet().Seq()}))
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                c = t.GetPosition()
                self.vias.append((t.GetNetname(), (pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), pcbnew.ToMM(t.GetDrill())))
            else:
                a, b = t.GetStart(), t.GetEnd()
                self.tracks.append((t.GetNetname(), board.GetLayerName(t.GetLayer()), (pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)), (pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)), pcbnew.ToMM(t.GetWidth())))
        self.added = []

    @staticmethod
    def _poly(p):
        c = p.GetPosition()
        cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
        s = p.GetSize()
        hw, hh = pcbnew.ToMM(s.x) / 2, pcbnew.ToMM(s.y) / 2
        a = math.radians(p.GetOrientation().AsDegrees())
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
            pts.append((cx + dx * ca + dy * sa, cy - dx * sa + dy * ca))   # KiCad y runs down; orientation is counter-clockwise on screen
        return pts

    def pad(self, ref, num):
        for net, poly, r, n, lay in self.pads:
            if r == ref and n == num:
                x = sum(p[0] for p in poly) / 4
                y = sum(p[1] for p in poly) / 4
                return net, (x, y), poly
        raise KeyError((ref, num))

    # ------------------------------------------------------------------ checks
    def _pad_box(self, poly):
        """Bounding box of a pad polygon, kept per polygon object."""
        box = self._boxes.get(id(poly))
        if box is None:
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            box = self._boxes[id(poly)] = (min(xs), min(ys), max(xs), max(ys), poly)     # the polygon stays referenced, so its id stays its own
        return box

    def track_gap(self, net, layer, a, b, w, ignore_own=True, stop=None):
        """Smallest copper-to-copper distance of a candidate track to other-net copper (own net's copper is skipped).
        Copper farther than FAR from the segment is not looked at (the result is then capped at FAR). With `stop` the search ends at
        the first copper nearer than `stop`: the result is then below `stop`, but not always the smallest distance."""
        FAR = 1.0
        x0, x1 = min(a[0], b[0]) - FAR, max(a[0], b[0]) + FAR
        y0, y1 = min(a[1], b[1]) - FAR, max(a[1], b[1]) + FAR
        g = FAR
        half = w / 2
        limit = -math.inf if stop is None else stop
        for n, ly, c, d, ww in self.tracks:
            if ly == layer and not (n == net and ignore_own):
                if (c[0] < x0 and d[0] < x0) or (c[0] > x1 and d[0] > x1) or (c[1] < y0 and d[1] < y0) or (c[1] > y1 and d[1] > y1):
                    continue
                g = min(g, seg_seg(a, b, c, d) - half - ww / 2)
                if g < limit:
                    return g
        for n, c, dia, drill in self.vias:
            if x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and not (n == net and ignore_own):
                g = min(g, pt_seg(c, a, b) - half - dia / 2)
                if g < limit:
                    return g
        for n, poly, ref, num, lay in self.pads:
            if n == net and ignore_own:
                continue
            bx = self._pad_box(poly)
            if bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1:
                continue
            if layer in lay or "*.Cu" in lay:
                g = min(g, seg_poly(a, b, poly) - half)
                if g < limit:
                    return g
        for poly in self.keepouts:
            g = min(g, seg_poly(a, b, poly) - half)
        return g

    def path_gap(self, net, layer, pts, w, stop=None):
        """Smallest gap over the segments of a path; `stop` as in `track_gap`."""
        g = math.inf
        for i in range(len(pts) - 1):
            g = min(g, self.track_gap(net, layer, pts[i], pts[i + 1], w, stop=stop))
            if stop is not None and g < stop:
                break
        return g

    def via_gap(self, net, c, dia=R.VIA_DIA, drill=R.VIA_DRILL):
        """Smallest gap of a via to other copper (pads of its own net count too: no via inside a pad); -1 when a drilled hole
        is closer than the hole-to-hole limit to another via."""
        g = 1e9
        for n, poly, ref, num, lay in self.pads:
            g = min(g, seg_poly(c, c, poly) - dia / 2)
        for n, ly, a, b, ww in self.tracks:
            if n != net:
                g = min(g, pt_seg(c, a, b) - dia / 2 - ww / 2)
        for c2, d2 in self.holes:
            if math.hypot(c[0] - c2[0], c[1] - c2[1]) - drill / 2 - d2 / 2 < R.HOLE_TO_HOLE:
                return -1.0
        for n, c2, d2, dr2 in self.vias:
            dist = math.hypot(c[0] - c2[0], c[1] - c2[1])
            if dist - drill / 2 - dr2 / 2 < R.HOLE_TO_HOLE:
                return -1.0
            if n != net:
                g = min(g, dist - dia / 2 - d2 / 2)
        for poly in self.keepouts + (self.via_keepouts if net != "GND" else []):      # GND vias are welcome in the patch (they are its return vias)
            g = min(g, seg_poly(c, c, poly) - dia / 2)
        return g

    # ------------------------------------------------------------------ writing
    def add_track(self, net, layer, pts, w):
        pts = [r4(p) for p in pts]
        ni = self.board.FindNet(net)
        for i in range(len(pts) - 1):
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1])))
            t.SetEnd(pcbnew.VECTOR2I(mm(pts[i + 1][0]), mm(pts[i + 1][1])))
            t.SetWidth(mm(w))
            t.SetLayer(self.board.GetLayerID(layer))
            t.SetNet(ni)
            self.board.Add(t)
            self.tracks.append((net, layer, pts[i], pts[i + 1], w))
            self.added.append(("track", net, layer, pts[i], pts[i + 1], w))

    def add_via(self, net, c):
        c = r4(c)
        ni = self.board.FindNet(net)
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(pcbnew.PADSTACK.ALL_LAYERS, mm(R.VIA_DIA)) if hasattr(pcbnew, "PADSTACK") else v.SetWidth(mm(R.VIA_DIA))
        v.SetDrill(mm(R.VIA_DRILL))
        v.SetNet(ni)
        self.board.Add(v)
        self.vias.append((net, c, R.VIA_DIA, R.VIA_DRILL))
        self.added.append(("via", net, c))


# ---------------------------------------------------------------------- candidate paths
def _solve(a, b, d1, d2):
    """l1, l2 with a + l1*d1 + l2*d2 = b, or None."""
    det = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(det) < 1e-9:
        return None
    dx, dy = b[0] - a[0], b[1] - a[1]
    return (dx * d2[1] - dy * d2[0]) / det, (d1[0] * dy - d1[1] * dx) / det


def octi_paths(a, b, legs, three_leg_step=0.2, three_leg_max=2.0, jogs=False):
    """Candidate point lists from a to b with exactly `legs` legs (1, 2 or 3), every turn <= 90 degrees."""
    out = []
    dx, dy = b[0] - a[0], b[1] - a[1]
    if math.hypot(dx, dy) < 1e-9:
        return out
    if legs == 1:
        for d in DIRS:
            if abs(dx * d[1] - dy * d[0]) < 1e-6 and dx * d[0] + dy * d[1] > 0:
                out.append([a, b])
    elif legs == 2:
        for d1 in DIRS:
            for d2 in DIRS:
                if d1 == d2 or d1[0] * d2[0] + d1[1] * d2[1] < -1e-9:
                    continue
                s = _solve(a, b, d1, d2)
                if s and s[0] >= MIN_LEG and s[1] >= MIN_LEG:
                    out.append([a, (a[0] + s[0] * d1[0], a[1] + s[0] * d1[1]), b])
    elif legs == 4:
        # smooth only (every turn 45 degrees): the shapes of a detour round a pad and back to the line
        def turn(d):
            k = DIRS.index(d)
            return DIRS[(k + 1) % 8], DIRS[(k - 1) % 8]
        n = int(min(three_leg_max, 3.0) / 0.25)
        for d1 in DIRS:
            for d2 in turn(d1):
                for d3 in turn(d2):
                    for d4 in turn(d3):
                        if abs(d1[0] * d4[1] - d1[1] * d4[0]) < 1e-9:
                            continue
                        for i2 in range(1, n + 1):
                            l2 = i2 * 0.25
                            for i3 in range(1, n + 1):
                                l3 = i3 * 0.25
                                tgt = (b[0] - l2 * d2[0] - l3 * d3[0], b[1] - l2 * d2[1] - l3 * d3[1])
                                s2 = _solve(a, tgt, d1, d4)
                                if s2 and s2[0] >= MIN_LEG and s2[1] >= MIN_LEG:
                                    p1 = (a[0] + s2[0] * d1[0], a[1] + s2[0] * d1[1])
                                    p2 = (p1[0] + l2 * d2[0], p1[1] + l2 * d2[1])
                                    out.append([a, p1, p2, (p2[0] + l3 * d3[0], p2[1] + l3 * d3[1]), b])
    elif legs == 3 and jogs:
        # S-curves: two parallel legs joined by one diagonal (a lane change), the long run split at several places
        for i1, d1 in enumerate(DIRS):
            for d2 in (DIRS[(i1 + 1) % 8], DIRS[(i1 - 1) % 8]):
                perp = d1[0] * d2[1] - d1[1] * d2[0]
                if abs(perp) < 1e-9:
                    continue
                h = dx * d1[1] - dy * d1[0]                  # offset of b from the line of a along d1
                l2 = h / (d2[0] * d1[1] - d2[1] * d1[0])
                if l2 < MIN_LEG:
                    continue
                rem = dx * d1[0] + dy * d1[1] - l2 * (d2[0] * d1[0] + d2[1] * d1[1])
                if rem < 2 * MIN_LEG:
                    continue
                n = 14
                for k in range(1, n):
                    l1 = rem * k / n
                    if l1 < MIN_LEG or rem - l1 < MIN_LEG:
                        continue
                    p1 = (a[0] + l1 * d1[0], a[1] + l1 * d1[1])
                    p2 = (p1[0] + l2 * d2[0], p1[1] + l2 * d2[1])
                    out.append([a, p1, p2, b])
    else:
        steps = int(three_leg_max / three_leg_step)
        for d1 in DIRS:
            for d2 in DIRS:
                if d1 == d2 or d1[0] * d2[0] + d1[1] * d2[1] < -1e-9:
                    continue
                for d3 in DIRS:
                    if d3 == d2 or d2[0] * d3[0] + d2[1] * d3[1] < -1e-9 or d3 == d1:
                        continue
                    for k in range(1, steps + 1):
                        l2 = k * three_leg_step
                        if l2 < MIN_LEG:
                            continue
                        tgt = (b[0] - l2 * d2[0], b[1] - l2 * d2[1])
                        s = _solve(a, tgt, d1, d3)
                        if s and s[0] >= MIN_LEG and s[1] >= MIN_LEG:
                            p1 = (a[0] + s[0] * d1[0], a[1] + s[0] * d1[1])
                            out.append([a, p1, (p1[0] + l2 * d2[0], p1[1] + l2 * d2[1]), b])
    return out


DIRECT_DEG = 0.0                 # a short link may leave the 45 degree grid by up to this angle when it then becomes one straight track. 0 = off: RQ-02 of the quality gate allows an
                                 # off-grid segment only up to 0.3 mm (the owner's wish for straight links between rotated pads conflicts with it, 2026-12-11)
DIRECT_MAX = 3.0                 # mm; longer links stay on the grid


def direct_ok(a, b):
    """True when the straight link a-b is short and within DIRECT_DEG of a multiple of 45 degrees (owner review 2026-12-11: no jog for a few degrees)."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    if d < 1e-6 or d > DIRECT_MAX:
        return False
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 45.0
    return min(ang, 45.0 - ang) <= DIRECT_DEG


def length(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def best_path(model, net, layer, a, b, w, extra_gap=0.0, max_legs=4, reach=2.0, accept=None, jogs=False):
    """Best clear candidate between the points a and b: fewest legs, then shortest, then the widest gap; None when none keeps
    CL + extra_gap. Tiers are tried in order, so a 3-leg path is only built when no shorter one fits.
    A path that keeps the preferred gap CL_PREF wins over the shortest one when it is at most PREF_SLACK longer."""
    tight = _best_path(model, net, layer, a, b, w, CL + extra_gap, max_legs, reach, accept, jogs)
    if tight is None or tight[1] >= CL_PREF + extra_gap:
        return tight
    roomy = _best_path(model, net, layer, a, b, w, CL_PREF + extra_gap, max_legs, reach, accept, jogs, tiered=False)
    if roomy is not None and length(roomy[0]) <= length(tight[0]) * PREF_SLACK + PREF_ADD:
        return roomy
    return tight


def _best_path(model, net, layer, a, b, w, need, max_legs, reach, accept, jogs, tiered=True):
    """The best path keeping the gap `need`: tiered = the first leg count that has one, else the shortest over all leg counts."""
    best = None
    for legs in range(1, max_legs + 1):
        if tiered:
            best = None
        for pts in octi_paths(a, b, legs, three_leg_max=reach, jogs=jogs):
            if accept is not None and not accept(pts):
                continue
            g = model.path_gap(net, layer, pts, w, need)
            if g < need:
                continue
            key = (round(length(pts), 3), -round(g, 3))
            if best is None or key < best[0]:
                best = (key, pts, g)
        if tiered and best is not None:
            return best[1], best[2]
    return (best[1], best[2]) if best is not None else None


def pull_need(model, net, layer, old_pts, w):
    """Gap a replacement of the polyline old_pts must keep: CL_PREF, but never more than the old polyline had (and at least CL)."""
    return max(CL, min(CL_PREF, model.path_gap(net, layer, old_pts, w)))


def pull(model, net, layer, verts, w, slack=1.12):
    """String pulling: the polyline `verts` rebuilt with the fewest corners. From each vertex the farthest later vertex that a plainer
    candidate path (<= 3 legs, jogs allowed) can reach with the clearance is taken; turns of at most 90 degrees at the joints."""
    out = [verts[0]]
    i = 0
    n = len(verts)
    last = None
    while i < n - 1:
        best, jbest = None, i + 1
        for j in range(n - 1, i + 1, -1):
            old = sum(math.hypot(verts[k + 1][0] - verts[k][0], verts[k + 1][1] - verts[k][1]) for k in range(i, j))
            need = pull_need(model, net, layer, verts[i:j + 1], w)
            for legs in (1, 2, 3):
                cands = octi_paths(verts[i], verts[j], legs, three_leg_max=2.0, jogs=True)
                cands.sort(key=length)
                for c in cands:
                    if length(c) > old * slack + 0.3:
                        continue
                    d0 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
                    if last is not None and (last[0] * d0[0] + last[1] * d0[1]) < -1e-6 * math.hypot(*last) * math.hypot(*d0):
                        continue
                    if model.path_gap(net, layer, c, w) < need:
                        continue
                    best, jbest = c, j
                    break
                if best:
                    break
            if best:
                break
        if best is None:
            best, jbest = [verts[i], verts[i + 1]], i + 1
        out.extend(best[1:])
        last = (best[-1][0] - best[-2][0], best[-1][1] - best[-2][1])
        i = jbest
    return out
