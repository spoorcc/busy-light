# SPDX-License-Identifier: Apache-2.0
"""USB data pair router (plan 22 S3 item 5, RQ-05 and RQ-06 of scripts/hwq).

Usage: python3 pcb_usb_pair.py <placed.kicad_pcb> <out.kicad_pcb>   (exit 0 pair routed, 1 no pair within the limits, 2 usage)

D+ and D- (`pcb_rules.USB_PAIR`) get, in this order:
1. The J1 ties. The two J1 pads of a line are tied through their through-hole pads (A6 to B6, A7 to B7). The pad rows of the GCT
   USB4085 (A6, A7 above; B7, B6 below) make the two ties cross, so they cannot lie on one layer: D+ ties on F.Cu and D- on B.Cu
   (`pcb_rules.USB_TIE_LAYER`), each as a 45 degree path (`pcb_rules.octilinear`). The ties count in the length and the layer set of
   their line.
2. The first hop from the J1 exit pad (A6, A7) to the pad of the ESD part (U16) on that net: from the through-hole pad on B.Cu, a
   via beside the part, F.Cu to the pad (the A* grid search of `pcb_fix.Fixer`, outer layers only, 45 degree steps). Both lines
   have the same shape by construction: the same layers and one via each.
3. The second hop from the ESD part to the module pad (U9) on F.Cu alone.
4. The skew of the two lines is corrected with 90 degree bumps on the shorter line (`lengthen`), when it is above `SKEW_LIMIT`.
The result is checked against the three limits of RQ-06 (skew, via count, layer set); the order of the two lines is tried both
ways, and the script exits 1 when neither meets them (`run_pcb.sh` then sets STATUS=1: the run is not picked). The tracks are
locked by `pcb_dsn.py lock` before the router runs. No impedance control is claimed: the gap to the other line is whatever the
grid search leaves (no 90 ohm figure is verified for this stack-up).
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pcbnew

import pcb_fix as F
import pcb_full as P
import pcb_rules as R

SKEW_LIMIT = 0.5          # mm, thresholds.skew_max_mm of scripts/hwq (RQ-06); test_pcb_usb_pair.py keeps them equal
SKEW_TARGET = 0.25        # mm: the bumps aim below the limit
_REMOVED = []
WIDTH = R.MIN_TRACK       # the neck width: a tie of the net class width (0.2 mm) does not fit between the pads of J1
SIGHTS = (F.SIGHT, 0.05, 0.04, 0.03, 0.02, 0.01, 0.0)   # grid margins to try, in this order (pcb_fix.Fixer.route `sight`); steps of 0.01 mm
# because the grid is 0.05 mm: a margin that is too small put a via 0.5 mm from the other line's track, 0.025 mm short (plan 22 S5)
OUTER = ("F.Cu", "B.Cu")
J1, ESD, MODULE = "J1", "U16", "U9"
LAYER_ID = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}


class PairError(Exception):
    """The pair cannot be routed within the limits."""


def _mm(v):
    return pcbnew.ToMM(v)


def pad_xy(board, ref, number=None, net=None):
    """(x, y) in mm of pad `number` of `ref`, or of its first pad on `net`; PairError when it is not on the board."""
    fp = board.FindFootprintByReference(ref)
    if fp is not None:
        for p in fp.Pads():
            if (number is None or p.GetNumber() == number) and (net is None or p.GetNetname() == net):
                return (_mm(p.GetPosition().x), _mm(p.GetPosition().y))
    raise PairError("no pad %s of %s on net %s" % (number, ref, net))


def seg_length(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def add_track(board, net, layer, a, b, width=WIDTH):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P.vec(*a))
    t.SetEnd(P.vec(*b))
    t.SetWidth(P.mm(width))
    t.SetLayer(LAYER_ID[layer])
    t.SetNet(board.GetNetsByName()[net])
    t.SetUuid(P.det_uuid("usbpair:%s:%s:%.4f:%.4f:%.4f:%.4f" % (net, layer, a[0], a[1], b[0], b[1])))
    board.Add(t)
    return t


def _point_segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def j1_ties(board):
    """Add the two ties of J1. Returns {net: [points]} (the path from the exit pad to the other pad). The bend order is the first of
    the two (diagonal first, axis first) that keeps the clearance to the other pads of J1; PairError when neither does."""
    fp = board.FindFootprintByReference(J1)
    if fp is None:
        raise PairError("no J1 on the board")
    pads = [(p.GetNetname(), (_mm(p.GetPosition().x), _mm(p.GetPosition().y)), max(_mm(p.GetSize().x), _mm(p.GetSize().y)) / 2)
            for p in fp.Pads()]
    out = {}
    for net in R.USB_PAIR:
        a_num, b_num = R.USB_J1_PADS[net]
        a, b = pad_xy(board, J1, a_num), pad_xy(board, J1, b_num)
        for bend_first in (True, False):
            pts = R.octilinear(a, b, bend_first)
            clear = all(_point_segment_distance(c, p, q) >= r + WIDTH / 2 + R.CLEARANCE + 0.01
                        for n, c, r in pads if n != net for p, q in zip(pts, pts[1:]))
            if clear and R.corners_ok(pts):
                break
        else:
            raise PairError("no tie of %s between %s and %s keeps the clearance to the other J1 pads" % (net, a_num, b_num))
        layer = R.USB_TIE_LAYER[net]
        for p, q in zip(pts, pts[1:]):
            add_track(board, net, layer, p, q)
        out[net] = pts
    return out


def route_hops(board, order):
    """Add the two hops of both lines, line by line in `order`: J1 exit pad (B.Cu) to the ESD pad (F.Cu), then ESD pad to the module
    pad (F.Cu only). PairError when a hop finds no path."""
    fx = F.Fixer(board)
    for net in order:
        j1 = pad_xy(board, J1, R.USB_J1_PADS[net][0])
        esd, mod = pad_xy(board, ESD, net=net), pad_xy(board, MODULE, net=net)
        for (p0, l0, p1, l1, only) in ((j1, "B.Cu", esd, "F.Cu", OUTER), (esd, "F.Cu", mod, "F.Cu", ("F.Cu",))):
            fx.only = list(only)
            path = None
            for sight in SIGHTS:                         # the 0.5 mm pitch of the ESD pads leaves 0.3 mm to the next pad: the grid
                path = (fx.route(net, p0, l0, p1, l1, WIDTH, sight=sight)          # margin is narrowed step by step, the DRC decides
                        or fx.route(net, p0, l0, p1, l1, WIDTH, sight=sight, window=2 * F.WINDOW))
                if path is not None:
                    break
            if path is None:
                raise PairError("no path for %s from %s to %s" % (net, p0, p1))
            fx.commit(net, path, p0, p1, WIDTH)
    return fx


def measure(board):
    """{net: (length mm, via count, layer set)} of the pair nets (all tracks and vias of the net, ties included)."""
    out = {}
    items = list(board.GetTracks())
    for net in R.USB_PAIR:
        length, vias, layers = 0.0, 0, set()
        for t in items:
            if t.GetNetname() != net:
                continue
            if t.GetClass() == "PCB_VIA":
                vias += 1
            else:
                length += _mm(t.GetLength())
                layers.add(board.GetLayerName(t.GetLayer()))
        out[net] = (length, vias, frozenset(layers))
    return out


def check(board):
    """Problems of the pair against the three RQ-06 limits, as a list of strings (empty when met)."""
    (lp, vp, sp), (ln, vn, sn) = (measure(board)[n] for n in R.USB_PAIR)
    out = []
    if abs(lp - ln) > SKEW_LIMIT:
        out.append("length skew %.2f mm, at most %g mm" % (abs(lp - ln), SKEW_LIMIT))
    if vp != vn:
        out.append("via count %d against %d" % (vp, vn))
    if sp != sn:
        out.append("layers %s against %s" % (sorted(sp), sorted(sn)))
    return out


def _clear(fx, layer, a, b, width, net):
    """True when the segment keeps the clearance to the copper of other nets on `layer` and stays inside the board."""
    nid = fx.nets[net]
    r = R.CLEARANCE + width / 2 + F.SIGHT
    n = int(math.ceil(r / F.RES))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    disc = (xx * xx + yy * yy) * F.RES * F.RES <= r * r
    inside = fx.inside_mask(R.EDGE_CLEARANCE + width / 2)
    for x, y in F.seg_points(a[0], a[1], b[0], b[1], F.RES / 2):
        ix, iy = fx.cell(x, y)
        if not (n <= ix < fx.nx - n and n <= iy < fx.ny - n) or not inside[iy, ix] or fx.hard[layer][iy, ix]:
            return False
        win = fx.cu[layer][iy - n:iy + n + 1, ix - n:ix + n + 1]
        if ((win != 0) & (win != nid) & disc).any():
            return False
    return True


def bump(a, b, ell, side):
    """The path that replaces the straight segment a-b by a triangle bump of leg length `ell` on `side` (+1 or -1), in the middle of
    the segment: two legs at 45 degrees to the segment and at 90 degrees to each other. Adds `ell * (2 - sqrt 2)` to the length."""
    L = seg_length(a, b)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (-u[1] * side, u[0] * side)
    half = ell / math.sqrt(2)                           # advance and height of each leg
    s = (L - 2 * half) / 2
    p1 = (a[0] + u[0] * s, a[1] + u[1] * s)
    apex = (p1[0] + (u[0] + n[0]) * half, p1[1] + (u[1] + n[1]) * half)
    p2 = (apex[0] + (u[0] - n[0]) * half, apex[1] + (u[1] - n[1]) * half)
    return [a, p1, apex, p2, b]


def _candidates(board, net):
    """The straight segments of the line `net` that a bump may replace, longest first: (length, track, layer name, a, b); the J1 ties
    and locked tracks are left out."""
    out = []
    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.IsLocked():
            continue
        lay = board.GetLayerName(t.GetLayer())
        a, b = (_mm(t.GetStart().x), _mm(t.GetStart().y)), (_mm(t.GetEnd().x), _mm(t.GetEnd().y))
        if lay == R.USB_TIE_LAYER[net] and seg_length(a, b) < 2.0 and _near_j1(board, a, b):
            continue                                       # a tie
        out.append((seg_length(a, b), t, lay, a, b))
    return sorted(out, key=lambda c: -c[0])


BUMP_LEGS = (12.0, 8.0, 6.0, 4.0, 3.0, 2.0, 1.5, 1.0, 0.7, 0.5, 0.35)       # leg lengths tried, largest first (mm)


def lengthen(board, fx, net, extra):
    """Add `extra` mm to the line `net` with 90 degree bumps (a meander when one bump is not enough): each pass takes the longest
    straight segments, tries the legs of BUMP_LEGS (and the one that adds just what is missing) on both sides, and keeps the first
    that fits. Returns the length added (less than `extra` when the room ran out)."""
    added = 0.0
    for _ in range(40):
        need = extra - added
        if need < 0.02:
            break
        progress = False
        for L, t, lay, a, b in _candidates(board, net):
            ell_need = need / (2 - math.sqrt(2))
            for ell in sorted({min(ell_need, e) for e in BUMP_LEGS if e <= max(ell_need, 0.35)} | {ell_need}, reverse=True):
                if ell < 0.2 or ell * math.sqrt(2) > L - 0.6:
                    continue
                for side in (1, -1):
                    pts = bump(a, b, ell, side)
                    if R.corners_ok([a] + pts[1:-1] + [b]) and all(_clear(fx, lay, p, q, WIDTH, net) for p, q in zip(pts[1:], pts[2:-1])):
                        board.Remove(t)
                        _REMOVED.append(t)                 # a removed item stays referenced (the Python wrapper would free it twice)
                        for p, q in zip(pts, pts[1:]):
                            add_track(board, net, lay, p, q)
                            fx.stamp_seg(fx.cu[lay], p[0], p[1], q[0], q[1], WIDTH, fx.nets[net])
                        added += ell * (2 - math.sqrt(2))
                        progress = True
                        break
                if progress:
                    break
            if progress:
                break
        if not progress:
            break
    return added


def _near_j1(board, a, b):
    c = pad_xy(board, J1, R.USB_J1_PADS[R.USB_PAIR[0]][0])
    return min(_point_segment_distance(c, a, b), seg_length(c, a)) < 3.0


def clearance_problems(board):
    """Copper of the pair that is closer than the clearance to copper of another net on the same layer (tracks, vias and pads), as a
    list of strings. The clean-up rounds rip up a run at a clearance finding, and a pair that is ripped up is no longer matched
    (plan 22 S5), so a pair with a finding here is the second choice of `build`."""
    clear = int(round((R.CLEARANCE - 0.001) * 1e6))
    items = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    out = []
    for t in items:
        if t.GetNetname() not in R.USB_PAIR:
            continue
        for lid in [x for x in (pcbnew.F_Cu, pcbnew.B_Cu) if t.IsOnLayer(x)]:
            sh = F.item_shape(t, lid)
            for o in items:
                if o is not t and o.GetNetname() != t.GetNetname() and o.IsOnLayer(lid):
                    if sh.Collide(F.item_shape(o, lid), clear):
                        out.append("%s %s too close to %s" % (t.GetNetname(), t.GetClass(), o.GetNetname()))
            for p in pads:
                if p.GetNetname() != t.GetNetname() and p.IsOnLayer(lid) and sh.Collide(p.GetEffectiveShape(lid), clear):
                    out.append("%s %s too close to pad %s" % (t.GetNetname(), t.GetClass(), p.GetNetname()))
    return out


def build(src, dst):
    """Route the pair on the placed board `src` and save it as `dst`. Returns the report; raises PairError. The first order that
    meets the RQ-06 limits and keeps the clearance is used; when none keeps the clearance, the first that meets the limits."""
    last, second = None, None
    for order in (R.USB_PAIR, tuple(reversed(R.USB_PAIR))):
        board = pcbnew.LoadBoard(src)
        try:
            ties = j1_ties(board)
            fx = route_hops(board, order)
            m = measure(board)
            skew = abs(m[R.USB_PAIR[0]][0] - m[R.USB_PAIR[1]][0])
            if skew > SKEW_LIMIT:
                short = min(R.USB_PAIR, key=lambda n: m[n][0])
                lengthen(board, fx, short, skew - 0.0)
            problems = check(board)
        except PairError as exc:
            last = str(exc)
            continue
        if not problems:
            m = measure(board)
            rep = {"order": list(order), "ties": {n: len(p) - 1 for n, p in ties.items()},
                   "length_mm": {n: round(m[n][0], 3) for n in R.USB_PAIR}, "vias": {n: m[n][1] for n in R.USB_PAIR},
                   "layers": {n: sorted(m[n][2]) for n in R.USB_PAIR}, "skew_mm": round(abs(m[R.USB_PAIR[0]][0] - m[R.USB_PAIR[1]][0]), 3)}
            close = clearance_problems(board)
            if not close:
                pcbnew.SaveBoard(dst, board)
                P.normalise_uuids(dst)
                return rep
            if second is None:
                rep["clearance_problems"] = len(close)
                second = (board, rep)
            last = "; ".join(close[:3])
            continue
        last = "; ".join(problems)
    if second is not None:
        pcbnew.SaveBoard(dst, second[0])
        P.normalise_uuids(dst)
        return second[1]
    raise PairError(last or "no pair")


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    import json
    try:
        print(json.dumps(build(argv[0], argv[1]), sort_keys=True))
    except PairError as exc:
        print("USB pair not routed: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
