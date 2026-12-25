# SPDX-License-Identifier: Apache-2.0
"""DC resistance and voltage drop of the supply nets of a routed board, and the cuts in the two plane layers.

Usage: python3 pcb_power_check.py <board.kicad_pcb> [out.json]
Method: per net, the copper of the net (tracks, pads, vias, zone fills) is rasterised at 0.1 mm per layer and turned
into a resistor network (sheet resistance of copper 0.5 mOhm/square at 35 um outer, 1.13 mOhm/square at 15.2 um inner;
via barrel 1 mOhm); the effective resistance between the source pads and the load pads follows from one sparse solve.
The drop is R x the stated current. The currents and the 50 mV target are the analyst's assumptions, not requirements.
Full-width path: each case is solved again without the tracks narrower than WIDTH_SHARE x NET_WIDTH (`full_width_path`).
Plane cut: the number of separate pieces and the share of the board area removed from the In1 (GND) and In2 (+5V) fills. On a two-layer board
(plan 22 S3 item 8) there are no planes: `mode` is `two-layer`, `planes` says not applicable, and the cases run on the two outer layers.
Not covered: temperature, copper thickness tolerance, current crowding at pads (the grid resolves 0.1 mm), AC behaviour.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
import pcbnew
from PIL import Image, ImageDraw
from scipy import sparse
from scipy.sparse.linalg import spsolve

from part_pins import U7_IN, U7_OUT

RES = 0.1
RS_OUTER = 0.0005        # ohm per square, 35 um copper (rho 1.72e-8 ohm m)
RS_INNER = 0.00113       # 15.2 um inner copper (0.5 oz): JLCPCB stack-ups JLC04161H-7628 and -3313, read 2026-11-08; rho 1.72e-8 ohm m
R_VIA = 0.001
TARGET_V = 0.050
# Full-width path (batch p1b7, 2026-11-19): each case is solved again without the tracks narrower than WIDTH_SHARE times the
# net's current-based width (pcb_rules.NET_WIDTH); no path then means the current needs a thin track. 0.75 keeps the
# router's neck-down at pads (0.45 mm on the 0.6 mm nets) and rejects a 0.15 mm track. Analyst's rule, not a requirement.
WIDTH_SHARE = 0.75


def is_stored_board(board):
    """True for the stored board of before plan 22 S5 (it still has U6): its main path is 0.6 mm wide (`pcb_rules.STORED_NET_WIDTH`)."""
    return board is not None and board.FindFootprintByReference("U6") is not None


def min_path_width(net, board=None):
    """Narrowest track (mm) that counts for the full-width path of a case net."""
    import pcb_rules  # noqa: PLC0415
    return WIDTH_SHARE * pcb_rules.net_width_for(net, is_stored_board(board))
# Highest current that U7 may pass: the maximum of the HW-020 limit bracket, [1.76] A (plan 34, ADR-0043). It replaces the
# HW-010 step limits of 1.5 A and 1.577 A, so this check is no longer tied to a gate step (`hw/sim/scripts/power_budget.py` BRACKET_MA).
HW020_MAX_A = 1.76
# net: (source (ref, pad or None for all pads of the ref), load (ref, pad), current A, basis)
CASES = {
    # HW-017 (plan 08): the input path is split by the 0 ohm link R22; the two cases add up, plus R22's own resistance
    # (not known until a part is chosen, HW-017 [10] mohm)
    "VBUS": (("J1", None), ("R22", "1"), HW020_MAX_A, "J1 VBUS pins to the damping link R22; HW-020 limit maximum, HW-017"),
    "VBUS_IC": (("R22", "2"), ("U7", U7_IN), HW020_MAX_A, "R22 to the load switch input; HW-020 limit maximum, HW-017"),
    "+5V": (("U7", U7_OUT), ("U8", "1"), 1.0, "load switch output to the 3V3 regulator input; analyst assumption 1.0 A"),
    "+3V3": (("U8", "5"), ("U9", "3"), 0.5, "regulator output to the module; analyst assumption 0.5 A"),
}


# Ring supply cases (plan 08 section S item 4, current changed by plan 13 S1): the output of U7 to the VDD pad 4 of the end and centre LEDs. Each case carries the
# whole ring current as a point-to-point screening bound (it overstates the drop of a distributed load by about a factor of 2); a case over
# TARGET_V is reported as within_50mv false. The key is `<net>:<name>`: the part before the colon is the net (widths, planes).
RING_CURRENT_A = HW020_MAX_A      # the HW-020 limit maximum (power_budget.BRACKET_MA[1]); not the 540 mA figure
RING_BASIS = "ring current at the HW-020 limit maximum from the U7 output to the VDD pad of %s; point-to-point screening bound"


def case_net(key):
    """Net of a case key: the part before the colon (`+5V:D1` is net +5V, `VBUS` is net VBUS)."""
    return key.split(":", 1)[0]


def ring_cases():
    """The ring cases of `profile` (None: the active one): the output of U7 to pad 4 of both ends of each arc and of every centre LED."""
    import led_cells  # noqa: PLC0415
    import mech_outline  # noqa: PLC0415
    n_arc = mech_outline.N_ARC
    cells = led_cells.cell_refs()
    arc = [c.led for c in cells if c.kind == "arc"]
    ends = [led for i in range(0, len(arc), n_arc) for led in (arc[i], arc[i + n_arc - 1])]   # both ends of each arc
    leds = ends + [c.led for c in cells if c.kind == "centre"]
    return {"+5V:%s" % led: (("U7", U7_OUT), (led, "4"), RING_CURRENT_A, RING_BASIS % led) for led in leds}


def cases():
    """All cases of `profile`: the net cases and the ring cases."""
    return {**CASES, **ring_cases()}


# Report-only far-load cases of the +3V3 net (plan 11 S3, C2): with the module rule the stored case U8 pin 5 to U9 pin 3 shrinks
# from about 23 mm to about 8 mm of trunk, so its drop falls without any whole-net improvement. These cases keep the far loads in
# view (U5 is the +3V3 load far from U8; U2 was removed, ADR-0043). They go to the JSON key `report`, never
# to `nets`: neither fab.sh nor pcb_pick.power_fails_from reads them.
REPORT_BASIS = "report only: regulator output to the +3V3 pad of %s, 0.5 A as the +3V3 case; not a gate"
REPORT_LOADS = (("U5", "6"),)


def report_cases():
    """The report-only cases of the board (`profile`: unused until plan 20 S2). Key `<net>:<load ref>`."""
    amps = CASES["+3V3"][2]
    return {"+3V3:%s" % ref: (("U8", "5"), (ref, pad), amps, REPORT_BASIS % ref) for ref, pad in REPORT_LOADS}


def trunk_length_mm(board, net, src, dst):
    """Length (mm) of the shortest path of `net` track and via segments between two pads, or None when no such path exists.
    A track joins another at an end point on the same layer; a via joins every layer at its centre; a pad joins the track
    ends inside its bounding box on its layers. Zones are not followed."""
    import heapq  # noqa: PLC0415
    key = lambda x, y: (round(mm(x) * 1000.0), round(mm(y) * 1000.0))                       # noqa: E731
    adj = {}

    def link(a, b, w):
        adj.setdefault(a, []).append((b, w))
        adj.setdefault(b, []).append((a, w))
    tr = board.Tracks()
    items = [tr[i] for i in range(tr.size())]
    ends = []
    for t in items:
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            v = key(t.GetPosition().x, t.GetPosition().y)
            for lid in board.GetEnabledLayers().CuStack():
                link(("via",) + v, (lid,) + v, 0.0)
        else:
            a = (t.GetLayer(),) + key(t.GetStart().x, t.GetStart().y)
            b = (t.GetLayer(),) + key(t.GetEnd().x, t.GetEnd().y)
            link(a, b, mm(t.GetLength()))
            ends += [a, b]
    nodes = []
    for tag, (ref, num) in (("src", src), ("dst", dst)):
        node = (tag,)
        nodes.append(node)
        for f in board.GetFootprints():
            if f.GetReference() != ref:
                continue
            for p in f.Pads():
                if p.GetNumber() != num:
                    continue
                bb = p.GetBoundingBox()
                x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
                for e in ends:
                    if x0 - 1e-3 <= e[1] / 1000.0 <= x1 + 1e-3 and y0 - 1e-3 <= e[2] / 1000.0 <= y1 + 1e-3 and p.IsOnLayer(e[0]):
                        link(node, e, 0.0)
    dist, todo = {nodes[0]: 0.0}, [(0.0, nodes[0])]
    while todo:
        d, n = heapq.heappop(todo)
        if d > dist.get(n, float("inf")):
            continue
        if n == nodes[1]:
            return d
        for m, w in adj.get(n, ()):
            if d + w < dist.get(m, float("inf")):
                dist[m] = d + w
                heapq.heappush(todo, (d + w, m))
    return None


INPUT_PATH = ("VBUS", "VBUS_IC")      # J1 -> R22 -> U7 input, in series (HW-017)
JUMPER_MOHM = (10.0, 20.0)            # HW-017 [10] mohm; the candidate part has up to 20 mohm (fab_missing_lcsc.txt)
INPUT_BUDGET_MV = 100.0               # HW-017 amendment (owner, 2026-11-22): J1 to the U7 input, the link at [10] mohm (set at 1.5 A; the check now runs at HW020_MAX_A)


def input_path(nets):
    """Drop from J1 to the load switch input (RV-016 row 14: each case was gated alone, the sum by nothing): the copper drop
    of the two series cases, and with the link R22 at HW-017's [10] mohm and at 20 mohm. `within_budget`: the drop with
    the link at its [10] mohm maximum is at most INPUT_BUDGET_MV (HW-017 amendment of 2026-11-22, owner decision 7)."""
    cases = [nets.get(n) for n in INPUT_PATH]
    if any(c is None or c.get("drop_mv") is None for c in cases):
        return None
    amps = cases[0]["current_a"]
    copper = round(sum(c["drop_mv"] for c in cases), 1)
    out = {"nets": list(INPUT_PATH), "current_a": amps, "copper_drop_mv": copper}
    for mohm in JUMPER_MOHM:
        out["drop_with_r22_%g_mohm_mv" % mohm] = round(copper + mohm * amps, 1)
    out["budget_mv"] = INPUT_BUDGET_MV
    out["within_budget"] = out["drop_with_r22_%g_mohm_mv" % JUMPER_MOHM[0]] <= INPUT_BUDGET_MV
    return out


def via_width(t, lid):
    try:
        return t.GetWidth(lid)
    except TypeError:                       # builds where the via width needs no layer
        return t.GetWidth()


def mm(v):
    return pcbnew.ToMM(v)


class Raster:
    def __init__(self, board):
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = mm(bb.GetX()) - 1, mm(bb.GetY()) - 1
        self.nx = int((mm(bb.GetWidth()) + 2) / RES) + 1
        self.ny = int((mm(bb.GetHeight()) + 2) / RES) + 1

    def img(self):
        im = Image.new("L", (self.nx, self.ny), 0)
        return im, ImageDraw.Draw(im)

    def px(self, x, y):
        return ((x - self.x0) / RES, (y - self.y0) / RES)


def layer_masks(board, ras, net, layers, min_width=0.0):
    """{layer name: bool array} copper of `net`; tracks (those at least `min_width` mm wide), pads and zone fills."""
    out = {}
    for L in layers:
        lid = board.GetLayerID(L)
        im, d = ras.img()
        tr = board.Tracks()
        for i in range(tr.size()):
            t = tr[i]
            if t.GetNetname() != net:
                continue
            if t.GetClass() == "PCB_VIA":
                p = ras.px(mm(t.GetPosition().x), mm(t.GetPosition().y))
                r = mm(via_width(t, lid)) / 2 / RES
                d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=1)
            elif t.GetLayer() == lid and mm(t.GetWidth()) >= min_width - 1e-6:
                a, b = ras.px(mm(t.GetStart().x), mm(t.GetStart().y)), ras.px(mm(t.GetEnd().x), mm(t.GetEnd().y))
                w = max(1, int(round(mm(t.GetWidth()) / RES)))
                d.line([a, b], fill=1, width=w)
                for p in (a, b):
                    d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=1)
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == net and p.IsOnLayer(lid):
                    bbx = p.GetBoundingBox()
                    d.rectangle([ras.px(mm(bbx.GetX()), mm(bbx.GetY())), ras.px(mm(bbx.GetRight()), mm(bbx.GetBottom()))], fill=1)
        for z in board.Zones():
            if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(lid):
                continue
            polys = z.GetFilledPolysList(lid)
            for k in range(polys.OutlineCount()):
                o = polys.Outline(k)
                d.polygon([ras.px(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())], fill=1)
                for h in range(polys.HoleCount(k)):
                    ho = polys.Hole(k, h)
                    d.polygon([ras.px(mm(ho.CPoint(j).x), mm(ho.CPoint(j).y)) for j in range(ho.PointCount())], fill=0)
        out[L] = np.array(im, dtype=bool)
    return out


def pad_cells(board, ras, ref, num, layers):
    cells = []
    for f in board.GetFootprints():
        if f.GetReference() != ref:
            continue
        for p in f.Pads():
            if num is None or p.GetNumber() == num:
                bbx = p.GetBoundingBox()
                x0, y0 = ras.px(mm(bbx.GetX()), mm(bbx.GetY()))
                x1, y1 = ras.px(mm(bbx.GetRight()), mm(bbx.GetBottom()))
                for L in layers:
                    if p.IsOnLayer(board.GetLayerID(L)):
                        cells += [(L, int(round((x0 + x1) / 2)), int(round((y0 + y1) / 2)))]
    return cells


def effective_resistance(board, ras, net, src, dst, layers, min_width=0.0):
    masks = layer_masks(board, ras, net, layers, min_width)
    idx, n = {}, 0
    for L in layers:
        ys, xs = np.nonzero(masks[L])
        for y, x in zip(ys, xs):
            idx[(L, x, y)] = n
            n += 1
    rows, cols, vals = [], [], []

    def link(a, b, g):
        rows.extend((a, b, a, b)); cols.extend((a, b, b, a)); vals.extend((g, g, -g, -g))
    for L in layers:
        g = 1.0 / (RS_INNER if "In" in L else RS_OUTER)           # square cells: conductance = 1 / Rs
        ys, xs = np.nonzero(masks[L])
        for y, x in zip(ys, xs):
            a = idx[(L, x, y)]
            for dx, dy in ((1, 0), (0, 1)):
                b = idx.get((L, x + dx, y + dy))
                if b is not None:
                    link(a, b, g)
    tr = board.Tracks()
    for i in range(tr.size()):
        t = tr[i]
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == net:
            x, y = ras.px(mm(t.GetPosition().x), mm(t.GetPosition().y))
            ids = [idx[(L, int(round(x)), int(round(y)))] for L in layers if (L, int(round(x)), int(round(y))) in idx]
            for a, b in zip(ids, ids[1:]):
                link(a, b, 1.0 / R_VIA)
    s = [idx[c] for c in pad_cells(board, ras, *src, layers) if c in idx]
    t_ = [idx[c] for c in pad_cells(board, ras, *dst, layers) if c in idx]
    if not s or not t_ or n == 0:
        return None
    G = sparse.coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr()
    from scipy.sparse.csgraph import connected_components
    _, lab = connected_components(abs(G), directed=False)
    if not set(lab[s]) & set(lab[t_]):
        return float("inf")                                       # the pads are not joined by the copper of the net
    inc = np.isin(lab, list(set(lab[s]) | set(lab[t_])))
    new = -np.ones(n, dtype=int)
    new[inc] = np.arange(int(inc.sum()))
    G = G[inc][:, inc]
    s, t_, n = [int(new[a]) for a in s if inc[a]], [int(new[a]) for a in t_ if inc[a]], int(inc.sum())
    g_short = 1e6                                                 # source and sink pads held at a node each
    extra_r, extra_c, extra_v = [], [], []
    S, T = n, n + 1
    for a in s:
        extra_r += [a, S, a, S]; extra_c += [a, S, S, a]; extra_v += [g_short, g_short, -g_short, -g_short]
    for a in t_:
        extra_r += [a, T, a, T]; extra_c += [a, T, T, a]; extra_v += [g_short, g_short, -g_short, -g_short]
    G = sparse.coo_matrix((np.concatenate([G.tocoo().data, extra_v]),
                           (np.concatenate([G.tocoo().row, extra_r]), np.concatenate([G.tocoo().col, extra_c]))),
                          shape=(n + 2, n + 2)).tocsc()
    # ground the sink, inject 1 A at the source: R = voltage at the source
    keep = [i for i in range(n + 2) if i != T]
    Gk = G[keep][:, keep]
    rhs = np.zeros(n + 1)
    rhs[S] = 1.0
    try:
        v = spsolve(Gk.tocsc(), rhs)
    except Exception:
        return None
    r = float(v[S])
    return r if r > 0 else None


def plane_cuts(board, net, layer):
    """(pieces, removed share of the board area) of the filled zone of `net` on `layer`."""
    lid = board.GetLayerID(layer)
    z = next((z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(lid)), None)
    if z is None:
        return None
    polys = z.GetFilledPolysList(lid)
    pieces = polys.OutlineCount()
    area = 0.0
    for k in range(pieces):
        o = polys.Outline(k)
        pts = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        a = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2
        for h in range(polys.HoleCount(k)):
            ho = polys.Hole(k, h)
            hp = [(mm(ho.CPoint(j).x), mm(ho.CPoint(j).y)) for j in range(ho.PointCount())]
            a -= abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(hp, hp[1:] + hp[:1]))) / 2
        area += a
    outline = z.Outline().Outline(0)
    full = abs(sum(
        (mm(outline.CPoint(j).x) * mm(outline.CPoint((j + 1) % outline.PointCount()).y)
         - mm(outline.CPoint((j + 1) % outline.PointCount()).x) * mm(outline.CPoint(j).y))
        for j in range(outline.PointCount()))) / 2 if outline.PointCount() else 0
    return pieces, (1 - area / full) if full else None


def case_result(board, ras, layers, key, case):
    """Result record of one case (key `<net>` or `<net>:<name>`, case tuple as in CASES)."""
    import pcb_rules  # noqa: PLC0415
    net = case_net(key)
    src, dst, amps, basis = case
    ring = key != net             # a ring case: the plane carries the current and the stubs one LED, so no full-width rule applies
    r = effective_resistance(board, ras, net, src, dst, layers)
    rw = None if ring else effective_resistance(board, ras, net, src, dst, layers, min_path_width(net, board))
    rn = (effective_resistance(board, ras, net, src, dst, layers, pcb_rules.net_width_for(net, is_stored_board(board)) - 0.001)
          if key in INPUT_PATH else None)
    return {"resistance_mohm": None if r is None else round(r * 1000, 2), "current_a": amps,
            "drop_mv": None if r is None else round(r * amps * 1000, 1), "basis": basis,
            "within_50mv": None if r is None else r * amps <= TARGET_V,
            "full_width_path": None if rw is None else rw != float("inf"),
            # the main path (VBUS, VBUS_IC) has copper tracks at least the net's width (0.6 mm) all the way: plan 08 R4 (e)
            "nominal_width_path": None if key not in INPUT_PATH else (rn is not None and rn != float("inf")),
            "min_path_width_mm": None if ring else round(min_path_width(net, board), 3)}


def main(path, out=None):
    board = pcbnew.LoadBoard(path)
    ras = Raster(board)
    layers = [board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack()]
    res = {"nets": {}, "planes": {}}
    for key, case in cases().items():
        res["nets"][key] = case_result(board, ras, layers, key, case)
    res["input_path"] = input_path(res["nets"])
    rep = report_cases()
    if rep:                                                      # report only: never read by fab.sh or the picker
        res["report"] = {}
        for key, case in rep.items():
            res["report"][key] = {**case_result(board, ras, layers, key, case),
                                  "trunk_length_mm": trunk_length_mm(board, case_net(key), case[0], case[1])}
    res["mode"] = "two-layer" if len(layers) == 2 else "four-layer"
    if res["mode"] == "two-layer":                               # plan 22 S3 item 8: no In1/In2 planes to report
        res["planes"] = {"not_applicable": "no In1/In2 planes on a two-layer board"}
    else:
        for net, layer in (("GND", "In1.Cu"), ("+5V", "In2.Cu")):
            c = plane_cuts(board, net, layer)
            res["planes"][layer] = {"net": net, "pieces": None if c is None else c[0],
                                    "removed_share": None if c is None or c[1] is None else round(c[1], 3)}
        for L in ("In1.Cu", "In2.Cu"):                          # tracks of other nets on the plane layers
            lid = board.GetLayerID(L)
            per = {}
            tr = board.Tracks()
            for i in range(tr.size()):
                t = tr[i]
                if t.GetClass() != "PCB_VIA" and t.GetLayer() == lid:
                    per[t.GetNetname()] = per.get(t.GetNetname(), 0.0) + mm(t.GetLength())
            res["planes"][L]["track_length_mm_by_net"] = {k: round(v, 1) for k, v in sorted(per.items())}
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if out:
        open(out, "w", encoding="utf-8").write(text + "\n")
    return res


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
