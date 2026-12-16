# SPDX-License-Identifier: Apache-2.0
"""Hand router for every net outside the LED ring. No Freerouting.

Usage: python3 route_all.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
Input: placed board with the ring cells and the USB pair already in it.
Order (a person's order): the key power and CC nets at full width, the plane fan-out of every ground and +5V pad of the parts
outside the ring, the other nets from the longest to the shortest, the narrow branches of VBUS_IC last.
A connection is tried as: exact candidate paths (kit.best_path: at most four legs, 45 degree directions) to the nearest points of its net
(pads, track samples) on F.Cu, then through two vias on B.Cu, then the grid search of pcb_fix as the last resort. Nothing is squeezed.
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
import pcb_finish as FIN  # noqa: E402
import pcb_fix as F  # noqa: E402
import pcb_rules as R  # noqa: E402

KEY = ["/CC1_IC", "/CC2_IC", "Net-(U9-GPIO8_(strap))", "VBUS_IC", "VBUS"]
# Routed before the long nets: pad 5 of U9 lies between pin 3 (+3V3) and the decoupling capacitor C6 of that net. When the long +3V3 net comes
# first, its track walls the strap in and the strap needs two vias and 6.5 mm for pads 3.8 mm apart (RQ-05); first, it passes between the pads of C6.
EARLY_NETS = ("Net-(U9-GPIO2_(strap))",)
SKIP = {"GND", "+5V", "/USB_DP", "/USB_DN"}
RING = re.compile(r"^(D(\d+)|C(\d+))$")
STUB = 0.25
ACUTE_TOL_DEG = 0.5      # the quality gate tolerates 0.5 degrees below its 90 degree minimum corner (scripts/hwq/rules_pcb.py)
MULTI_VIA = (("U7", "6", "+5V", 2),)             # HW-018 (3): at least two +5V vias from the output pad of the switch to the In2 plane
VIA_APART = 1.0                                  # centre distance of two vias of one pad (mm)
VIA_DIST = (0.85, 0.95, 1.05, 1.2, 1.4, 1.7, 2.1, 2.6)
SAMPLE = 0.6
WIDE_FROM = 1.1                                  # connect(): a first path longer than 1.1 x the straight distance triggers the wide search
WIDE_REACH = 8.0                                 # middle leg of a 3-leg path up to 8 mm in that search (3 mm in the normal one)
TP_KEEP_ID = (24.0, 53.5, 52.0, 59.0)             # x0, y0, x1, y1: bottom strip kept free of test points for the identification text of the finishing step
EARLY_FANOUT = (("U7", "2"), ("U1", "4"))      # GND pads between two pads of one net (U7) or under a crowded part (U1): their via is placed in stage 0
TP_SPACING = 2.7       # centre distance of two test points: their courtyards are 2.59 mm squares
TP_HALF = 1.3          # half the courtyard of a test point footprint (2.59 mm)


def tp_box(p):
    """The courtyard square of a test point at p."""
    return (p[0] - TP_HALF, p[1] - TP_HALF, p[0] + TP_HALF, p[1] + TP_HALF)


def place_in_best_order(order, attempt, tries=12):
    """`attempt(order)` places the test points `order` on a freshly loaded board and returns (board, result). Each failed test point
    goes to the front of the next order. Returns the first result without a failure, else the one with the fewest."""
    best, seen = None, []
    while len(seen) < tries and order not in seen:
        seen.append(order)
        board, res = attempt(order)
        if best is None or len(res["failed"]) < len(best[1]["failed"]):
            best = (board, res)
        if not res["failed"]:
            break
        order = res["failed"] + [r for r in order if r not in res["failed"]]
    return best


def is_ring(ref):
    m = RING.match(ref)
    if not m:
        return False
    if m.group(2):
        return int(m.group(2)) <= 36
    n = int(m.group(3))
    return 8 <= n <= 23 or 35 <= n <= 54


TP_NEAR_MM = 2.9      # a test point within this distance of a pad of its net keeps the net outside RQ-05 (pads closer than 3 mm are not checked)
TP_FAR_PENALTY = 5.0

# Test points with a fixed position (mm). The free search moves a test point when other copper changes, and each new spot can give a
# new detour finding (RQ-13). TP8 sits beside the B.Cu run of VBUS_IC near R22, where the path to R22 pad 2 is short.
TP_PINS = {"TP8": (53.238, 36.425)}


def tp_far_penalty(p, pad_pts):
    """Added to the score of a test point position: a position farther than TP_NEAR_MM from every pad of its net makes a two-pad net
    a net that the detour rule checks, and the stub must then be nearly straight. Such a position is used only when no near one fits."""
    if not pad_pts or any(math.hypot(p[0] - c[0], p[1] - c[1]) <= TP_NEAR_MM for c in pad_pts):
        return 0.0
    return TP_FAR_PENALTY


def tp_detour_penalty(p, anchor, stub, pad_pts):
    """Added to the score of a test point position whose way to the nearest pad of its net (stub to the anchor, then on to the
    pad) is longer than the detour rule allows for that distance (RQ-13)."""
    if not pad_pts:
        return 0.0
    c = min(pad_pts, key=lambda q: math.hypot(anchor[0] - q[0], anchor[1] - q[1]))
    direct = math.hypot(p[0] - c[0], p[1] - c[1])
    return TP_FAR_PENALTY if stub + math.hypot(anchor[0] - c[0], anchor[1] - c[1]) > 1.45 * direct else 0.0


def round_pad_poly(c, r, n=8):
    """Polygon around the round pad (centre c, radius r) that contains the whole disc: the vertices lie at r / cos(180/n) degrees,
    so the straight sides touch the circle. A polygon with its vertices on the circle (the diamond used before) leaves up to 0.22 mm
    of a 0.75 mm radius pad outside the model, and a track routed against it ended 0.13 mm from the real pad."""
    rv = r / math.cos(math.pi / n)
    return [(c[0] + rv * math.cos(math.pi * (2 * k + 1) / n), c[1] + rv * math.sin(math.pi * (2 * k + 1) / n)) for k in range(n)]


def net_order(others):
    """Nets of `others` ({net: [pad centres]}): EARLY_NETS first, then the rest from the longest to the shortest."""
    def spread(n):
        return max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in others[n] for b in others[n])
    longest_first = sorted(others, key=lambda n: -spread(n))
    return [n for n in longest_first if n in EARLY_NETS] + [n for n in longest_first if n not in EARLY_NETS]


def width_of(net, branch=False):
    if branch:
        return R.BRANCH_WIDTH
    return R.NET_WIDTH.get(net, R.PREF_TRACK)


class Router:
    def __init__(self, board):
        self.board = board
        self.fx = F.Fixer(board)
        self.fx.only = ["F.Cu", "B.Cu"]
        self.model = kit.Model(board)
        self.fx.via_pts.extend(c for c, d in self.model.holes)        # the drilled holes of through-hole pads count for the hole-to-hole distance of new vias
        self.log = {}

    # ---- bookkeeping shared by the kit and the grid search
    def stamp(self, net, layer, pts, w):
        for q0, q1 in zip(pts, pts[1:]):
            self.fx.stamp_seg(self.fx.cu[layer], q0[0], q0[1], q1[0], q1[1], w, self.fx.nets[net])
            self.fx.segs.append((layer, q0[0], q0[1], q1[0], q1[1], w, net))

    def draw(self, net, layer, pts, w):
        self.model.add_track(net, layer, pts, w)
        self.stamp(net, layer, [kit.r4(p) for p in pts], w)

    def via(self, net, c):
        self.model.add_via(net, c)
        c = kit.r4(c)
        for L in F.LAYERS:
            self.fx.stamp_disc(self.fx.cu[L], c[0], c[1], R.VIA_DIA / 2, self.fx.nets[net])
        self.fx.via_pts.append(c)

    # ---- targets of a net: pad centres and samples along its tracks
    def targets(self, net, pads_only=False):
        out = []
        for n, poly, ref, num, lay in self.model.pads:
            if n == net and not ref.startswith("TP"):
                out.append(((sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4), "pad:%s.%s" % (ref, num), lay))
        for n, c, dia, dr in self.model.vias:
            if n == net:
                out.append((c, "via", {"F.Cu", "B.Cu"}))
        if not pads_only:
            for n, ly, a, b, w in self.model.tracks:
                if n != net:
                    continue
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                k = max(1, int(L / SAMPLE))
                for i in range(k + 1):
                    t = i / k
                    out.append(((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), "trk", {ly}))
        return out

    # ---- fan-out of a plane pad
    def fanout(self, net, ref, num, layer="F.Cu", center=None, apart=()):
        """Stub and via from a pad; `apart`: via centres that the new via keeps VIA_APART away from (a second via of one pad). Returns the via centre."""
        _, c, poly = self.model.pad(ref, num)
        if center is not None:                         # parts with several pads of one number (the module ground pads): the pad at this centre
            c = center
        best = None
        for dist in VIA_DIST:
            for k in range(16):
                ang = math.radians(k * 22.5)
                v = (c[0] + dist * math.cos(ang), c[1] + dist * math.sin(ang))
                if self.model.via_gap(net, v) < kit.CL:
                    continue
                if any(math.hypot(v[0] - a[0], v[1] - a[1]) < VIA_APART for a in apart):
                    continue
                got = kit.best_path(self.model, net, layer, c, v, STUB, max_legs=2)
                if got is None:
                    continue
                pts = got[0]
                if not ring_turn_ok(self.model, net, c, pts):
                    continue
                score = (len(pts), round(kit.length(pts), 2))
                if best is None or score < best[0]:
                    best = (score, pts, v)
            if best:
                break
        if best is None:
            return False
        self.draw(net, layer, best[1], STUB)
        self.via(net, best[2])
        return best[2]

    def more_vias(self, net, ref, num, want):
        """HW-018 (3): `want` vias in all join the pad to the plane. The vias of the net within VIA_DIST[-1] of the pad count as the first ones.
        A new via hangs off the first via by a short track (the pad end of the first stub already fills the space around the pad of a
        fine-pitch part), so it keeps VIA_APART from every via of the pad. Returns the number of vias the pad has now."""
        _, c, _ = self.model.pad(ref, num)
        have = [v for n, v, _d, _r in self.model.vias if n == net and math.hypot(v[0] - c[0], v[1] - c[1]) <= VIA_DIST[-1] + 0.2]
        while len(have) < want:
            v = self.fanout(net, ref, num, "F.Cu", center=have[0] if have else c, apart=have)
            if not v:
                break
            have.append(v)
        return len(have)

    # ---- one connection
    def end_ok(self, net, point, away):
        """A path that leaves `point` along `away` makes an interior angle of at least 90 degrees with every track of the net that
        ends at `point` (gate rule RQ-03)."""
        n = math.hypot(*away)
        for nn, ly, a, b, w in self.model.tracks:
            if nn != net:
                continue
            for p, q in ((a, b), (b, a)):
                if math.hypot(p[0] - point[0], p[1] - point[1]) < 0.02:
                    e = (q[0] - p[0], q[1] - p[1])
                    m = math.hypot(*e)
                    if m > 0 and (away[0] * e[0] + away[1] * e[1]) / (n * m) > 0.0087:
                        return False
        return True

    def escape_dir(self, ref, num):
        """Outward direction of a pad of a fine-pitch part (another pad of the part within 0.62 mm): along the long axis of the pad,
        away from the middle of the part. None for square pads, single pads and parts with a wide pitch."""
        mine = None
        polys = []
        for n, poly, r_, nu, lay in self.model.pads:
            if r_ == ref:
                c = (sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4)
                polys.append(c)
                if nu == num:
                    mine, mpoly = c, poly
        if mine is None or len(polys) < 4:
            return None
        if not any(0.01 < math.hypot(mine[0] - o[0], mine[1] - o[1]) < 0.62 for o in polys):
            return None
        e0 = (mpoly[1][0] - mpoly[0][0], mpoly[1][1] - mpoly[0][1])
        e1 = (mpoly[2][0] - mpoly[1][0], mpoly[2][1] - mpoly[1][1])
        l0, l1 = math.hypot(*e0), math.hypot(*e1)
        if abs(l0 - l1) < 0.08:
            return None
        ax = e0 if l0 > l1 else e1
        nrm = math.hypot(*ax)
        ax = (ax[0] / nrm, ax[1] / nrm)
        mid = (sum(o[0] for o in polys) / len(polys), sum(o[1] for o in polys) / len(polys))
        s = (mine[0] - mid[0]) * ax[0] + (mine[1] - mid[1]) * ax[1]
        if abs(s) < 0.05:
            return None
        if s < 0:
            ax = (-ax[0], -ax[1])
        k = round(math.atan2(ax[1], ax[0]) / (math.pi / 4)) % 8
        return kit.DIRS[k]

    def accepter(self, net, pa, pt, capped, esc_a=None, esc_t=None):
        straight = math.hypot(pt[0] - pa[0], pt[1] - pa[1])

        def esc_ok(leg_from, leg_to, esc, total):
            d = (leg_to[0] - leg_from[0], leg_to[1] - leg_from[1])
            L = math.hypot(*d)
            if L < 1e-9:
                return True
            if L < 0.45 and total > L + 0.1:                  # the first leg must reach clear of the neighbours
                return False
            return (d[0] * esc[0] + d[1] * esc[1]) / L >= 0.6

        def ok(pts):
            tot = kit.length(pts)
            if esc_a is not None and not esc_ok(pts[0], pts[1], esc_a, tot):
                return False
            if esc_t is not None and not esc_ok(pts[-1], pts[-2], esc_t, tot):
                return False
            if not self.end_ok(net, pts[0], (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])):
                return False
            if not self.end_ok(net, pts[-1], (pts[-2][0] - pts[-1][0], pts[-2][1] - pts[-1][1])):
                return False
            if capped:
                L = kit.length(pts)
                if L > (straight + 3.0 if straight < 3.0 else 1.45 * straight):
                    return False
            return True
        return ok

    def connect(self, net, a, w, allow=None):
        """Join the pad centre of `a` = (ref, num, (x, y), layers) to the nearest part of its net. Returns how, or None.
        `allow` (a set of kit.r4 points) limits the targets to those points (the repair step joins an island to the main island)."""
        ref, num, pa, laya = a
        own = "F.Cu" if "F.Cu" in laya else "B.Cu"
        tg = [t for t in self.targets(net) if t[1] != "pad:%s.%s" % (ref, num) and (allow is None or kit.r4(t[0]) in allow)]
        tg.sort(key=lambda t: math.hypot(t[0][0] - pa[0], t[0][1] - pa[1]))
        tg = [t for t in tg if math.hypot(t[0][0] - pa[0], t[0][1] - pa[1]) >= 0.05]
        esc_a = self.escape_dir(ref, num) if ref != "_" else None
        # a track ends on a pad before it ends on the middle of another track: a junction there makes a long way between the
        # pads on both sides of it (RQ-13)
        first = [t for t in tg if t[1].startswith("pad:")][:4]
        for capped in (True, False):
            for pt, kind, lay in (first + tg[:8]) if capped else tg[:8]:
                esc_t = None
                if kind.startswith("pad:"):
                    rr, nn = kind[4:].split(".", 1)
                    esc_t = self.escape_dir(rr, nn)
                acc = self.accepter(net, pa, pt, capped, esc_a, esc_t)
                for layer in ("F.Cu", "B.Cu"):
                    if layer in laya and layer in lay:
                        got = kit.best_path(self.model, net, layer, pa, pt, w, reach=3.0, accept=acc)
                        straight = math.hypot(pt[0] - pa[0], pt[1] - pa[1])
                        if straight > 6.0 and (not got or kit.length(got[0]) > WIDE_FROM * straight):
                            # a detour around a blocked area needs a long middle leg: search again with a wider reach, keep it when it is shorter
                            alt = kit.best_path(self.model, net, layer, pa, pt, w, reach=WIDE_REACH, accept=acc)
                            if alt and (not got or kit.length(alt[0]) < kit.length(got[0]) - 0.3):
                                got = alt
                        if got:
                            self.draw(net, layer, got[0], w)
                            return "kit %s %dl%s" % (layer, len(got[0]) - 1, "" if capped else " long")
            for pt, kind, lay in tg[:6]:                       # one via: from the pad's own layer to the layer of the target
                tl = [l for l in ("F.Cu", "B.Cu") if l in lay and l != own] or [l for l in ("F.Cu", "B.Cu") if l in lay]
                r = self.via_connect(net, pa, own, pt, tl[0], w, self.accepter(net, pa, pt, capped))
                if r:
                    return r
            for pt, kind, lay in tg[:4]:                       # two vias, on B.Cu in between
                if kind.startswith("pad:") and own == "F.Cu" and "F.Cu" in lay:
                    r = self.hop(net, pa, pt, w)
                    if r:
                        return r
        for pt, kind, lay in tg:                               # the grid search, to the nearest pad
            if not kind.startswith("pad:") or own != "F.Cu" or "F.Cu" not in lay:
                continue
            for win in (F.WINDOW, 2 * F.WINDOW):
                path = self.fx.route(net, pa, "F.Cu", pt, "F.Cu", w, window=win)
                if path:
                    n0 = len(self.fx.added)
                    self.fx.commit(net, path, pa, pt, w)
                    for it in self.fx.added[n0:]:
                        if it[0] == "track":
                            self.model.tracks.append((net, it[2], it[3], it[4], w))
                        elif it[0] == "via":
                            self.model.vias.append((net, it[2], R.VIA_DIA, R.VIA_DRILL))
                    return "grid"
            break
        return None

    def vias_near(self, net, p, layer, w):
        out = []
        for dist in VIA_DIST[:6]:
            for k in range(16):
                ang = math.radians(k * 22.5)
                v = kit.r4((p[0] + dist * math.cos(ang), p[1] + dist * math.sin(ang)))
                if self.model.via_gap(net, v) < kit.CL:
                    continue
                got = kit.best_path(self.model, net, layer, p, v, w, max_legs=2)
                if got and ring_turn_ok(self.model, net, p, got[0]):
                    out.append((kit.length(got[0]), v, got[0]))
        out.sort(key=lambda t: t[0])
        return out[:5]

    def via_connect(self, net, pa, la, pt, lt, w, acc):
        """Stub from the pad on its own layer to a via, then a path on layer `lt` from the via to the target."""
        for _, v, stub in self.vias_near(net, pa, la, w):
            if math.hypot(v[0] - pt[0], v[1] - pt[1]) < 0.9:
                continue
            span = math.hypot(v[0] - pt[0], v[1] - pt[1])
            got = kit.best_path(self.model, net, lt, v, pt, w, reach=3.0, accept=lambda pts: kit.length(pts) <= 1.4 * span + 2.0)
            if got:
                self.draw(net, la, stub, w)
                self.via(net, v)
                self.draw(net, lt, got[0], w)
                return "via %s->%s %dl" % (la, lt, len(got[0]) - 1)
        return None


    # ---- stage 0: fan-out of the fine-pitch pins (stub straight out, then a via): done before the pair so nothing boxes them in
    def escape(self, ref, num, net, w):
        esc = self.escape_dir(ref, num)
        _, c, poly = self.model.pad(ref, num)
        perp = (-esc[1], esc[0])
        best = None
        for L in (0.5, 0.7, 0.9, 1.1, 1.4, 1.8, 2.2, 2.6, 3.0):      # the long stubs only where a reserved no-via area (usb_gnd_patch.py --reserve) is in the way
            for t in (0.0, 0.35, -0.35, 0.7, -0.7):
                v = kit.r4((c[0] + esc[0] * L + perp[0] * t, c[1] + esc[1] * L + perp[1] * t))
                if self.model.via_gap(net, v) < kit.CL:
                    continue
                acc = lambda pts: self.end_ok(net, pts[0], (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])) and \
                    (pts[1][0] - pts[0][0]) * esc[0] + (pts[1][1] - pts[0][1]) * esc[1] >= 0.6 * math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
                got = kit.best_path(self.model, net, "F.Cu", c, v, w, max_legs=2, accept=acc)
                if not got:
                    continue
                score = (round(kit.length(got[0]), 2), abs(t))
                if best is None or score < best[0]:
                    best = (score, got[0], v)
            if best:
                break
        if best is None:
            return False
        self.draw(net, "F.Cu", best[1], w)
        self.via(net, best[2])
        return True

    # ---- stage C: test points go last, into free space beside their net
    def place_tps(self, tps):
        placed = []
        labels = []                      # the B.SilkS boxes reserved for the labels of the placed test points (HW-008)
        out = {"ok": [], "failed": []}
        R_TP = 0.75
        in_board = FIN.in_board_test(self.board)
        saved_measure, FIN._measure = FIN._measure, lambda s, h: FIN.measure_with_pcbnew(s, h, board=self.board)
        for ref, fp, net in sorted(tps, key=lambda t: t[0] not in TP_PINS):     # pinned first: no other test point takes its place
            w = 0.25 if net in ("GND", "+5V", "+3V3") else 0.2
            anchors = []
            for n, c, dia, dr in self.model.vias:
                if n == net:
                    anchors.append((c, "via"))
            for n, ly, a, b, ww in self.model.tracks:
                if n == net:
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    k = max(1, int(L / 0.6))
                    for i in range(k + 1):
                        t = i / k
                        anchors.append(((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), "trk" if ly == "F.Cu" else "trkB"))
            if not anchors:
                for pr, pn, pc, pl in pads_of(self, net):
                    if "F.Cu" in pl and self.fanout(net, pr, pn):
                        break
                for n, c, dia, dr in self.model.vias:
                    if n == net:
                        anchors.append((c, "via"))
            best = best_label = None
            pad_pts = [c for _, _, c, _ in pads_of(self, net)]
            for A, kind in anchors:
                if math.hypot(A[0] - 40, A[1] - 40) > 25.5:
                    continue
                spots = [kit.r4((A[0] + d * math.cos(math.radians(k * 22.5)), A[1] + d * math.sin(math.radians(k * 22.5))))
                         for d in (1.3, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0) for k in range(16)]
                for P in ([TP_PINS[ref]] if ref in TP_PINS else spots):
                    if math.hypot(P[0] - 40, P[1] - 40) > 26.0:
                        continue
                    if any(math.hypot(P[0] - q[0], P[1] - q[1]) < TP_SPACING for q in placed):
                        continue
                    if not self.tp_clear(net, P, R_TP) or any(FIN.overlap(tp_box(P), q, 0.0) for q in labels):
                        continue
                    if any(FIN.pad_gap(l, P) < FIN.pad_gap(l, q) + FIN.TP_LABEL_LEAD for l, q in zip(labels, placed)):
                        continue                  # the new pad would take over the label of an earlier one
                    V = A
                    if kind in ("trk",) and self.model.via_gap(net, V) < kit.CL:
                        continue
                    got = kit.best_path(self.model, net, "B.Cu", P, V, w, max_legs=2)
                    if not got or self.acute_join(net, got[0]):
                        continue
                    score = kit.length(got[0]) + (0.0 if kind in ("via", "trkB") else 0.8) + tp_far_penalty(P, pad_pts) + tp_detour_penalty(P, A, kit.length(got[0]), pad_pts)
                    if best is None or score < best[0]:
                        stub_boxes = [q for a, b in zip(got[0], got[0][1:]) for q in FIN.segment_boxes(a[0], a[1], b[0], b[1], w)]
                        if any(FIN.overlap(q, l, 0.0) for q in stub_boxes for l in labels):
                            continue
                        label = self.tp_label(ref, P, stub_boxes + labels + [tp_box(q) for q in placed], in_board, placed)
                        if label is None:
                            continue
                        best, best_label = (score, P, V, kind, got[0]), label
                if best and best[0] < 2.0 and ref not in TP_PINS:     # a pinned spot: every anchor competes
                    break
            if best is None:
                out["failed"].append(ref)
                continue
            _, P, V, kind, stub = best
            fp.SetPosition(pcbnew.VECTOR2I(kit.mm(P[0]), kit.mm(P[1])))
            self.draw(net, "B.Cu", stub, w)
            if kind == "trk":
                self.via(net, V)
            poly = round_pad_poly(P, R_TP)
            self.model.pads.append((net, poly, ref, "1", {"B.Cu"}))
            placed.append(P)
            labels.append(best_label)
            out.setdefault("labels", []).append([round(v, 3) for v in best_label])
            out["ok"].append("%s at (%.1f, %.1f) %s" % (ref, P[0], P[1], kind))
        FIN._measure = saved_measure
        return out

    def tp_label(self, ref, P, others, in_board, pads=()):
        """Box of a free B.SilkS spot for the label of the test point `ref` at P, found as the finishing step finds it, or None.
        It keeps off the bottom-side parts and pads, the B.Cu tracks, the vias, the identification strip and the boxes in `others`."""
        near = [q for _, q in self.model.courtyards_b] + list(others) + [TP_KEEP_ID]
        for _n, poly, r, _num, lay in self.model.pads:
            if "B.Cu" in lay and not r.startswith("TP"):
                near.append((min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)))
        for _n, ly, a, b, ww in self.model.tracks:
            if ly == "B.Cu" and kit.pt_seg(P, a, b) < 9.0:
                near += FIN.segment_boxes(a[0], a[1], b[0], b[1], ww)
        for _n, c, dia, _dr in self.model.vias:
            near += FIN.segment_boxes(c[0], c[1], c[0], c[1], dia)
        pos = FIN.place_text(ref, tp_box(P), near, lambda r: in_board((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0.0)
                             and in_board(r[0], r[1], 0.5) and in_board(r[2], r[3], 0.5) and FIN.label_belongs(r, P, list(pads)), FIN.REF_HEIGHT)
        return None if pos is None else FIN.text_box(ref, pos, FIN.REF_HEIGHT)

    def acute_join(self, net, pts):
        """True when the last leg of the B.Cu stub `pts` (test point first, anchor last) meets a B.Cu track end of the same net
        at the anchor with an angle under 90 degrees: the gate (RQ-03) rejects such a corner."""
        v, u = pts[-1], pts[-2]
        d1 = (u[0] - v[0], u[1] - v[1])
        for n, ly, a, b, ww in self.model.tracks:
            if n != net or ly != "B.Cu":
                continue
            for e, o in ((a, b), (b, a)):
                if math.hypot(e[0] - v[0], e[1] - v[1]) > 0.002:
                    continue
                d2 = (o[0] - e[0], o[1] - e[1])
                n1, n2 = math.hypot(*d1), math.hypot(*d2)
                if n1 > 0 and n2 > 0 and (d1[0] * d2[0] + d1[1] * d2[1]) / (n1 * n2) > math.cos(math.radians(90 - ACUTE_TOL_DEG)):
                    return True
        return False

    def tp_clear(self, net, P, rad):
        """The round test pad (radius rad, on B.Cu) keeps the clearance to other-net copper of the bottom side and to the keep-outs."""
        for n, poly, ref, num, lay in self.model.pads:
            if n != net and "B.Cu" in lay and ref.startswith("TP") is False or (n != net and ref.startswith("TP")):
                if kit.seg_poly(P, P, poly) - rad < kit.CL + 0.05:
                    return False
        for n, ly, a, b, ww in self.model.tracks:
            if n != net and ly == "B.Cu" and kit.pt_seg(P, a, b) - rad - ww / 2 < kit.CL + 0.05:
                return False
        for n, c, dia, dr in self.model.vias:       # its own net too: no via in a solder pad (HW-008)
            if math.hypot(P[0] - c[0], P[1] - c[1]) - rad - dia / 2 < (kit.CL + 0.05 if n != net else 0.05):
                return False
        for poly in self.model.keepouts:
            if kit.seg_poly(P, P, poly) - rad < 0.1:
                return False
        kx0, ky0, kx1, ky1 = TP_KEEP_ID
        if kx0 - rad < P[0] < kx1 + rad and ky0 - rad < P[1] < ky1 + rad:
            return False
        for ref, (x0, y0, x1, y1) in self.model.courtyards_b:                       # the courtyard of a test point is a square of 2.6 mm
            if x0 - TP_HALF < P[0] < x1 + TP_HALF and y0 - TP_HALF < P[1] < y1 + TP_HALF:
                return False
        return True

    def hop(self, net, pa, pb, w):
        va, vb = self.vias_near(net, pa, "F.Cu", w), self.vias_near(net, pb, "F.Cu", w)
        for _, a, pa_path in va:
            for _, b, pb_path in vb:
                if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.9:
                    continue
                span = math.hypot(a[0] - b[0], a[1] - b[1])
                got = kit.best_path(self.model, net, "B.Cu", a, b, w, reach=3.0, accept=lambda pts: kit.length(pts) <= 1.4 * span + 2.0)
                if got:
                    self.draw(net, "F.Cu", pa_path, w)
                    self.via(net, a)
                    self.draw(net, "B.Cu", got[0], w)
                    self.draw(net, "F.Cu", pb_path, w)
                    self.via(net, b)
                    return "hop B.Cu %dl" % (len(got[0]) - 1)
        return None


def ring_turn_ok(model, net, pad_c, pts):
    """The first leg leaves the pad centre at an interior angle of at least 90 degrees to every track of the net that ends there."""
    d = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    n = math.hypot(*d)
    for nn, ly, a, b, w in model.tracks:
        if nn != net:
            continue
        for p, q in ((a, b), (b, a)):
            if math.hypot(p[0] - pad_c[0], p[1] - pad_c[1]) < 0.01:
                e = (q[0] - p[0], q[1] - p[1])
                m = math.hypot(*e)
                if m > 0 and (d[0] * e[0] + d[1] * e[1]) / (n * m) > 0.0087:
                    return False
    return True


def pads_of(router, net):
    out = []
    for n, poly, ref, num, lay in router.model.pads:
        if n == net and not ref.startswith("TP"):
            out.append((ref, num, (sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4), lay))
    return sorted(out)


def connected_pads(router, net):
    """Pads whose polygon is touched by a track of the net (ends inside the pad)."""
    ok = set()
    for n, poly, ref, num, lay in router.model.pads:
        if n != net:
            continue
        for nn, ly, a, b, w in router.model.tracks:
            if nn == net and (kit.inside(a, poly) or kit.inside(b, poly)):
                ok.add((ref, num))
                break
    return ok


NEAR_MM = 15.0           # neighbouring pads up to this distance are joined directly, before any longer net (RQ-13)
DIRECT_MAX = 1.45        # a direct path is at most this much longer than the straight line (the rule allows 1.5)


def near_pairs(pads):
    """The edges of the minimum spanning tree over the pads [(ref, num, (x, y), layers)] that are at most NEAR_MM long,
    shortest first: [(length, pad, pad)]. These are the pads a person joins to each other first."""
    if not pads:
        return []
    tree, rest, out = [pads[0]], list(pads[1:]), []
    while rest:
        d, i, a = min((math.hypot(q[2][0] - p[2][0], q[2][1] - p[2][1]), i, p) for i, q in enumerate(rest) for p in tree)
        q = rest.pop(i)
        tree.append(q)
        if d <= NEAR_MM:
            out.append((d, a, q))
    return sorted(out)


def join_near(rt):
    """Draw the direct track of every near pair of every routed net. Returns {net: [pairs drawn]}."""
    nets = {n for n, *_ in rt.model.pads if n and n not in SKIP and not n.startswith("unconnected-")}
    edges = [(d, n, a, b) for n in sorted(nets) for d, a, b in near_pairs(pads_of(rt, n)) if not (is_ring(a[0]) and is_ring(b[0]))]
    done = {}
    for d, net, a, b in sorted(edges):
        if d < 0.05:
            continue
        branch = net in R.MAIN_PATH_PADS and not (R.is_main_path_pad(net, a[0], a[1]) and R.is_main_path_pad(net, b[0], b[1]))
        w = width_of(net, branch)
        ends = rt.accepter(net, a[2], b[2], False)
        for layer in ("F.Cu", "B.Cu"):
            if layer in a[3] and layer in b[3]:
                got = kit.best_path(rt.model, net, layer, a[2], b[2], w, reach=3.0,
                                    accept=lambda pts: kit.length(pts) <= DIRECT_MAX * d and ends(pts))
                if got:
                    rt.draw(net, layer, got[0], w)
                    done.setdefault(net, []).append("%s.%s-%s.%s" % (a[0], a[1], b[0], b[1]))
                    break
    return done


def rt_keepouts(board):
    """Rule-area outlines (antenna strip, hook and post keep-outs) as polygons."""
    out = []
    for z in board.Zones():
        if z.GetIsRuleArea():
            o = z.Outline()
            if o.OutlineCount():
                ch = o.COutline(0)
                out.append([(pcbnew.ToMM(ch.CPoint(i).x), pcbnew.ToMM(ch.CPoint(i).y)) for i in range(ch.PointCount())])
    return out


def main(src, dst, report=None):
    board = pcbnew.LoadBoard(src)
    stage0 = os.environ.get("STAGE", "B") == "0"
    rt = None if stage0 else Router(board)
    res = {}
    joined = {}

    def join_islands(net, w):
        """A net with direct tracks already on it: join its islands (a pad of the smallest one to the largest one)."""
        import repair                                    # repair imports this module

        out, dead = {"width": w, "ok": [], "failed": []}, set()
        while True:
            g = repair.Graph(rt.model, net)
            isl = []
            for i in g.islands():
                names = [(g.pads[k][1], g.pads[k][2]) for kind, k in i if kind == "pad" and not g.pads[k][1].startswith("TP")]
                if names:
                    isl.append((len(i), sorted(names), i))
            isl.sort(key=lambda t: (-t[0], t[1]))
            todo = [t for t in isl[1:] if tuple(t[1]) not in dead]
            if not todo:
                break
            _, names, _i = todo[-1]
            allow = g.points(isl[0][2])
            for p in pads_of(rt, net):
                if (p[0], p[1]) in names:
                    how = rt.connect(net, p, w, allow=allow)
                    if how:
                        out["ok"].append("%s.%s %s" % (p[0], p[1], how))
                        break
            else:
                dead.add(tuple(names))
                out["failed"].append("%s.%s " % names[0])
        res[net] = out
        print(net, "ok", len(out["ok"]), "failed", out["failed"], flush=True)

    def run_net(net, branch=False, only=None):
        w = width_of(net, branch)
        if net in joined:
            join_islands(net, w)
            return
        pads = pads_of(rt, net)
        if only:
            pads = [p for p in pads if only(p)]
        done = connected_pads(rt, net)
        todo = [p for p in pads if (p[0], p[1]) not in done]
        if net in R.MAIN_PATH_PADS and not branch:
            todo = [p for p in todo if R.is_main_path_pad(net, p[0], p[1])]
        if not branch and net in R.MAIN_PATH_PADS:
            first = [p for p in pads if R.is_main_path_pad(net, p[0], p[1])]
            if first and len(done) == 0:
                todo = first[1:]          # the first main pad is the seed of the tree
        elif len(done) == 0 and todo:
            todo = todo[1:]
        out = {"width": w, "ok": [], "failed": []}
        # nearest-first to the growing tree
        pending = list(todo)
        while pending:
            tree = rt.targets(net)
            pending.sort(key=lambda p: min([math.hypot(t[0][0] - p[2][0], t[0][1] - p[2][1]) for t in tree if t[1] != "pad:%s.%s" % (p[0], p[1])] or [0]))
            p = pending.pop(0)
            how = rt.connect(net, p, w)
            (out["ok"] if how else out["failed"]).append("%s.%s %s" % (p[0], p[1], how or ""))
        res[net] = out
        print(net, "ok", len(out["ok"]), "failed", out["failed"], flush=True)

    stage = os.environ.get("STAGE", "B")
    tps = [(f.GetReference(), f, [p for p in f.Pads()][0].GetNetname()) for f in board.GetFootprints() if f.GetReference().startswith("TP")]
    if stage == "0":
        # test points leave the board while the rest is routed; fine-pitch pins get their stub and via
        for ref, f, net in tps:
            f.SetPosition(pcbnew.VECTOR2I(kit.mm(200 + 5 * int(ref[2:])), kit.mm(200)))
        rt = Router(board)
        esc = {"ok": [], "failed": []}
        for n, poly, ref, num, lay in list(rt.model.pads):
            if rt.escape_dir(ref, num) is None or not n or n.startswith("unconnected-") or n in ("/USB_DP", "/USB_DN"):
                continue
            if sum(1 for q in rt.model.pads if q[0] == n and not q[2].startswith("TP")) < 2:
                continue
            w = STUB if n in ("GND", "+5V") else width_of(n)
            (esc["ok"] if rt.escape(ref, num, n, w) else esc["failed"]).append("%s.%s %s" % (ref, num, n))
        for ref, num in EARLY_FANOUT:                  # ground pads that later nets would wall in
            n, c, poly = rt.model.pad(ref, num)
            if rt.fanout(n, ref, num, "F.Cu", center=c):
                esc["ok"].append("%s.%s %s early" % (ref, num, n))
            else:
                esc["failed"].append("%s.%s %s early" % (ref, num, n))
        res["escape"] = esc
        print("escape ok", len(esc["ok"]), "failed", esc["failed"], flush=True)
    elif stage == "C":
        def attempt(order):
            trial = pcbnew.LoadBoard(src)
            router = Router(trial)
            for poly in rt_keepouts(trial):
                router.model.keepouts.append(poly)
            fps = {f.GetReference(): f for f in trial.GetFootprints()}
            return trial, router.place_tps([(r, fps[r], fps[r].Pads()[0].GetNetname()) for r in order])

        board, res["tps"] = place_in_best_order([t[0] for t in sorted(tps, key=lambda t: int(t[0][2:]))], attempt)
        print("test points", res["tps"], flush=True)
    else:
        joined = join_near(rt)
        res["near"] = joined
        print("near pairs", sum(len(v) for v in joined.values()), flush=True)
        for net in KEY + ["/CC1", "/CC2"]:
            run_net(net)
        others = {}
        for n, poly, ref, num, lay in rt.model.pads:
            if n and n not in SKIP and n not in KEY and n not in ("/CC1", "/CC2") and not n.startswith("unconnected-") and (not is_ring(ref) or n.startswith("Net-(D")) and not ref.startswith("TP"):          # the LED data links the ring step did not draw (centre LEDs, ring ends) are routed here
                others.setdefault(n, []).append((sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4))
        order = net_order(others)
        for net in order:
            if len(others[net]) < 2:
                continue
            run_net(net, branch=net in R.MAIN_PATH_PADS)
        for net in R.MAIN_PATH_PADS:
            run_net(net, branch=True)
        fo = {"ok": 0, "failed": []}
        for net in ("GND", "+5V"):
            done = connected_pads(rt, net)
            for ref, num, c, lay in pads_of(rt, net):
                bottom = "B.Cu" in lay and "F.Cu" not in lay and "*.Cu" not in lay
                if is_ring(ref) or (ref, num) in done or "*.Cu" in lay or ("B.Cu" in lay and not bottom):
                    continue
                if rt.fanout(net, ref, num, "B.Cu" if bottom else "F.Cu", center=c):
                    fo["ok"] += 1
                elif rt.connect(net, (ref, num, c, lay), STUB):
                    fo["ok"] += 1
                else:
                    fo["failed"].append("%s %s.%s" % (net, ref, num))
        for ref, num, net, want in MULTI_VIA:
            got = rt.more_vias(net, ref, num, want)
            if got < want:
                fo["failed"].append("%s %s.%s: %d of %d vias" % (net, ref, num, got, want))
        res["fanout"] = fo
        print("fan-out ok", fo["ok"], "failed", fo["failed"], flush=True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    if report:
        json.dump(res, open(report, "w"), indent=1)
    bad = sum(len(v["failed"]) for v in res.values() if "failed" in v)
    print("total failed connections:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
