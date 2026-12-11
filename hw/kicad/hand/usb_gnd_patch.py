# SPDX-License-Identifier: Apache-2.0
"""GND patch on In2 under the B.Cu part of the USB pair, and GND return vias (plan 24, owner decisions P24-D1 and P24-D4; HW-025).

Usage: python3 usb_gnd_patch.py <in.kicad_pcb> <out.kicad_pcb> [report.json] [--final]   (--final: remove the no-via rule areas)
The B.Cu tracks of the nets /USB_DP and /USB_DN lie next to the In2 plane, which is +5V. This step adds one GND zone on In2 (higher
priority than the +5V zone) that covers every such track with a margin, and one GND via beside every layer-change via of the pair
(HW-025: within 2 mm). Only polygons and vias are written; fill the zones afterwards (fill_zones.py)."""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))

import pcbnew  # noqa: E402

import kit  # noqa: E402
import route_all as RA  # noqa: E402

PAIR = ("USB_DP", "USB_DN")
MARGIN = 0.8          # mm of patch beyond the track edge (about 4 times the 0.21 mm to the plane)
RETURN_MAX = 2.0      # mm, HW-025
PRIO = 20


def mm(v):
    return pcbnew.FromMM(v)


def fm(v):
    return pcbnew.ToMM(v)


def is_pair(n):
    return n.lstrip("/") in PAIR


def seg_poly(a, b, half):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy * half, ux * half
    ex, ey = ux * half, uy * half
    return [(a[0] - ex + nx, a[1] - ey + ny), (b[0] + ex + nx, b[1] + ey + ny), (b[0] + ex - nx, b[1] + ey - ny), (a[0] - ex - nx, a[1] - ey - ny)]


