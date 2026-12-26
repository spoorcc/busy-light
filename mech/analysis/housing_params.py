# SPDX-License-Identifier: Apache-2.0
"""Working dimensions of the housing, concept B (MECH-001, 004, 006, 007, 009; ADR-0011, ADR-0014).

Sized for the stored round 58.5 mm board (ADR-0027: 65.5 mm housing; 2026-12-07,
before that the generators made the 53 mm housing of the 46 mm board). Hooks and posts use the
places that the board reserves (hw/kicad/gen/mech_outline.py hook_keepouts and
post_keepouts). The centre button block follows ADR-0026 and ADR-0027 (plan 17). The ADR-0027
construction A cap, inserts and light walls are not in these values yet.

One source for the FreeCAD generator and the checks. All values are working values
in square brackets in docs/requirements/mech.md. Units: mm.
"""

# Outer shape (MECH-001: at most 66 mm; mech_outline R_OUT 32.75)
D_OUT = 65.5
WALL = 1.6
FLOOR = 2.0
LID_T = 1.2
H_JOINT = 14.0  # lid joint height above the base outer face

# Board (mech_outline R_PCB 29.25) and Z chain
D_PCB = 58.5
T_PCB = 1.6
Z_PCB_BOT = 5.0
H_LED = 0.65
D_LED = 8.0  # LED top to lid underside (MECH-002)

# USB-C side (MECH-004, MECH-016; ADR-0045, plan 37 section 4.1)
# J1 (GCT USB4085, 3D model of the stored board, kicad-cli glb export 2026-12-07): shell 1.8 to
# 5.0 mm above the board underside, centred on the X axis, mouth at radius 31.70 mm.
J1_ZC_ABOVE_PCB_BOT = 3.4
J1_HALF_W = 4.5
J1_SHELL_W = 8.94  # shell with round ends (3D model, not measured)
J1_SHELL_H = 3.26
J1_MOUTH_X = 31.70
USB_ZC = 5.0 + J1_ZC_ABOVE_PCB_BOT  # Z_PCB_BOT + J1 centre, 8.4
USB_FACE_X = 31.2  # flat outer face; the mouth stands 0.5 mm in front of it (plan 37 note N1)
USB_FACE_Z_TOP = H_JOINT  # the face runs from the back up to the lid joint
USB_PAD_X = 29.9  # inner face of the thicker wall behind the flat face
USB_PAD_HALF_W = 9.0
USB_OPEN_W = 10.6  # opening with round ends
USB_OPEN_H = 5.0
PLUG_W = 12.35  # envelope of the Type-C specification
PLUG_H = 6.5
PLUG_BODY_W = 16.0  # estimate for common cables (assumption A3 of plan 37)
PLUG_BODY_H = 9.0

# Snap hooks on the board edge (MECH-009), in the top-side keep-outs of the board
# (mech_outline hook_keepouts: POST_AZ, HOOK_OVERLAP 0.6, POST_TANG 4.0)
HOOK_COUNT = 3
HOOK_DEG = (30.0, 150.0, 270.0)  # was 60, 180, 300 on the 46 mm board
HOOK_R = D_PCB / 2.0
HOOK_LIP = 0.6  # lip over the board edge (was 0.8; the board keeps 0.6 mm free)
HOOK_W = 4.0

# Parts that hold the board (MECH-009, MECH-016; plan 37 section 4.2)
LIP_DEG = (30.0, -30.0)  # solid lips beside the connector
SPRING_DEG = (150.0, 270.0)  # spring hooks: nose at this angle
SPRING_T = 1.0  # finger thickness, bends in the plane of the print layers
SPRING_SPACE = 0.7  # space behind the finger
SPRING_ARC_DEG = 24.0  # nose to root
SPRING_Z = (2.4, 7.8)
SPRING_BEND = 0.6  # the board bends the nose by the lip width
STOP_DEG = (128.0, 232.0)  # solid stops for a push on the plug
STOP_W = 6.0
STOP_BELOW_TOP = 0.2  # stop top below the board top
EDGE_CLEAR = 0.2  # hooks, lips, stops and key to the board edge
USB_POST_DEG = (17.0, -17.0)  # more posts below the connector
KEY_DEG = 90.0  # key in the notch of the board (mech_outline: notch radius 1.5)
KEY_R = 1.3
KEY_NOTCH_R = 1.5
RIB_W = 1.0  # crush rib under each lip and nose
RIB_H = 0.5

# Annular bayonet on the back (MECH-007, ADR-0014)
BAY_R_IN = 16.3
BAY_R_OUT = 21.0
BAY_DEPTH = 1.2
BAY_LUGS = 3
BAY_LUG_W = 1.2  # lug height: lip 0.4 + head 0.8 (reading of "lugs of 1.2 mm")
BAY_TURN_DEG = 30.0
# Concept of the lock (assumption, not yet in a requirement): a lip narrows the groove opening
# at the back face in the lock sectors; a T-shaped lug head turns in behind the lip.
BAY_LIP_W = 0.7  # radial overlap of the lip on each side of the groove
BAY_LIP_T = 0.4  # lip thickness, one print layer pair at the bed
BAY_LUG_ARC_DEG = 26.0  # angular size of one lug (20 before plan 37: the lip stress)
BAY_STOP_DEG = 1.0  # the solid stop ends the turn this far after the lock position
BAY_ENTRY_DEG = 30.0  # entry sector: groove fully open
BAY_CLEAR = 0.3  # radial clearance lug to groove (FDM)
BAY_CLEAR_Z = 0.2  # axial clearance of the head behind the lip

