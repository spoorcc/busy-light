#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Short connections that a person draws before the router runs, because the router does not find them: ground pads with no room
for a via, and pad links that the router takes the long way round (RQ-05, RQ-13). The router connects to this copper and goes
around it.

    python3 fixed_tracks.py in.kicad_pcb out.kicad_pcb

Each entry is (net, layer, width in mm, points). A layer "via" places vias at the points.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
import pcbnew  # noqa: E402

from pcb_rules import VIA_DIA, VIA_DRILL  # noqa: E402

TRACKS = [
    # ground via above U1 pad 4 (no room for a track between the pad rows)
    ("GND", "F.Cu", 0.2, [(54.2, 43.85), (54.2, 43.27), (54.28, 43.19)]),
    ("GND", "via", 0, [(54.28, 43.19)]),
    # ground via under the ESD array: pads 3 and 8
    ("GND", "F.Cu", 0.2, [(59.5, 39.75), (59.5, 40.6)]),
    ("GND", "via", 0, [(59.5, 40.6)]),
    # ground via under R11
    ("GND", "F.Cu", 0.25, [(25.0, 31.51), (25.0, 32.25)]),
    ("GND", "via", 0, [(25.0, 32.25)]),
    # ground via below C7
    ("GND", "F.Cu", 0.2, [(29.48, 50.0), (29.48, 50.85)]),
    ("GND", "via", 0, [(29.48, 50.85)]),
    # VBUS_DET from U1 pad 5 to R21, past the ground via of U1 pad 4
    ("Net-(U1-VBUS_DET)", "F.Cu", 0.2, [(53.8, 43.85), (53.8, 43.5), (53.7, 43.4), (53.7, 42.95), (54.55, 42.1), (54.825, 42.1)]),
    # CC2 from the ESD array to R25
    ("/CC2", "F.Cu", 0.2, [(60.5, 39.752), (60.5, 41.9), (59.71, 42.69), (57.0, 42.69)]),
    # load switch U7 (plan 34): the input from the shunt R22 past C2 and C61 to pad 6, at full width
    ("VBUS_IC", "F.Cu", 0.65, [(54.538, 35.475), (53.466, 35.475), (52.875, 35.475)]),
    ("VBUS_IC", "F.Cu", 0.65, [(53.466, 35.475), (53.466, 33.87), (53.83, 33.506), (53.83, 33.2), (53.83, 32.38), (53.65, 32.2)]),
    ("VBUS_IC", "F.Cu", 0.2, [(52.875, 35.475), (51.85, 34.45), (51.85, 34.21)]),
    ("/U7_EN", "F.Cu", 0.2, [(51.85, 33.19), (52.35, 32.69), (52.35, 32.175)]),
    # the ground pin, the thermal pad and C61; two ground vias on each side of the thermal pad, none in it
    ("GND", "F.Cu", 0.25, [(53.0, 31.2), (53.0, 33.07), (52.87, 33.2), (52.87, 33.73), (52.65, 33.95)]),
    ("GND", "F.Cu", 0.4, [(53.0, 31.2), (51.75, 31.2), (51.5, 30.95)]),
    ("GND", "F.Cu", 0.4, [(51.75, 31.2), (51.5, 31.45), (51.5, 31.7)]),
    ("GND", "F.Cu", 0.4, [(53.0, 31.2), (54.25, 31.2), (54.5, 30.95)]),
    ("GND", "F.Cu", 0.4, [(54.25, 31.2), (54.5, 31.45), (54.5, 31.7)]),
    ("GND", "via", 0, [(52.65, 33.95), (51.5, 30.95), (51.5, 31.7), (54.5, 30.95), (54.5, 31.7)]),
    # the output of U7 to the spare C4, with five vias to the +5V plane
    ("+5V", "F.Cu", 0.65, [(53.65, 30.2), (54.15, 29.7), (54.2, 29.7), (55.0, 29.7), (56.025, 29.7)]),
    ("+5V", "F.Cu", 0.65, [(54.2, 29.7), (54.2, 28.9), (54.2, 28.1)]),
    ("+5V", "F.Cu", 0.65, [(55.0, 29.7), (55.0, 28.9), (55.0, 28.1)]),
    ("+5V", "via", 0, [(55.0, 29.7), (54.2, 28.9), (55.0, 28.9), (54.2, 28.1), (55.0, 28.1)]),
    ("/ILIM", "F.Cu", 0.2, [(53.0, 30.225), (53.0, 28.925)]),
    ("/FAULT_N", "F.Cu", 0.2, [(52.35, 30.225), (49.285, 30.225), (49.0, 30.51)]),
    # regulator U8: four ground vias at its ground pad (plan 34 L2)
    ("GND", "F.Cu", 0.4, [(26.0, 52.15), (26.0, 51.138), (26.0, 49.9), (26.0, 49.2)]),
    ("GND", "F.Cu", 0.4, [(25.6, 49.9), (26.0, 49.9), (26.4, 49.9)]),
    ("GND", "via", 0, [(26.0, 52.15), (26.0, 49.2), (25.6, 49.9), (26.4, 49.9)]),
    # CHIP_EN straight into C7
    ("/CHIP_EN", "F.Cu", 0.2, [(27.85, 50.0), (28.52, 50.0)]),
    ("/CHIP_EN", "via", 0, [(27.85, 50.0)]),
    # CHIP_EN from U9 pad 8 downward, not up into the module area and back
    ("/CHIP_EN", "F.Cu", 0.2, [(24.104, 45.9), (24.104, 46.5), (24.5, 46.896)]),
    ("/CHIP_EN", "via", 0, [(24.5, 46.896)]),
    ("/CHIP_EN", "B.Cu", 0.2, [(24.5, 46.896), (27.604, 50.0), (27.85, 50.0)]),
    # CC2 from receptacle pad B5 (far pin row): through the gap between the pin rows and past pin A12, the shortest way round;
    # no track passes between the through-hole pads of the near row
    ("/CC2", "B.Cu", 0.2, [(64.39, 38.725), (63.715, 38.05), (63.715, 36.7), (63.415, 36.4), (61.6, 36.4), (60.6, 37.4), (60.6, 37.739)]),
    ("/CC2", "via", 0, [(60.6, 37.739)]),
    ("/CC2", "F.Cu", 0.2, [(60.6, 37.739), (60.6, 38.548), (60.5, 38.648)]),
    # CC1 from the ESD array to the receptacle pad A5
    ("/CC1", "F.Cu", 0.2, [(60.0, 39.752), (60.0, 40.3), (60.1, 40.4), (60.1, 41.075), (59.9, 41.275)]),
    ("/CC1", "via", 0, [(59.9, 41.275)]),
    ("/CC1", "B.Cu", 0.2, [(59.9, 41.275), (63.04, 41.275)]),
    # CC_OUT1_N from U1 pad 7 to its pull-up R1
    ("/CC_OUT1_N", "F.Cu", 0.2, [(53.35, 44.4), (51.2, 44.4), (51.2, 44.11)]),
    # and on to R23 at the processor, beside the +3V3 trunk
    ("/CC_OUT1_N", "F.Cu", 0.2, [(51.2, 44.4), (49.3, 44.4)]),
    ("/CC_OUT1_N", "via", 0, [(49.3, 44.4), (31.2, 44.8)]),
    ("/CC_OUT1_N", "B.Cu", 0.2, [(49.3, 44.4), (47.3, 42.4), (33.6, 42.4), (31.2, 44.8)]),
    ("/CC_OUT1_N", "F.Cu", 0.2, [(31.2, 44.8), (30.51, 44.8)]),
    # VBUS_IC from R22 to R21 on the bottom side
    ("VBUS_IC", "F.Cu", 0.65, [(54.538, 35.475), (54.538, 36.425)]),
    ("VBUS_IC", "via", 0, [(54.538, 36.425), (53.175, 41.15)]),
    ("VBUS_IC", "B.Cu", 0.65, [(54.538, 36.425), (54.538, 39.787), (53.175, 41.15)]),
    ("VBUS_IC", "F.Cu", 0.65, [(53.175, 41.15), (53.175, 42.1)]),
    # VDD_U1 from R_SU1 to C26, and from C26 to U1 pad 12: both end in the pad of C26, so no junction lies between them
    ("/VDD_U1", "F.Cu", 0.2, [(51.8, 48.51), (52.31, 48.51), (52.62, 48.2), (52.62, 47.7), (53.02, 47.3), (53.52, 47.3)]),
    ("/VDD_U1", "F.Cu", 0.2, [(53.52, 47.3), (53.52, 47.05), (54.6, 45.97), (54.6, 45.35)]),
    # VDD_U1 from C26 to the divider of the supervisor
    ("/VDD_U1", "F.Cu", 0.2, [(53.52, 47.3), (53.52, 49.01), (54.0, 49.49)]),
    # VDD_U1 to the via of its test point TP15 (route_all.TP_PINS)
    ("/VDD_U1", "F.Cu", 0.2, [(51.8, 48.51), (50.9, 48.51)]),
    ("/VDD_U1", "via", 0, [(50.9, 48.51)]),
    # +3V3 of the supervisor: C33, U5 pad 6 and the pull-up R6
    ("+3V3", "F.Cu", 0.3, [(52.138, 53.05), (52.48, 52.708), (52.48, 51.68), (52.48, 51.0)]),
    ("+3V3", "F.Cu", 0.3, [(52.48, 51.68), (50.17, 51.68), (50.0, 51.51)]),
    # +3V3 at the module supply pin: C55, U9 pad 3, C6, R16
    ("+3V3", "F.Cu", 0.3, [(19.8, 47.32), (20.104, 47.016), (20.104, 45.9)]),
    ("+3V3", "F.Cu", 0.3, [(20.104, 47.016), (20.438, 47.35), (21.875, 47.35), (22.775, 48.25)]),
    ("+3V3", "F.Cu", 0.3, [(22.775, 48.25), (22.265, 48.76), (22.265, 49.9), (22.875, 50.51), (23.0, 50.51)]),
    # +3V3 trunk from U8 pad 5 past the module to the pull-ups R28 and R17 (the router takes the far loads from it)
    ("+3V3", "F.Cu", 0.3, [(25.05, 48.86), (27.11, 46.8), (30.2, 46.8), (31.9, 45.1), (31.9, 43.7), (31.9, 41.4), (31.9, 37.2), (31.5, 36.8), (29.91, 36.8)]),
    # the trunk to the far side: R1 and the supervisor
    ("+3V3", "via", 0, [(31.9, 41.4), (52.05, 43.09)]),
    ("+3V3", "B.Cu", 0.3, [(31.9, 41.4), (50.36, 41.4), (52.05, 43.09)]),
    ("+3V3", "F.Cu", 0.3, [(52.05, 43.09), (51.2, 43.09)]),
    ("+3V3", "F.Cu", 0.3, [(31.9, 43.7), (30.51, 43.7)]),
    # +3V3 from U8 pad 5 to R9 between the vias at U8, the short way (RQ-13)
    ("+3V3", "F.Cu", 0.3, [(25.05, 48.86), (24.6, 49.31), (24.6, 50.05)]),
    ("+3V3", "via", 0, [(24.6, 50.05), (30.35, 51.2)]),
    ("+3V3", "B.Cu", 0.3, [(24.6, 50.05), (24.6, 50.3), (25.1, 50.8), (26.0, 50.8), (26.9, 51.7), (29.85, 51.7), (30.35, 51.2)]),
    ("+3V3", "F.Cu", 0.3, [(30.35, 51.2), (30.35, 50.95), (30.79, 50.51), (31.0, 50.51)]),
    # button line from R12 to the switch
    ("Net-(R12-Pad2)", "F.Cu", 0.2, [(29.0, 47.49), (29.09, 47.4), (30.2, 47.4)]),
    ("Net-(R12-Pad2)", "via", 0, [(30.2, 47.4), (37.6, 44.43)]),
    ("Net-(R12-Pad2)", "B.Cu", 0.2, [(30.2, 47.4), (34.63, 47.4), (37.6, 44.43)]),
    ("Net-(R12-Pad2)", "F.Cu", 0.2, [(37.6, 44.43), (38.3, 43.73), (38.3, 40.0)]),
    # HOLD_OK at the supervisor: U5 pad 1, the pull-up R6 and the via to the processor side
    ("/HOLD_OK", "F.Cu", 0.2, [(50.0, 50.49), (49.23, 50.49), (49.23, 52.42), (49.86, 53.05)]),
    ("/HOLD_OK", "F.Cu", 0.2, [(49.23, 50.49), (49.23, 49.8)]),
    ("/HOLD_OK", "via", 0, [(49.23, 49.8), (37.7, 43.04), (35.0, 40.34), (31.3, 38.1)]),
    ("/HOLD_OK", "B.Cu", 0.2, [(49.23, 49.8), (44.46, 49.8), (37.7, 43.04)]),
    ("/HOLD_OK", "F.Cu", 0.2, [(37.7, 43.04), (35.0, 40.34)]),
    ("/HOLD_OK", "B.Cu", 0.2, [(35.0, 40.34), (32.76, 38.1), (31.3, 38.1)]),
    ("/HOLD_OK", "F.Cu", 0.2, [(31.3, 38.1), (30.61, 38.1), (30.51, 38.0)]),
    # LED data from D32 to D1: on the bottom below J1, because the metal shell of J1 lies on the top (RV-047)
    ("Net-(D1-DIN)", "F.Cu", 0.2, [(64.54, 50.18), (65.51, 49.21), (65.51, 46.2)]),
    ("Net-(D1-DIN)", "via", 0, [(65.51, 46.2), (65.51, 33.8)]),
    ("Net-(D1-DIN)", "B.Cu", 0.2, [(65.51, 46.2), (65.51, 33.8)]),
    ("Net-(D1-DIN)", "F.Cu", 0.2, [(65.51, 33.8), (65.51, 32.75), (63.54, 30.78), (63.54, 30.28)]),
    # LED data from the end of the left arc to the first LED under the switch
    ("Net-(D16-DOUT)", "F.Cu", 0.2, [(15.46, 29.82), (15.06, 30.22), (14.49, 30.22)]),
    ("Net-(D16-DOUT)", "via", 0, [(14.49, 30.22), (37.39, 34.84)]),
    ("Net-(D16-DOUT)", "B.Cu", 0.2, [(14.49, 30.22), (32.77, 30.22), (37.39, 34.84)]),
    ("Net-(D16-DOUT)", "F.Cu", 0.2, [(37.39, 34.84), (37.01, 35.22), (36.51, 35.22)]),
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
