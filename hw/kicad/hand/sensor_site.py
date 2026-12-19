# SPDX-License-Identifier: Apache-2.0
"""Plan 30 step 4 (HW-011): a site for the orientation sensor U17 with a clear escape from every pad.

The search reads the pre-routing board (the placed input of the hand flow, `in.kicad_pcb`), so the copper and pads of the
other parts are the ones the router sees. A candidate centre is accepted when
  - the sensor body keeps the clearance from the copper and pads of the other nets;
  - every connected pad of the sensor has a via spot v at 0.6 to 1.0 mm from it whose via disc keeps the clearance
    from the other nets, and whose straight leg (pad to v) keeps the clearance too.
Among the accepted centres the one nearest the module's GPIO pads wins. The clearances are the kit's (CL = 0.16 mm,
via 0.6 mm, signal track 0.2 mm). The check is a geometric proxy of kit.best_path (no 45 degree paths): a pass says a
via escape exists; the routing run still decides.

Usage: python3 sensor_site.py <in.kicad_pcb>   (prints the best centre and the number of accepted centres)
"""

from __future__ import annotations

import math
import sys

CL = 0.16            # clearance of the kit (R.CLEARANCE + margin)
VIA_R = 0.3          # via radius (0.6 mm pad)
SIG_HALF = 0.1       # half width of a signal track
BODY_HALF = 1.295    # half size of the LGA-12 (2 x 2 mm body plus its courtyard margin, rotated square)
ROT_DEG = -24.5      # the axis of D111 (plan 30 section 4.6)
RING_C = (40.0, 40.0)
GPIO_PADS = ((27.404, 40.0), (27.404, 44.0), (22.504, 45.9))  # U9 pads 18, 13, 6
# pad number: (offset at rotation 0, mm), net (None = not connected)
PADS = {
    "1": ((0.066, -1.068), "/I2C_SCL"), "2": ((-0.312, -0.739), "+3V3"), "3": ((-0.689, -0.411), "GND"),
    "4": ((-1.066, -0.083), "/I2C_SDA"), "5": ((-0.739, 0.312), "GND"), "6": ((-0.411, 0.689), "GND"),
    "7": ((-0.066, 1.068), "GND"), "8": ((0.312, 0.739), "GND"), "9": ((0.689, 0.411), "+3V3"),
    "10": ((1.066, 0.083), "+3V3"), "11": ((0.739, -0.312), None), "12": ((0.411, -0.689), "/ORI_INT1"),
}
PAD_HALF = 0.19      # half of the 0.375 mm pad


def rot_pt(dx, dy, deg):
    t = math.radians(deg)
    return (dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t))


def seg_pt_dist(a, b, p):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy)


def seg_seg_dist(a, b, c, d):
    if _cross(a, b, c, d):
        return 0.0
    return min(seg_pt_dist(a, b, c), seg_pt_dist(a, b, d), seg_pt_dist(c, d, a), seg_pt_dist(c, d, b))


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def load(path):
    import pcbnew
    M = 1e6
    board = pcbnew.LoadBoard(path)
    segs, pads = [], []
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            segs.append((net, (p.x / M, p.y / M), (p.x / M, p.y / M), VIA_R))
        else:
            s, e = t.GetStart(), t.GetEnd()
            segs.append((net, (s.x / M, s.y / M), (e.x / M, e.y / M), t.GetWidth() / 2 / M))
    for fp in board.GetFootprints():
        if fp.GetReference() == "U17":
            continue
        for p in fp.Pads():
            q = p.GetPosition()
            sz = p.GetSize()
            pads.append((p.GetNetname(), (q.x / M, q.y / M), max(sz.x, sz.y) / 2 / M))
    return segs, pads


def clear_of_copper(pt, net, segs, pads, need_r):
    """True when a disc of radius need_r at pt keeps CL from every copper of another net (pads and tracks)."""
    for n, a, b, w in segs:
        if n == net:
            continue
        if seg_pt_dist(a, b, pt) < need_r + w + CL:
            return False
    for n, q, h in pads:
        if n == net:
            continue
        if math.hypot(pt[0] - q[0], pt[1] - q[1]) < need_r + h + CL:
            return False
    return True


def leg_clear(p, v, net, segs, pads, w=SIG_HALF):
    for n, a, b, ww in segs:
        if n == net:
            continue
        if seg_seg_dist(p, v, a, b) < w + ww + CL:
            return False
    for n, q, h in pads:
        if n == net:
            continue
        if seg_pt_dist(p, v, q) < w + h + CL:
            return False
    return True


def body_clear(c, segs, pads):
    """The square body (rotated ROT_DEG) keeps CL from the copper of every net."""
    corners = [rot_pt(sx * BODY_HALF, sy * BODY_HALF, ROT_DEG) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    corners = [(c[0] + x, c[1] + y) for x, y in corners]
    for n, a, b, w in segs:
        for t in range(0, 11):
            p = (a[0] + (b[0] - a[0]) * t / 10, a[1] + (b[1] - a[1]) * t / 10)
            if _inside(p, corners) or min(seg_pt_dist(corners[i], corners[(i + 1) % 4], p) for i in range(4)) < w + CL:
                return False
    for n, q, h in pads:
        if _inside(q, corners) or min(seg_pt_dist(corners[i], corners[(i + 1) % 4], q) for i in range(4)) < h + CL:
            return False
    return True


def _inside(p, poly):
    x, y = p
    inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def escapes(c, segs, pads):
    """For each connected pad: a via spot with a clear leg, or None."""
    out = {}
    for num, ((dx, dy), net) in PADS.items():
        if net is None:
            continue
        rx, ry = rot_pt(dx, dy, ROT_DEG)
        p = (c[0] + rx, c[1] + ry)
        found = None
        for r in (0.6, 0.7, 0.8, 0.9, 1.0):
            for k in range(16):
                a = math.radians(k * 22.5)
                v = (p[0] + r * math.cos(a), p[1] + r * math.sin(a))
                if not clear_of_copper(v, net, segs, pads, VIA_R):
                    continue
                if not leg_clear(p, v, net, segs, pads):
                    continue
                found = v
                break
            if found:
                break
        out[num] = found
    return out


def search(path):
    segs, pads = load(path)
    ok = []
    x = 24.0
    while x <= 36.0:
        y = 30.0
        while y <= 52.0:
            c = (x, y)
            if math.hypot(x - RING_C[0], y - RING_C[1]) < 21.0 and body_clear(c, segs, pads):
                esc = escapes(c, segs, pads)
                if all(v is not None for v in esc.values()):
                    score = min(math.hypot(x - g[0], y - g[1]) for g in GPIO_PADS)
                    ok.append((round(score, 2), x, y))
            y += 0.25
        x += 0.25
    ok.sort()
    return ok


if __name__ == "__main__":
    res = search(sys.argv[1])
    print("accepted centres:", len(res))
    for r in res[:10]:
        print("  dist to GPIO pads %.2f at (%.2f, %.2f)" % (r[0], r[1], r[2]))