# Lid joint (plan 05 section 4.3; the spigot sits on a chamfered inner ledge of the wall)
SPIGOT_T = 1.15
SKIRT_T = 0.8  # two print lines (plan 05 had 0.9)
SPIGOT_CLEAR = 0.35
Z_SPIGOT_TOP = Z_PCB_BOT + T_PCB + H_LED + D_LED  # lid underside, 15.25
LEDGE_Z = 12.8  # the wall steps in from here up to H_JOINT
LID_HOOK_DEG = (60.0, 180.0, 300.0)  # lid snap bumps and grooves
LID_BUMP = 0.3  # bump depth into the groove
LID_HOOK_W = 4.0

# PCB posts (plan 05 section 4.3), in the bottom-side keep-outs of the board
# (mech_outline post_keepouts: r_post = R_PCB - 2.0, POST_RAD 2.0, POST_TANG 4.0)
POST_H = 3.0
POST_R = D_PCB / 2.0 - 2.0  # 27.25 (21.0 on the 46 mm board)
POST_PAD_W = 4.0  # tangential
POST_PAD_R = 2.0  # radial (1.0 on the 46 mm board)
POST_DEG = (30.0, 150.0, 270.0)  # none at the USB-C azimuth 0 or on the antenna axis 180

# Centre button (plan 17; ADR-0026 S2: Omron B3U-1000P at the board centre; ADR-0027: disc of about
# 11 mm radius). Supersedes the side hole of plan 05 (BTN_D, BTN_DEG, BTN_Z_ABOVE_PCB, removed).
# Frame: the housing axis, +X towards the USB-C window, Z from the base outer face.
Z_PCB_TOP = Z_PCB_BOT + T_PCB  # 6.6
Z_LID_BOT = Z_PCB_TOP + H_LED + D_LED  # 15.25, the lid underside (= the spigot top)
Z_LID_TOP = Z_LID_BOT + LID_T  # 16.45
# Switch SW1, B3U-1000P (hw/evidence/parts/sw-b3u-1000p.yaml; stored board: (40, 40), rotation 0)
SW_XY = (0.0, 0.0)
SW_BODY_X = 3.0
SW_BODY_Y = 2.5
SW_BODY_H = 1.2  # ASSUMPTION A1: headline height read as the body
SW_H = 1.6  # plunger top above the PCB top (type table)
SW_ACT_D = 1.5  # plunger diameter (drawing, not text-checked)
SW_CLICK_MAX = 0.35  # pre-travel 0.15 +0.2/-0.1 mm, largest value
SW_FREE_TRAVEL = SW_H - SW_BODY_H  # 0.4, ASSUMPTION A1: plunger top to body top
SW_PLACE = 0.10  # ASSUMPTION: placement of SW1 on the board by the assembler
Z_SW_TOP = Z_PCB_TOP + SW_H  # 8.2
# Stand-ins of the stored board near the button (interference check only)
CLED_R = 6.4  # centre LEDs D33 to D36
CLED_DEG = (45.0, 135.0, 225.0, 315.0)
CLED_SIZE = 2.0
MOD_INNER_R = 11.9  # module U9, inner end on the -X side
MOD_HALF_W = 6.6
MOD_STANDIN_L = 16.6  # the whole module (mech_outline MOD_L), inner end 11.9 to the board edge
H_MODULE = 2.4
H_SMALL_PART = 0.5  # 0402 parts at r = 13.4 mm, under the wall ring
Z_MODULE_TOP = Z_PCB_TOP + H_MODULE  # 9.0
# Disc, gap and flange
DISC_R = 11.0
DISC_GAP = 0.4
AP_R = DISC_R + DISC_GAP  # aperture radius in the lid plate
DISC_T = LID_T
DISC_RECESS = 0.3  # disc top below the lid top (coupons: 0, 0.15, 0.3)
FLANGE_R_IN = 10.0
FLANGE_OVERLAP = 1.0  # flange under the lid plate beyond the aperture (> the largest disc shift)
FLANGE_R_OUT = AP_R + FLANGE_OVERLAP
FLANGE_T = 0.8
CENTRE_CLEAR = 0.4  # flange to bore, radial (> TOL_FDM, so the disc does not bind)
BORE_R = FLANGE_R_OUT + CENTRE_CLEAR
Z_DISC_TOP = Z_LID_TOP - DISC_RECESS  # 16.15
Z_DISC_BOT = Z_DISC_TOP - DISC_T  # 14.95
Z_FLANGE_BOT = Z_LID_BOT - FLANGE_T  # 14.45
# Wall ring under the lid around the bore (MECH-015, ADR-0027), with a notch over the module
WALL_RING_T = 0.8
WALL_RING_GAP = 1.3  # wall ring bottom above the PCB top
MODULE_CLEAR = 1.0  # notch bottom above the module top
NOTCH_SIDE = 2.0  # notch beyond the module half width, each side
MOD_AZ = 180.0  # the module is on the -X side
Z_WALL_RING_BOT = Z_PCB_TOP + WALL_RING_GAP  # 7.9
Z_NOTCH_BOT = Z_MODULE_TOP + MODULE_CLEAR  # 10.0
# Stop ring (overload stop) in the bore, retained by bumps in a groove
STOP_TRAVEL = 0.5  # flange underside to the stop ring top
STOP_TOL = 0.20  # ASSUMPTION: spread of the stop travel
STOP_R_IN = 11.0
STOP_H = 1.0
STOP_OUTER_CLEAR = 0.15  # the split ring springs out to the bore
STOP_MIN_OVERLAP = 0.4  # one line under the flange
STOP_BUMP = 0.3
STOP_BUMPS = 3
STOP_BUMP_W = 2.0
STOP_GROOVE_H = 0.5
STOP_BUMP_H = STOP_GROOVE_H - 0.1  # 0.05 mm clear of each groove face
STOP_SLOT = 2.0  # split ring: closing the slot shrinks the radius by more than the bump depth
GROOVE_DEPTH = STOP_BUMP + 0.05  # radial depth of the groove in the bore
Z_STOP_TOP = Z_FLANGE_BOT - STOP_TRAVEL  # 13.95
Z_STOP_BOT = Z_STOP_TOP - STOP_H  # 12.95
Z_GROOVE_BOT = Z_STOP_BOT + (STOP_H - STOP_GROOVE_H) / 2.0  # 13.2
# Plunger: column under the disc, pad over the switch (geometry placeholder P1 of plan 17)
# Column 4 mm across (was 2 mm; owner 2026-12-07: "too weak and fragile"): at the [20] N overload
# with a 0.3 side share the root stress is 5.8 MPa against 20 MPa across FDM layers (assumed),
# test_button_disc.py. A cone at the plate removes the sharp inner corner.
PLUNGER_R = 2.0
PLUNGER_ROOT_R = 3.5  # cone radius at the plate underside
PLUNGER_ROOT_H = 1.5  # cone height below the plate
PAD_R = 2.8  # covers the located lateral worst case (check_tolerance)
PAD_T = 0.6
PLUNGER_GAP = 0.1  # pad bottom above the switch plunger top at rest
Z_PAD_BOT = Z_SW_TOP + PLUNGER_GAP  # 8.3
HOOK_CLEAR = 0.2  # hook arm to the board edge (housing.py: the arm at HOOK_R + 0.2)
BOARD_FLOAT = 0.4  # the board can rise to the hook lip (housing.py: the lip at the board top + 0.4)