def convex_hull(pts):
    pts = sorted(set((round(x, 4), round(y, 4)) for x, y in pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def poly_area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def place_returns(board, vias, segs, inside=True):
    """One GND via within RETURN_MAX of each pair via that has none yet (HW-025), as near as the clearances allow."""
    rt = RA.Router(board)
    m = rt.model
    placed = []
    gnd = [c for n, c, d, dr in m.vias if n == "GND"]
    for v in vias:
        have = [c for c in gnd if 0 < math.hypot(c[0] - v[0], c[1] - v[1]) <= RETURN_MAX]
        if have:
            placed.append({"for": v, "gnd_via": have[0], "distance": round(math.hypot(have[0][0] - v[0], have[0][1] - v[1]), 2), "existing": True})
            continue
        cands = sorted(((v[0] + dx * 0.05, v[1] + dy * 0.05) for dx in range(-40, 41) for dy in range(-40, 41)), key=lambda c: math.hypot(c[0] - v[0], c[1] - v[1]))
        got = None
        for c in cands:
            d = math.hypot(c[0] - v[0], c[1] - v[1])
            if d < 0.8:
                continue
            if d > RETURN_MAX:
                break
            c = kit.r4(c)
            if m.via_gap("GND", c) < kit.CL + 0.02:
                continue
            if inside and not any(seg_dist(c, a_, b_) <= w / 2 + MARGIN for a_, b_, w in segs):
                continue
            got = c
            break
        placed.append({"for": v, "gnd_via": got, "distance": round(math.hypot(got[0] - v[0], got[1] - v[1]), 2) if got else None})
        if got:
            rt.via("GND", got)
    return placed


def reserve(src, dst, box):
    """Add the no-via rule area `box` = x0,y0,x1,y1 (mm) before the escapes are routed: the corridor of the B.Cu hop of the pair."""
    board = pcbnew.LoadBoard(src)
    x0, y0, x1, y1 = box
    nv = pcbnew.ZONE(board)
    nv.SetIsRuleArea(True)
    nv.SetZoneName("usb_novia_reserve")
    nv.SetLayerSet(pcbnew.LSET.AllCuMask())
    nv.SetDoNotAllowVias(True)
    nv.SetDoNotAllowTracks(False)
    nv.SetDoNotAllowPads(False)
    nv.SetDoNotAllowZoneFills(False)
    nv.SetDoNotAllowFootprints(False)
    o = nv.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(x), mm(y))
    board.Add(nv)
    pcbnew.SaveBoard(dst, board)
    print(json.dumps({"reserved": box}))
    sys.stdout.flush()
    os._exit(0)


def main(src, dst, report=None, final=False):
    board = pcbnew.LoadBoard(src)
    res = {}
    for z in [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "usb_novia_reserve"]:
        board.Remove(z)
    if final:                                              # remove the no-via rule areas; the patch zone and the vias stay
        gone = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith("usb_novia")]
        for z in gone:
            board.Remove(z)
        vs, sg = [], []
        for t in board.GetTracks():
            if not is_pair(t.GetNetname()):
                continue
            if t.GetClass() == "PCB_VIA":
                vs.append((fm(t.GetPosition().x), fm(t.GetPosition().y)))
            elif t.GetLayerName() == "B.Cu":
                sg.append(((fm(t.GetStart().x), fm(t.GetStart().y)), (fm(t.GetEnd().x), fm(t.GetEnd().y)), fm(t.GetWidth())))
        placed = place_returns(board, vs, sg, inside=False)
        pcbnew.SaveBoard(dst, board)
        print(json.dumps({"removed_rule_areas": len(gone), "return_vias": placed}, default=str))
        sys.stdout.flush()
        os._exit(0)
    segs, vias = [], []
    for t in board.GetTracks():
        if not is_pair(t.GetNetname()):
            continue
        if t.GetClass() == "PCB_VIA":
            vias.append((fm(t.GetPosition().x), fm(t.GetPosition().y)))
        elif t.GetLayerName() == "B.Cu":
            segs.append(((fm(t.GetStart().x), fm(t.GetStart().y)), (fm(t.GetEnd().x), fm(t.GetEnd().y)), fm(t.GetWidth())))
    res["bcu_pair_tracks"], res["pair_vias"] = len(segs), len(vias)
    if not segs:
        res["error"] = "no B.Cu pair track: nothing to cover"
        print(json.dumps(res))
        return 1
    pts = []
    for a, b, w in segs:
        pts += seg_poly(a, b, w / 2 + MARGIN)
    hull = convex_hull(pts)
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    for x, y in hull:
        ps.Append(mm(x), mm(y))
    n_out = ps.OutlineCount()
    res["patch_outlines"] = n_out
    res["patch_area_mm2"] = round(poly_area(hull), 1)
    for i in range(n_out):
        nv = pcbnew.ZONE(board)                        # rule area: no vias of other nets here while the rest is routed (removed by --final)
        nv.SetIsRuleArea(True)
        nv.SetZoneName("usb_novia_%d" % (i + 1))
        nv.SetLayerSet(pcbnew.LSET.AllCuMask())
        nv.SetDoNotAllowVias(True)
        nv.SetDoNotAllowTracks(False)
        nv.SetDoNotAllowPads(False)
        nv.SetDoNotAllowZoneFills(False)
        nv.SetDoNotAllowFootprints(False)
        o2 = nv.Outline()
        o2.NewOutline()
        chain = ps.COutline(i)
        for k in range(chain.PointCount()):
            o2.Append(chain.CPoint(k).x, chain.CPoint(k).y)
        board.Add(nv)
        z = pcbnew.ZONE(board)
        z.SetLayer(pcbnew.In2_Cu)
        z.SetNet(board.FindNet("GND"))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        z.SetAssignedPriority(PRIO + i)
        z.SetZoneName("usb_gnd_patch_%d" % (i + 1))
        ol = z.Outline()
        ol.NewOutline()
        chain = ps.COutline(i)
        for k in range(chain.PointCount()):
            p = chain.CPoint(k)
            ol.Append(p.x, p.y)
        board.Add(z)
    placed = place_returns(board, vias, segs)
    res["return_vias"] = placed
    pcbnew.SaveBoard(dst, board)
    print(json.dumps(res, default=str))
    if report:
        json.dump(res, open(report, "w"), indent=1, default=str)
    sys.stdout.flush()
    os._exit(0 if all(p["gnd_via"] for p in placed) else 1)


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--reserve" in sys.argv:
        reserve(args[0], args[1], [float(v) for v in args[2].split(",")])
    sys.exit(main(*args[:3], final="--final" in sys.argv))
