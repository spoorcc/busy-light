# SPDX-License-Identifier: Apache-2.0
"""Spike: deterministic simulated-annealing placer for the movable parts (pure Python, no KiCad needed).

Cost = half-perimeter wire length over the nets + a penalty on overlapping rectangles (same side) + rejection of
moves that leave the allowed region. Moves: shift, rotate by 90 degrees, flip to the other side. The random
generator is seeded, so the result is the same on every run with the same inputs.
Exploratory: pad positions are approximated by the rotated pad offsets; the real positions are checked
by the board tests afterwards.
"""
import math
import os
import random

# Placement grid in mm (env PLACE_GRID, default 0 = off): every part centre is rounded to it, so parts line up in rows and
# columns the way a hand layout does (layout experiment 2026-11-08, one change per batch).
GRID = float(os.environ.get("PLACE_GRID", "0"))


def snap(v, grid=None):
    """Round v to the grid (mm); a grid of 0 leaves it unchanged."""
    g = GRID if grid is None else grid
    return round(v / g) * g if g > 0 else v

# Lowest overlap weight used by cost_of (plan 06 T13): with the early annealing weight (2.0) a small overlap cost less
# than a longer wire, so the placer accepted overlaps. The schedule pen0..pen1 in run() is unchanged.
OVERLAP_PEN_FLOOR = 2000.0
# Cost per mm of centre distance beyond a proximity rule (ADR-0016 layout rules); the floor above leaves the annealer
# too stiff to meet the rules by chance, so the rules are part of the cost as well as the seed accept check.
# PLACE_RULE_PEN overrides it for one experiment batch (RV-019 pass 3, S4); unset it is the ADR-0016 value 40.
RULE_PEN = float(os.environ.get("PLACE_RULE_PEN", "40"))
# Layout experiment ring12 (default 0 = off, one change per batch): BLOCK_W is the cost per mm that a member of a functional
# block sits beyond its radius from the block anchor; ORIENT_W is the cost per like part (same family) that points along
# the other axis; twins (mirror-image parts of the two switch circuits) must match in rotation and side, at double weight.
BLOCK_W = float(os.environ.get("PLACE_BLOCKS", "0"))
ORIENT_W = float(os.environ.get("PLACE_ORIENT", "0"))
# Ring13 (default 0 = off): strict families (ICs of one kind) also match in rotation and side, ORIENT_W per differing member;
# ROW_W is the cost per mm that a member of a row (the test points) is off the line (row or column) of each other member.
ROW_W = float(os.environ.get("PLACE_ROWS", "0"))


def rot_xy(dx, dy, rot):
    """KiCad rotation by `rot` degrees (multiples of 90), counter-clockwise on screen with y down."""
    r = rot % 360
    if r == 0:
        return dx, dy
    if r == 90:
        return dy, -dx
    if r == 180:
        return -dx, -dy
    return -dy, dx


