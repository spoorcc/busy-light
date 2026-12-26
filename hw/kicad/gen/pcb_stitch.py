# SPDX-License-Identifier: Apache-2.0
"""Spike: add vias that connect pads of plane nets (GND, +5V) to the copper pours after the router has run.

Freerouting treats a net with a copper pour as a plane net and leaves it to the pour; it writes no vias for it,
so the pads stay unconnected in KiCad. This script reads the unconnected pads of the plane nets from the DRC report (and the copper islands of
the plane nets that hold a pad but no via, which the report may name by a track), and for each one places a via near the pad (checked against pads, tracks and vias of other nets, the board edge and
the antenna strip) with a short track from the pad to the via. No via touches an SMD pad of any net, its own pad
included (pcb_rules.via_hits_smd_pad; plan 08 section 4.3, HW-008): the module ground pads of U9 also get a via beside
the pad, not in it. Deterministic. Exploratory.

Usage: python3 pcb_stitch.py <in.kicad_pcb> <drc.json> <out.kicad_pcb> [nets, default: GND,+5V on four layers, GND on two] [--reuse-max=<mm>]
  --reuse-max  longest track from a pad to a via of its net that exists already (default 5.0 mm). run_pcb.sh PRESTITCH=1 runs
               the stitcher once before the router (fan-out first) with a short limit, so no long track crosses unrouted space.
"""
import json
import math
import re
import sys

import pcbnew

import mech_outline as MO
import pcb_full as P

import pcb_rules as R       # noqa: E402  (rule values: pcb_rules.py)
from pcb_rules import stitch_width   # noqa: E402

VIA_D, VIA_DRILL = R.VIA_DIA, R.VIA_DRILL
CLR = R.CLEARANCE + R.STITCH_MARGIN            # DRC clearance plus a margin
DIST = (0.8, 1.0, 1.25, 1.6, 2.0, 2.5, 3.2, 4.0, 5.0)
ANG = [i * 11.25 for i in range(32)]
ANG_AXIS = [i * 45.0 for i in range(8)]           # directions of the first leg of a dogleg (RQ-02)
DOG_FIRST = (0.5, 0.7, 1.0, 1.4)                 # first leg of a one-corner escape (dogleg), mm
DOG_SECOND_MAX = 2.5                             # longest second leg, mm
SES_GRID_MM = 0.0001                             # KiCad's Specctra export writes (resolution um 10): new stitch vias sit
                                                 # on this grid, so a router track ends exactly on their centre (batch p1b6)


def snap(v):
    """A coordinate (mm) on the 0.1 um session grid."""
    return round(round(v / SES_GRID_MM) * SES_GRID_MM, 4)


def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def is_smd_pad(pad):
    """True for a pad without a hole (KiCad SMD or edge-connector attribute): the pads that no via may touch."""
    return pad.GetAttribute() in (pcbnew.PAD_ATTRIB_SMD, pcbnew.PAD_ATTRIB_CONN)


def pad_boxes(board):
    """(x0, y0, x1, y1, is_smd) bounding boxes in mm of every pad of the board, the `pads` input of
    pcb_rules.via_hits_smd_pad."""
    out = []
    for f in board.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            out.append((pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()),
                        pcbnew.ToMM(bb.GetBottom()), is_smd_pad(p)))
    return out


def read_copper(pcb_path):
    """Segments and vias from the saved board text (the SWIG track iterator does not work with this Python)."""
    t = open(pcb_path, encoding="utf-8").read()
    segs = [(a, b, c, d, w, n, lay) for a, b, c, d, w, lay, n in R.read_segments(t)]     # locked tracks too (p1b5)
    vias = [(float(x), float(y), float(s), n) for x, y, s, n in re.findall(
        r'\(via\s+(?:\(blind[^)]*\)\s*)?\(at ([-\d.]+) ([-\d.]+)\)\s+\(size ([\d.]+)\).*?\(net "([^"]*)"\)', t, re.S)]
    return segs, vias