# Release finger of an accessory and its tracks in the back of the base (MECH-007, plan 37 4.3).
# The finger bends in the plane of the print layers. Angles: housing frame, unit locked.
NUB_R = 25.8
NUB_HALF_R = 1.0  # radial half size of the nub
NUB_HALF_DEG = 2.7
NUB_H = 1.0  # above the ring
NUB_DEG = 180.0  # locked place; the two other tracks are 120 degrees apart
NUB_CATCH = 0.9  # depth of the straight face that blocks a turn back
NUB_PLAY_DEG = 0.9  # nub to that face
TRACK_DEPTH = 1.2
TRACK_R_IN = NUB_R - NUB_HALF_R - 1.4  # 23.4, room for the bend
TRACK_R_OUT = NUB_R + NUB_HALF_R + 0.2  # 27.0
FINGER_T = 1.5
FINGER_L = 17.0  # root to nub, along the arc
FINGER_H = 4.7

# Label area (MECH-006)
LABEL_CIRCLE_D = 21.0

# FDM assumptions (not measured, see the report)
TOL_FDM = 0.30  # feature size
TOL_FDM_FINE = 0.20  # small features
TOL_PCB_D = 0.20  # board outline (routed edge, plan 34 L7 and the fab page read on 2026-12-24)
TOL_PCB_T = 0.16
TOL_PLACE = 0.30  # placement of parts
NOZZLE = 0.4


class HousingProfile:
    """The numbers of `pcb_gap` for another board than the module values: outer and board
    diameter, wall, FDM tolerances (mm). The module values are the board (test_housing_board.py
    ties them to `mech_outline`); the record of the old board went in plan 20 S2.
    """

    def __init__(self, d_out: float, d_pcb: float, wall: float) -> None:
        self.D_OUT = d_out
        self.D_PCB = d_pcb
        self.WALL = wall
        self.TOL_FDM = TOL_FDM
        self.TOL_PCB_D = TOL_PCB_D
        self.TOL_PLACE = TOL_PLACE
