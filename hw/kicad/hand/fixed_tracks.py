#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Short connections that a person draws before the router runs, because the router does not find them: ground pads with no room
for a via, and pad links that the router takes the long way round (RQ-05, RQ-13). The router connects to this copper and goes
around it.

    python3 fixed_tracks.py in.kicad_pcb out.kicad_pcb

Each entry is (net, layer, width in mm, points). A layer "via" places vias at the points.
"""
import sys

import pcbnew

VIA_DIA, VIA_DRILL = 0.6, 0.3
TRACKS = [
    # ground via above U1 pad 4 (no room for a track between the pad rows)
    ("GND", "F.Cu", 0.2, [(54.2, 43.85), (54.2, 43.2)]),
    ("GND", "via", 0, [(54.2, 43.2)]),
    # ground via under the ESD array: pads 3 and 8
    ("GND", "F.Cu", 0.2, [(59.5, 39.75), (59.5, 40.6), (59.45, 40.65)]),
    ("GND", "via", 0, [(59.45, 40.65)]),
    # ground via under R11
    ("GND", "F.Cu", 0.25, [(25.0, 31.51), (25.0, 32.25)]),
    ("GND", "via", 0, [(25.0, 32.25)]),
    # CC1 from the ESD array to the receptacle pad A5
    ("/CC1", "F.Cu", 0.2, [(60.0, 39.752), (60.0, 40.3), (60.1, 40.4), (60.1, 41.075), (59.9, 41.275)]),
    ("/CC1", "via", 0, [(59.9, 41.275)]),
    ("/CC1", "B.Cu", 0.2, [(59.9, 41.275), (63.04, 41.275)]),
    # CC_OUT1_N from U1 pad 7 to R1
    ("/CC_OUT1_N", "F.Cu", 0.2, [(53.35, 44.4), (52.65, 44.4)]),
    ("/CC_OUT1_N", "via", 0, [(52.65, 44.4), (51.2, 44.96)]),
    ("/CC_OUT1_N", "B.Cu", 0.2, [(52.65, 44.4), (52.09, 44.96), (51.2, 44.96)]),
    ("/CC_OUT1_N", "F.Cu", 0.2, [(51.2, 44.96), (51.2, 44.11)]),
    # VBUS_IC from R22 to R21 on the bottom side
    ("VBUS_IC", "F.Cu", 0.65, [(54.538, 35.475), (54.538, 36.425)]),
    ("VBUS_IC", "via", 0, [(54.538, 36.425), (53.175, 41.15)]),
    ("VBUS_IC", "B.Cu", 0.65, [(54.538, 36.425), (54.538, 39.787), (53.175, 41.15)]),
    ("VBUS_IC", "F.Cu", 0.65, [(53.175, 41.15), (53.175, 42.1)]),
    # VBUS_IC from R_SU1 to R26
    ("VBUS_IC", "F.Cu", 0.2, [(51.8, 47.49), (52.0, 47.49), (54.0, 49.49)]),
    # VDD_U1 around R_SU1, C33 and R6
    ("/VDD_U1", "F.Cu", 0.2, [(51.8, 48.51), (51.8, 49.71), (52.48, 50.39), (52.48, 51.0)]),
    ("/VDD_U1", "F.Cu", 0.2, [(52.48, 51.0), (51.92, 51.56), (50.0, 51.56)]),
    # +3V3 at the module supply pin: C55, U9 pad 3, C6, R16
    ("+3V3", "F.Cu", 0.3, [(19.8, 47.32), (20.104, 47.016), (20.104, 45.9)]),
    ("+3V3", "F.Cu", 0.3, [(20.104, 47.016), (20.438, 47.35), (21.875, 47.35), (22.775, 48.25)]),
    ("+3V3", "F.Cu", 0.3, [(22.775, 48.25), (22.265, 48.76), (22.265, 49.9), (22.875, 50.51), (23.0, 50.51)]),
    # strap GPIO2 from U9 pad 5 to R16
    ("Net-(U9-GPIO2_(strap))", "F.Cu", 0.2, [(21.704, 45.9), (21.704, 46.65)]),
    ("Net-(U9-GPIO2_(strap))", "via", 0, [(21.704, 46.65), (23.75, 49.49)]),
    ("Net-(U9-GPIO2_(strap))", "B.Cu", 0.2, [(21.704, 46.65), (21.704, 47.7), (23.494, 49.49), (23.75, 49.49)]),
    ("Net-(U9-GPIO2_(strap))", "F.Cu", 0.2, [(23.75, 49.49), (23.0, 49.49)]),
    # BUTTON from R12 to its protection diode
    ("/BUTTON", "F.Cu", 0.2, [(29.0, 48.51), (31.0, 48.51), (31.6, 49.11), (31.6, 51.35), (31.0, 51.95)]),
    # CHIP_EN from C7 to R9
    ("/CHIP_EN", "F.Cu", 0.2, [(28.52, 50.0), (28.52, 49.36), (28.69, 49.19), (30.7, 49.19), (31.0, 49.49)]),
]


def draw(board, tracks=TRACKS):
    """Add the entries to the board. A net that the board does not have is an error."""
    nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByNetcode().asdict().values()}
    for net, layer, width, pts in tracks:
        if net not in nets:
            raise ValueError("fixed track names a net that is not on the board: %s" % net)
        if layer == "via":
            for x, y in pts:
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                via.SetWidth(pcbnew.FromMM(VIA_DIA))
                via.SetDrill(pcbnew.FromMM(VIA_DRILL))
                board.Add(via)
                via.SetNet(nets[net])
            continue
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
            t.SetWidth(pcbnew.FromMM(width))
            t.SetLayer(board.GetLayerID(layer))
            board.Add(t)
            t.SetNet(nets[net])


if __name__ == "__main__":
    b = pcbnew.LoadBoard(sys.argv[1])
    draw(b)
    pcbnew.SaveBoard(sys.argv[2], b)