class Stitcher:
    def __init__(self, board, pcb_path):
        self.b = board
        self.segs, self.vias = read_copper(pcb_path)
        self.pads = []
        for f in board.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                self.pads.append((pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()),
                                  pcbnew.ToMM(bb.GetBottom()), p.GetNetname(),
                                  frozenset(n for n, l in (("F.Cu", pcbnew.F_Cu), ("B.Cu", pcbnew.B_Cu)) if p.IsOnLayer(l))))
        self.pad_boxes = pad_boxes(board)        # every pad, any net: the no-via-in-pad check (pcb_rules.via_hits_smd_pad)
        self.netitems = board.GetNetsByName()
        self.added = []
        self.failed = []
        self.reuse_max = DIST[-1]                # longest track to a via of the net that exists already (mm)

    def free(self, x, y, r, net, layer=None):
        """True when a disc of radius r at (x, y) clears the copper of other nets: all layers (conservative) or, with `layer`
        (a name such as "B.Cu"), pads and tracks on that layer only; vias count on every layer."""
        mx, my = x - P.CX, P.CY - y
        if not MO.inside_pcb(mx, my, R.STITCH_EDGE_MARGIN):
            return False
        ax0, ay0, ax1, ay1 = MO.antenna_strip()
        if ax0 - r < mx < ax1 + r and ay0 - r < my < ay1 + r:
            return False
        for x0, y0, x1, y1, n, lays in self.pads:
            if n == net or (layer is not None and layer not in lays):
                continue
            dx = max(x0 - x, 0.0, x - x1)
            dy = max(y0 - y, 0.0, y - y1)
            if math.hypot(dx, dy) < r + CLR:
                return False
        for a, b, c, d, w, n, lay in self.segs:
            if layer is not None and lay != layer:
                continue
            if n != net and seg_dist(x, y, a, b, c, d) < r + w / 2 + CLR:
                return False
        for vx, vy, vs, n in self.vias:
            if n != net and math.hypot(x - vx, y - vy) < r + vs / 2 + CLR:
                return False
        return True

    def via_ok(self, x, y, net):
        """True when a stitch via of `net` may sit at (x, y): hole-to-hole gap to every via, clear of other-net copper,
        and on no SMD pad of any net (no via-in-pad)."""
        return (R.hole_gap_ok(x, y, self.vias) and not R.via_hits_smd_pad(x, y, VIA_D, self.pad_boxes)
                and self.free(x, y, VIA_D / 2, net))

    def put_via(self, ref, num, net, x, y):
        if R.via_hits_smd_pad(x, y, VIA_D, self.pad_boxes):      # guard: every caller checks via_ok first
            raise ValueError("via in an SMD pad at (%.3f, %.3f) for %s %s" % (x, y, ref, num))
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P.vec(x, y))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(pcbnew.PADSTACK.ALL_LAYERS, P.mm(VIA_D)) if hasattr(pcbnew, "PADSTACK") else v.SetWidth(P.mm(VIA_D))
        v.SetDrill(P.mm(VIA_DRILL))
        v.SetNet(self.netitems[net])
        v.SetUuid(P.det_uuid("stitch:via:%s:%s" % (ref, num)))
        self.b.Add(v)
        self.vias.append((x, y, VIA_D, net))

    def add_track(self, ref, num, net, layer, p0, p1, w):
        tr = pcbnew.PCB_TRACK(self.b)
        tr.SetStart(P.vec(*p0))
        tr.SetEnd(P.vec(*p1))
        tr.SetWidth(P.mm(w))
        tr.SetLayer(layer)
        tr.SetNet(self.netitems[net])
        tr.SetUuid(P.det_uuid("stitch:trk:%s:%s" % (ref, num)))
        self.b.Add(tr)
        self.segs.append((p0[0], p0[1], p1[0], p1[1], w, net, self.b.GetLayerName(layer)))

    def track_free(self, p0, p1, w, net, layer=None):
        n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 0.2))
        return all(self.free(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n, w / 2, net, layer)
                   for i in range(1, n + 1))

    def route_pts(self, p0, p1, w, net, lname):
        """Plan 22 S3 item 3 (RQ-02, RQ-03): the 45 degree path from p0 to p1 (`pcb_rules.octilinear`, diagonal first, then
        the other order) whose every segment is free, as a list of points; None when neither order is free."""
        for bend_first in (True, False):
            pts = R.octilinear(p0, p1, bend_first)
            if all(self.track_free(a, b, w, net, lname) for a, b in zip(pts, pts[1:])):
                return pts
        return None

    def add_path(self, ref, num, net, layer, pts, w):
        """Add the segments of the path `pts` (a track each); the uuid key of the n-th segment is `num` or `num:sn`."""
        for n, (a, b) in enumerate(zip(pts, pts[1:])):
            self.add_track(ref, num if n == 0 else "%s:s%d" % (num, n), net, layer, a, b, w)

    @staticmethod
    def widths(net):
        """Stitch track widths to try, in order: the net's width (stitch_width); for a net without a current rating
        (not in NET_WIDTH) also the default track width, for fine-pitch pads such as the 0.4 mm GND pads of U1."""
        w = stitch_width(net)
        return (w,) if net in R.NET_WIDTH or R.MIN_TRACK >= w else (w, R.MIN_TRACK)      # the neck at a fine pad (plan 34 L6)

    def joined_vias(self, cx, cy, net, lname):
        """Number of distinct vias of `net` that a chain of tracks of `net` on `lname` joins to the pad at (cx, cy): the tracks
        that start inside the pad box, then the tracks that start at their far ends (ends within 2 um)."""
        key = lambda x, y: (round(x * 500.0), round(y * 500.0))                  # noqa: E731  2 um cells
        box = next(((x0, y0, x1, y1) for x0, y0, x1, y1, n, lays in self.pads
                    if n == net and lname in lays and x0 - 1e-6 <= cx <= x1 + 1e-6 and y0 - 1e-6 <= cy <= y1 + 1e-6),
                   (cx, cy, cx, cy))
        segs = [s for s in self.segs if s[5] == net and s[6] == lname]
        reached, todo = set(), []
        for a, b, c, d, w, n, lay in segs:
            for x, y in ((a, b), (c, d)):
                if box[0] - 1e-6 <= x <= box[2] + 1e-6 and box[1] - 1e-6 <= y <= box[3] + 1e-6 and key(x, y) not in reached:
                    reached.add(key(x, y))
                    todo.append((x, y))
        while todo:
            x, y = todo.pop()
            for a, b, c, d, w, n, lay in segs:
                if key(a, b) == key(x, y) or key(c, d) == key(x, y):
                    for ex, ey in ((a, b), (c, d)):
                        if key(ex, ey) not in reached:
                            reached.add(key(ex, ey))
                            todo.append((ex, ey))
        return len({key(v[0], v[1]) for v in self.vias if v[3] == net and key(v[0], v[1]) in reached
                    or (v[3] == net and box[0] <= v[0] <= box[2] and box[1] <= v[1] <= box[3])})

    def stitch_pad(self, ref, num, net, layer, cx, cy):
        """Connect one pad: a track to a via of the net within the reuse limit, else a new via beside the pad with a short
        track, else a track with one corner; each at the widths of `widths`. No via-in-pad (plan 08 section 4.3)."""
        lname = self.b.GetLayerName(layer)
        need = R.multi_via().get((ref, num), 0)
        if need:
            return self.stitch_multi(ref, num, net, layer, lname, cx, cy, need)
        for w in self.widths(net):
            if self.stitch_at(ref, num, net, layer, lname, cx, cy, w):
                return True
        self.failed.append((ref, num, net))
        return False

    def stitch_multi(self, ref, num, net, layer, lname, cx, cy, need):
        """A listed pad (`pcb_rules.multi_via`): join it to a first via as for any pad when it has none, then add vias beside
        it (the second branch of `stitch_at`; a reused via would not be a new one) until `need` distinct vias are joined. A pad
        that cannot get them is a failure."""
        have = self.joined_vias(cx, cy, net, lname)
        if have == 0:
            if not any(self.stitch_at(ref, num, net, layer, lname, cx, cy, w) for w in self.widths(net)):
                self.failed.append((ref, num, net))
                return False
            have = self.joined_vias(cx, cy, net, lname)
        extra = 0
        while have < need:
            extra += 1
            if not any(self.stitch_new_via(ref, "%s:m%d" % (num, extra), net, layer, lname, cx, cy, w) for w in self.widths(net)):
                self.failed.append((ref, num, net))
                return False
            have += 1
        return True

    def stitch_new_via(self, ref, num, net, layer, lname, cx, cy, w):
        """Place one new via beside the pad with a short track (the second branch of `stitch_at`), never reusing a via."""
        for d in DIST:
            for a in ANG:
                x, y = snap(cx + d * math.cos(math.radians(a))), snap(cy + d * math.sin(math.radians(a)))
                if not self.via_ok(x, y, net):
                    continue
                pts = self.route_pts((cx, cy), (x, y), w, net, lname)
                if pts is not None:
                    self.put_via(ref, num, net, x, y)
                    self.add_path(ref, num, net, layer, pts, w)
                    self.added.append((ref, num, net, round(d, 2)))
                    return True
        return False

    def stitch_at(self, ref, num, net, layer, lname, cx, cy, w):
        for v in R.reuse_targets(cx, cy, self.vias, net, self.reuse_max):   # join a via of the net that exists already
            pts = self.route_pts((cx, cy), (v[0], v[1]), w, net, lname)
            if pts is not None:
                self.add_path(ref, num, net, layer, pts, w)
                self.added.append((ref, num, net, round(math.hypot(v[0] - cx, v[1] - cy), 2)))
                return True
        for d in DIST:
            for a in ANG:
                x, y = snap(cx + d * math.cos(math.radians(a))), snap(cy + d * math.sin(math.radians(a)))
                if not self.via_ok(x, y, net):
                    continue
                pts = self.route_pts((cx, cy), (x, y), w, net, lname)
                if pts is not None:
                    self.put_via(ref, num, net, x, y)
                    self.add_path(ref, num, net, layer, pts, w)
                    self.added.append((ref, num, net, round(d, 2)))
                    return True
        corner = self.dogleg(cx, cy, w, net, lname)
        if corner is not None:
            pts, (x, y) = corner
            self.put_via(ref, num, net, x, y)
            self.add_path(ref, num, net, layer, pts, w)
            self.added.append((ref, num, net, round(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])), 2)))
            return True
        return False

    def dogleg(self, cx, cy, w, net, lname):
        """Plan 08 section 4.3 (one side, no via-in-pad): when every straight track from the pad to a via spot is blocked,
        try a track with one corner: pad -> corner (DOG_FIRST) -> via (DIST up to DOG_SECOND_MAX), both legs on the pad
        layer. First fit in a fixed order (deterministic); ((corner), (via)) or None."""
        for d1 in DOG_FIRST:
            for a1 in ANG_AXIS:                              # the first leg is axis-parallel or diagonal itself
                mx, my = snap(cx + d1 * math.cos(math.radians(a1))), snap(cy + d1 * math.sin(math.radians(a1)))
                if not self.track_free((cx, cy), (mx, my), w, net, lname):
                    continue
                for d2 in [d for d in DIST if d <= DOG_SECOND_MAX]:
                    for a2 in ANG:
                        x, y = snap(mx + d2 * math.cos(math.radians(a2))), snap(my + d2 * math.sin(math.radians(a2)))
                        if math.hypot(x - cx, y - cy) < DIST[0]:
                            continue                     # a via this close to the pad was a straight candidate already
                        if not self.via_ok(x, y, net):
                            continue
                        for bend_first in (True, False):
                            pts = [(cx, cy)] + R.octilinear((mx, my), (x, y), bend_first)
                            if (R.corners_ok(pts) and all(self.track_free(a, b, w, net, lname) for a, b in zip(pts[1:], pts[2:]))):
                                return pts, (x, y)
        return None