class Placer:
    def __init__(self, parts, nets, fixed_pins, fixed_rects, region_ok, margin=0.3, seed=1, weights=None, rules=(),
                 blocks=(), families=(), twins=(), strict_families=(), rows=(), band_rects=()):
        """parts: {ref: {'w','h','pads':{num:(dx,dy) from the rect centre}, 'sides':'FB'|'F'|'B',
        'band_pads': [(dx0, dy0, dx1, dy1), ...] (optional: the pad rectangles that the band excludes)}}.
        band_rects: rectangles (x0, y0, x1, y1) in this frame that no band pad may overlap, on either side (plan 11 S3:
        the antenna strip grown by 3.0 mm; a +3V3 pad edge may not come closer than 3.0 mm to the strip).
        nets: {name: [(ref, pad)]}; fixed_pins: {(ref, pad): (x, y)}; fixed_rects: [(side, x0, y0, x1, y1)].
        region_ok(side, x0, y0, x1, y1) -> bool."""
        self.parts, self.nets, self.fixed_pins = parts, nets, fixed_pins
        self.fixed_rects, self.region_ok, self.margin = fixed_rects, region_ok, margin
        self.rng = random.Random(seed)
        self.rules = tuple(rules)       # (ref, ref or ((x, y), ...) of a fixed part, limit mm): cost RULE_PEN per mm beyond
        self.weights = weights or {}     # net name -> factor on the half-perimeter wire length (default 1)
        self.blocks = tuple(blocks)     # (anchor, member, radius mm)
        self.families = tuple(tuple(f) for f in families)      # tuples of refs that should share one orientation
        self.twins = tuple(twins)       # pairs of refs that should match exactly
        self.strict_families = tuple(tuple(f) for f in strict_families)   # refs that match in rotation and side
        self.rows = tuple(tuple(r) for r in rows)         # refs that should line up with each other
        self.band_rects = tuple(tuple(r) for r in band_rects)
        self.refs = sorted(parts)
        self.state = {}
        self.net_of = {}
        for n, nodes in nets.items():
            for ref, pad in nodes:
                self.net_of.setdefault(ref, set()).add(n)
        self.net_of = {r: sorted(v) for r, v in self.net_of.items()}      # fixed order: the float sums must not depend on hash seeds

    # ---- geometry
    def rect(self, ref, st):
        x, y, rot, side = st
        p = self.parts[ref]
        w, h = (p["w"], p["h"]) if rot % 180 == 0 else (p["h"], p["w"])
        return (x - w / 2 - self.margin, y - h / 2 - self.margin, x + w / 2 + self.margin, y + h / 2 + self.margin)

    def pad_xy(self, ref, pad, st):
        x, y, rot, side = st
        dx, dy = self.parts[ref]["pads"][pad]
        if side == "B":
            dx = -dx
        rx, ry = rot_xy(dx, dy, rot)
        return x + rx, y + ry

    def net_hpwl(self, name):
        xs, ys = [], []
        for ref, pad in self.nets[name]:
            if ref in self.state:
                px, py = self.pad_xy(ref, pad, self.state[ref])
            elif (ref, pad) in self.fixed_pins:
                px, py = self.fixed_pins[(ref, pad)]
            else:
                continue
            xs.append(px)
            ys.append(py)
        if len(xs) < 2:
            return 0.0
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    @staticmethod
    def overlap(a, b):
        w = min(a[2], b[2]) - max(a[0], b[0])
        h = min(a[3], b[3]) - max(a[1], b[1])
        return w * h if w > 0 and h > 0 else 0.0

    def part_overlap(self, ref, st, skip=None):
        r = self.rect(ref, st)
        side = st[3]
        tot = 0.0
        for o in self.refs:
            if o == ref or o == skip or o not in self.state:
                continue
            ost = self.state[o]
            if ost[3] != side:
                continue
            tot += self.overlap(r, self.rect(o, ost))
        for fs, x0, y0, x1, y1 in self.fixed_rects:
            if fs == side:
                tot += self.overlap(r, (x0, y0, x1, y1))
        return tot

    def band_hit(self, ref, st):
        """True when a band pad of the part overlaps a band rectangle in the state `st` (mirrored on the bottom side, then
        rotated, as `pad_xy` does for a pad centre)."""
        x, y, rot, side = st
        for dx0, dy0, dx1, dy1 in self.parts[ref].get("band_pads", ()):
            if side == "B":
                dx0, dx1 = -dx1, -dx0
            pts = [rot_xy(dx, dy, rot) for dx in (dx0, dx1) for dy in (dy0, dy1)]
            r = (x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts),
                 y + max(p[1] for p in pts))
            if any(self.overlap(r, b) > 0.0 for b in self.band_rects):
                return True
        return False

    def legal(self, ref, st):
        r = self.rect(ref, st)
        return (st[3] in self.parts[ref].get("sides", "FB") and self.region_ok(st[3], *r)
                and not (self.band_rects and self.band_hit(ref, st)))

    def cost_of(self, ref, st, pen):
        c = 0.0
        for n in self.net_of.get(ref, ()):
            c += self.weights.get(n, 1.0) * self.net_hpwl(n)
        for a, b, lim in self.rules:
            if isinstance(b, tuple):                # fixed partner: the nearest of its points (plan 08 input path)
                if ref == a:
                    c += RULE_PEN * max(0.0, min(math.hypot(st[0] - px, st[1] - py) for px, py in b) - lim)
                continue
            if ref not in (a, b):
                continue
            o = self.state.get(b if ref == a else a)
            if o is not None:
                c += RULE_PEN * max(0.0, math.hypot(st[0] - o[0], st[1] - o[1]) - lim)
        if BLOCK_W > 0:
            for a, m, rad in self.blocks:
                if ref not in (a, m):
                    continue
                o = self.state.get(m if ref == a else a)
                if o is not None:
                    c += BLOCK_W * max(0.0, math.hypot(st[0] - o[0], st[1] - o[1]) - rad)
        if ORIENT_W > 0:
            for fam in self.families:
                if ref in fam:
                    c += ORIENT_W * sum(1 for o in fam if o != ref and o in self.state and self.state[o][2] % 180 != st[2] % 180)
            for fam in self.strict_families:
                if ref in fam:
                    c += ORIENT_W * sum(1 for o in fam if o != ref and o in self.state
                                        and (self.state[o][2] % 360 != st[2] % 360 or self.state[o][3] != st[3]))
            for a, b in self.twins:
                if ref in (a, b):
                    o = self.state.get(b if ref == a else a)
                    if o is not None and (o[2] % 360 != st[2] % 360 or o[3] != st[3]):
                        c += 2.0 * ORIENT_W
        if ROW_W > 0:
            for row in self.rows:
                if ref in row:
                    c += ROW_W * sum(min(abs(st[0] - self.state[o][0]), abs(st[1] - self.state[o][1]))
                                     for o in row if o != ref and o in self.state)
        return c + max(pen, OVERLAP_PEN_FLOOR) * self.part_overlap(ref, st)

    # ---- annealing
    def init_state(self):
        for ref in self.refs:
            sides = self.parts[ref].get("sides", "FB")
            for _ in range(5000):
                st = (snap(self.rng.uniform(-17, 30)), snap(self.rng.uniform(-17, 17)), 90 * self.rng.randrange(4),
                      sides[self.rng.randrange(len(sides))])
                if self.legal(ref, st):
                    self.state[ref] = st
                    break
            else:
                raise RuntimeError("no legal start for " + ref)

    def run(self, iters=200000, t0=6.0, t1=0.02, pen0=2.0, pen1=60.0):
        self.init_state()
        for it in range(iters):
            f = it / iters
            temp = t0 * (t1 / t0) ** f
            pen = pen0 * (pen1 / pen0) ** f
            sig = max(0.25, 5.0 * (1 - f))
            ref = self.refs[self.rng.randrange(len(self.refs))]
            old = self.state[ref]
            u = self.rng.random()
            x, y, rot, side = old
            sides = self.parts[ref].get("sides", "FB")
            if u < 0.70:
                new = (snap(x + self.rng.gauss(0, sig)), snap(y + self.rng.gauss(0, sig)), rot, side)
            elif u < 0.85:
                new = (x, y, (rot + 90 * self.rng.choice((1, 2, 3))) % 360, side)
            elif u < 0.93 and len(sides) > 1:
                new = (x, y, rot, "B" if side == "F" else "F")
            else:
                new = (snap(self.rng.uniform(-17, 30)), snap(self.rng.uniform(-17, 17)), rot, side)
            if not self.legal(ref, new):
                continue
            c_old = self.cost_of(ref, old, pen)
            self.state[ref] = new
            c_new = self.cost_of(ref, new, pen)
            d = c_new - c_old
            if d > 0 and self.rng.random() >= math.exp(-d / temp):
                self.state[ref] = old
        return self.state

    def total_overlap(self):
        tot = 0.0
        for i, a in enumerate(self.refs):
            tot += self.part_overlap(a, self.state[a], skip=None) / 2.0
        return tot

    def total_hpwl(self):
        return sum(self.net_hpwl(n) for n in self.nets)


