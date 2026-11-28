# SPDX-License-Identifier: Apache-2.0
"""LED ring cells, generated and not routed by the autorouter.

Usage: python3 pcb_ring.py <placed.kicad_pcb> <out.kicad_pcb>   (the placement.json of the same stem sits next to the input)

Each ring LED Dn (top) and its bypass capacitor (bottom, under it; with plan 08 P1 on the top beside it, linked on F.Cu
without a via) form one cell; the cells and the data links come from led_cells (16 cells on r46, 36 on r58). The cell is the
same for all:
  +5V  LED pad 4  --track--  via  --track--  capacitor pad 1   (the via also meets the +5V plane In2)
  GND  LED pad 2  --track--  via  --track--  capacitor pad 2   (the via also meets the GND plane In1)
and the data chain: DOUT (pad 1) of an LED on the top layer to DIN (pad 3) of the next one (the links of kind "laid" of
led_cells.chain_links: r46 D1 to D16; r58 33 links, the three long ones are left to Freerouting), laid before the cells.
The vias and tracks are found by the grid router of pcb_fix.py, restricted to the two outer layers, so that every cell
keeps its clearances to its neighbours. Returns the list of cells that could not be completed (exit 1 when not empty).
Pin numbers are those of the KiCad symbol LED:WS2812B-2020 (layout_full.LED_*).
"""
from __future__ import annotations

import json
import sys

import pcbnew

import led_cells
import pcb_fix as F
import pcb_full as P
import pcb_rules as R

STUB = 0.25            # power stub width: 20 mA per LED, the plane carries the current
CHAIN = 0.15           # data link width (the default track)
LED_VDD, LED_VSS, LED_DOUT, LED_DIN = "4", "2", "1", "3"
CAP_5V, CAP_GND = "1", "2"


def cells(profile=None):
    """(LED, capacitor) references of every cell of `profile` (None: the active one), from led_cells.cell_refs."""
    return [(c.led, c.cap) for c in led_cells.cell_refs(profile)]


def laid_links(profile=None):
    """(source LED, destination LED) of the data links that the grid router lays, in laying order (led_cells.chain_links,
    kind "laid": 15 on r46; on r58 arc B, arc A and the centre LEDs: 33)."""
    return [(k.src, k.dst) for k in led_cells.chain_links(profile) if k.kind == "laid"]


def left_links(profile=None):
    """(source, destination) of the data links that are not laid here and are left to Freerouting (r58: the input to D17, D32 to
    D1 across the J1 gap and D16 to D33); none on r46."""
    return [(k.src, k.dst) for k in led_cells.chain_links(profile) if k.kind != "laid"]


def cap_link_layer(board, ref):
    """Copper layer of the capacitor end of a cell link: the capacitor's own side (plan 08 P1: F.Cu to F.Cu, no via;
    the two-sided board: B.Cu, through a via)."""
    return "F.Cu" if board.FindFootprintByReference(ref).GetLayer() == pcbnew.F_Cu else "B.Cu"


def build(src, dst, tab_r=None):
    R.require_profile(src, P.MO.P1_PROFILE)       # a board of the other profile is not read
    board = pcbnew.LoadBoard(src)
    if tab_r is None:
        tab_r = json.load(open(src.rsplit("/", 1)[0] + "/busy_light_spike.placement.json"))["tab_r"]
    fx = F.Fixer(board, tab_r)
    fx.only = ["F.Cu", "B.Cu"]
    failed, count = [], 0
    chain_w = R.TRACK if R.TRACK > 0.1 else CHAIN
    def link(net, a, la, b, lb, w, what):
        nonlocal count
        path = fx.route(net, a, la, b, lb, w) or fx.route(net, a, la, b, lb, w, window=2 * F.WINDOW)
        if path is None:
            failed.append(what)
            return
        fx.commit(net, path, a, b, w)
        count += 1
    # the data chain first: the stubs and vias of the capacitors next to a panel tab gap (plan 08 section 4.5) closed four
    # data gaps when the stubs went first (batches p1b4 to p1b9, 2026-11-19); the stubs find their way around the chain
    for d, e in laid_links():
        (x0, y0, n0), (x1, y1, n1) = fx.pads[(d, LED_DOUT)], fx.pads[(e, LED_DIN)]
        assert n0 == n1, (d, e, n0, n1)
        link(n0, (x0, y0), "F.Cu", (x1, y1), "F.Cu", chain_w, "data %s to %s" % (d, e))
    for d, c in cells():
        cap_layer = cap_link_layer(board, c)
        for net, dn, cn in (("+5V", LED_VDD, CAP_5V), ("GND", LED_VSS, CAP_GND)):
            (x0, y0, n0), (x1, y1, n1) = fx.pads[(d, dn)], fx.pads[(c, cn)]
            assert n0 == n1 == net, (d, dn, n0, c, cn, n1)
            link(net, (x0, y0), "F.Cu", (x1, y1), cap_layer, STUB, "%s %s to %s" % (net, d, c))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    P.normalise_uuids(dst)
    print(json.dumps({"ring_links": count, "failed": failed}, sort_keys=True))
    return failed


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(1 if build(sys.argv[1], sys.argv[2]) else 0)