def unconnected_pads(drc_path, nets):
    d = json.load(open(drc_path, encoding="utf-8"))
    out = {}
    for v in d["unconnected_items"]:
        for it in v["items"]:
            m = re.match(r"(?:PTH |SMD )?[Pp]ad (\S+) \[(.*?)\] of (\S+) on (\S+)", it["description"])
            if m and m.group(2) in nets:
                out[(m.group(3), m.group(1))] = (m.group(2), m.group(4))
    return out


def vialess_island_pads(board, nets):
    """One pad per copper island of the plane nets that holds an SMD pad but no via and no through-hole pad, as
    {(ref, number): (net, copper layer name)}. Such an island cannot reach the plane of its net. The DRC names an unconnected
    island by one item only, and that item can be a track: the ring joins LED pad 4 and the capacitor pad 1 of a cell on F.Cu
    without a via, KiCad then reports the pair (track, pad of the next cell), and `unconnected_pads` reads pads only, so the island
    never got its via (plan 08 S4, batch c2: three +5V islands stayed open). An island is the pads, tracks and vias of one net
    joined end to end on a shared layer (ends within 1.5 um); a via joins all layers."""
    copper = (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu)
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    out = {}
    for net in nets:
        nodes = []          # (kind, pad or None, [end points in nm], set of layer names)
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == net:
                    lay = {board.GetLayerName(i) for i in copper if p.IsOnLayer(i)}
                    nodes.append(("tht" if p.HasHole() else "pad", p, [(p.GetX(), p.GetY())], lay))
        for t in items:
            if t.GetNetname() != net:
                continue
            if t.GetClass() == "PCB_VIA":
                nodes.append(("via", None, [(t.GetX(), t.GetY())], {board.GetLayerName(i) for i in copper}))
            else:
                nodes.append(("trk", None, [(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)], {t.GetLayerName()}))
        parent = list(range(len(nodes)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        bucket = {}
        for k, n in enumerate(nodes):
            for x, y in n[2]:
                bucket.setdefault((x // 2000, y // 2000), []).append((k, x, y))
        for k, n in enumerate(nodes):
            for x, y in n[2]:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for k2, x2, y2 in bucket.get((x // 2000 + dx, y // 2000 + dy), ()):
                            if k2 > k and abs(x - x2) < 1500 and abs(y - y2) < 1500 and n[3] & nodes[k2][3]:
                                parent[find(k)] = find(k2)
        islands = {}
        for k, n in enumerate(nodes):
            islands.setdefault(find(k), []).append(n)
        for members in islands.values():
            if any(n[0] in ("via", "tht") for n in members):
                continue
            pads = sorted((n[1] for n in members if n[0] == "pad"), key=lambda p: (p.GetParentFootprint().GetReference(), p.GetNumber()))
            if pads:
                p = pads[0]
                out[(p.GetParentFootprint().GetReference(), p.GetNumber())] = (net, "B.Cu" if p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu) else "F.Cu")
    return out


_KEEP = []     # removed items stay referenced: the Python wrapper would free them a second time (segfault at garbage collection)


def track_list(board):
    """Tracks and vias by index (the SWIG iterator does not work with this Python)."""
    t = board.Tracks()
    return [t[i] for i in range(t.size())]


def remove_dangling_vias(board, drc):
    """Delete the vias that the DRC calls dangling and that join nothing: no pad at the via and track ends on one layer
    only. A via that joins tracks on two layers stays even when KiCad reports it. Returns the count removed."""
    pos = R.dangling_via_positions(drc)
    items = track_list(board)
    ends = []
    for it in items:
        if it.GetClass() == "PCB_TRACK":
            for p in (it.GetStart(), it.GetEnd()):
                ends.append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), it.GetLayer()))
    pads = [(pcbnew.ToMM(p.GetBoundingBox().GetX()), pcbnew.ToMM(p.GetBoundingBox().GetY()),
             pcbnew.ToMM(p.GetBoundingBox().GetRight()), pcbnew.ToMM(p.GetBoundingBox().GetBottom()))
            for f in board.GetFootprints() for p in f.Pads()]
    n = 0
    for it in items:
        if it.GetClass() != "PCB_VIA":
            continue
        x, y = pcbnew.ToMM(it.GetPosition().x), pcbnew.ToMM(it.GetPosition().y)
        if not any(math.hypot(x - px, y - py) < 0.01 for px, py in pos):
            continue
        if R.joins_nothing(x, y, ends, pads):
            _KEEP.append(it)
            board.Remove(it)
            n += 1
    return n


def main(src, drc, dst, nets=None, reuse_max=None):
    board = pcbnew.LoadBoard(src)
    if nets is None:                       # the plane nets of the board's layer count (plan 22 S3 item 8: GND only on two layers)
        nets = R.plane_net_order(board.GetCopperLayerCount())
    report = json.load(open(drc, encoding="utf-8"))
    tidy = {"dangling_vias_removed": remove_dangling_vias(board, report)}
    pcbnew.SaveBoard(dst, board)             # the stitcher reads the copper back from the saved text
    st = Stitcher(board, dst)
    if reuse_max is not None:
        st.reuse_max = reuse_max
    todo = unconnected_pads(drc, nets)
    for key, val in vialess_island_pads(board, nets).items():      # islands that the DRC names by a track
        todo.setdefault(key, val)
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    for (ref, num) in R.multi_via():                             # listed pads are visited whether the DRC names them or not
        for p in fps[ref].Pads() if ref in fps else ():
            if p.GetNumber() == num and p.GetNetname():
                todo.setdefault((ref, num), (p.GetNetname(), "F.Cu"))
    jobs = []
    for (ref, num), (net, lname) in sorted(todo.items()):
        for p in fps[ref].Pads():
            if p.GetNumber() == num and p.GetNetname() == net:
                layer = pcbnew.B_Cu if lname.startswith("B") else pcbnew.F_Cu
                if not p.IsOnLayer(layer):
                    layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                jobs.append((ref, num, net, layer, pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
                break
    # later passes let a pad join a via that a neighbour got in an earlier pass (stop when a pass adds nothing)
    while jobs:
        st.failed = []
        todo_now, jobs = jobs, []
        for j in todo_now:
            if not st.stitch_pad(*j):
                jobs.append(j)
        if len(jobs) == len(todo_now):
            break
    st.failed = [(j[0], j[1], j[2]) for j in jobs]
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    P.normalise_uuids(dst)
    rep = {"pads_to_stitch": len(todo), "vias_added": len(st.added), "failed": st.failed, **tidy}
    print(json.dumps(rep, sort_keys=True))
    return rep


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--reuse-max=")]
    opt = [float(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--reuse-max=")]
    if len(args) < 3:
        sys.exit(__doc__)
    rep = main(args[0], args[1], args[2], tuple(args[3].split(",")) if len(args) > 3 else None,
               reuse_max=opt[-1] if opt else None)
    sys.exit(1 if rep["failed"] else 0)      # a pad that could not be stitched is a failure (plan 06 G3)