def place(parts, nets, fixed_pins, fixed_rects, region_ok, seeds=range(1, 9), iters=200000, margin=0.3, accept=None,
          weights=None, rules=(), blocks=(), families=(), twins=(), strict_families=(), rows=(), misses=None,
          band_rects=()):
    """Run the annealer for successive seeds; return the first overlap-free result that accept(state) allows
    (else the best), with (state, seed, hpwl, overlap). The best is the one with the least overlap, then (when `misses`, a
    function state -> number of missed rules, is given) the fewest rule misses, then the shortest wire (RV-019 pass 3, S4)."""
    best = None
    for s in seeds:
        pl = Placer(parts, nets, fixed_pins, fixed_rects, region_ok, margin=margin, seed=s, weights=weights, rules=rules,
                    blocks=blocks, families=families, twins=twins,
                    strict_families=strict_families, rows=rows, band_rects=band_rects)
        pl.run(iters=iters)
        ov, wl = pl.total_overlap(), pl.total_hpwl()
        key = (0.0 if ov < 1e-9 else ov, misses(pl.state) if misses else 0, wl)
        if best is None or key < best[4]:
            best = (dict(pl.state), s, wl, ov, key)
        if ov < 1e-9 and (accept is None or accept(pl.state)):
            return dict(pl.state), s, wl, ov
    return best[:4]
