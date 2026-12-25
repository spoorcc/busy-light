# SPDX-License-Identifier: Apache-2.0
"""Working dimensions of the accessories (MECH-017, MECH-018, MECH-019; ADR-0045, plan 37).

One source for the generators in mech/freecad/ and the checks. Units: mm, degrees, g, N.
All values are working values until the prints of plan 37 row M9.
"""

# All accessories
RING_T = 5.0  # body thickness, the mating face is at z 0
RING_R_IN = 14.0  # the label stays free (MECH-006)
JOINT_PLAY = 0.15  # on each side of a joint
CLICK_H = 0.3  # click edge of an arm joint, slopes of 45 degrees
ARROW_L = 2.4  # arrow to the cable
ARROW_W = 4.0
ARROW_DEPTH = 0.4

# Screw ring (MECH-019)
SCREW_R = 25.8
SCREW_DEG = (0.0, 75.0, 285.0)  # housing frame, marked lock position
SCREW_HOLE_D = 4.2
SCREW_HEAD_D = 8.4  # countersunk head of a 4 mm screw
SCREW_PAD_OUT = 1.6  # thumb pad outside the ring
ANTENNA_BOX_X = -7.4  # MECH-003: 15 mm around the antenna; the box ends here
ANTENNA_BOX_HALF_Y = 21.6

# Head of the desk stand
STAND_HEAD_R = 28.0
HEAD_PAD_R = 29.6  # thumb pad, behind the light
ARM_W = 18.0
ARM_END = 47.0  # from the axis of the light
ARM_CLICK = 3.0  # click edge from the end of the arm
TILT_DEG = 40.0  # face to the horizontal (MECH-017)

# Desk stand. Heights from the underside of the foot; the non-slip ring lifts it by PAD_PROUD.
PLATE_Z = 4.7  # underside of the turning plate: the cable passes below it
PLATE_R = 30.0
PLATE_NECK_R = 23.8  # groove for the clip ring
PLATE_RIM_R = 25.0
PLATE_H = 11.7
PLATE_ARM_Y = -22.0  # middle of the arm end
PLATE_ARM_Z = PLATE_Z + 4.2
HOLE_R = 10.0  # a plug goes through
HOLE_Y = 10.5
SEAT_PLAY = 0.3
THROAT_R = PLATE_RIM_R + SEAT_PLAY
FOOT_R = 48.0
FOOT_H = PLATE_Z + 7.7
RECESS_R = 27.0
CLIP_R = 26.0  # clip ring, outer radius; it holds the plate in the foot
CLIP_R_IN = 24.0
CLIP_KEY_W = 3.0
TOOTH_R = 26.7
TOOTH_DEG = 8.0
TURN_DEG = 150.0  # to each side
CHANNEL_R = 2.6  # cable channel in the foot
CHANNEL_NOSE_R = 1.1
CHANNEL_NOSE_X = 3.0
CABLE_D = 4.5  # largest cable
LOOP_SPARE = 30.0  # loose length of the cable between the plug and the channel (guide)
TPU_R = (37.0, 46.0)  # non-slip ring
TPU_T = 1.6
TPU_RECESS = 0.8
TPU_EXCESS = 0.2
PAD_PROUD = TPU_T - TPU_RECESS

# Monitor mount (MECH-018). Frame: x along the edge, y 0 the front face of the monitor and +y to
# the rear, z 0 the top edge of the monitor.
MON_HEAD_R = 27.5
NECK_HALF_W = 13.0
NECK_END = 35.5
NECK_CLICK = 1.5
NECK_SLIT = 2.3  # for the rib in the slot: without it the bridge is 26 mm
MON_BACK_Y = 3.0  # back face of the light
MON_NECK_Z = 1.5  # end of the neck
MON_AXIS_Z = MON_NECK_Z + NECK_END  # 37.0
CRESCENT_R = (35.0, 42.0)
CRESCENT_HALF_DEG = 29.0
CRESCENT_T = 2.2
POD_HALF_X = 18.0
POD_Y = 3.1
POD_DEPTH = 10.7
POD_H = 10.4
FLOOR_T = 1.35  # below the neck
FRONT_WALL_H = 4.2
TONGUE_W = 12.0
TONGUE_T = 4.0
TONGUE_END = 64.0
TOOTH_PITCH = 1.0
TOOTH_DEPTH = 0.8
TOOTH_Y = (24.0, 62.0)
TOOTH_HALF_W = 3.2
JAW_DISC_R = 15.0
JAW_DISC_T = 2.6
JAW_DROP = 17.0  # disc centre below the edge
JAW_HALF_W = 9.5
JAW_BACK = 6.0  # the sleeve starts this far behind the disc
JAW_END = 22.0
JAW_STRIP_Z = (-3.2, -0.2)
JAW_TOP = 7.6
SPRING_ROOT_Y = 5.0
SPRING_PAWL_Y = 17.5
SPRING_T = 1.4
SPRING_HALF_W = 3.1
PAWL_H = 0.7  # above the strip; 0.5 mm goes into the teeth
MON_T = (8.0, 40.0)  # thickness of a monitor
MON_PADS = 2.0  # two soft pads of 1 mm
CABLE_HOOK_R_IN = 2.5
CABLE_HOOK_WALL = 1.8
CABLE_HOOK_MOUTH = 3.4

# Weights and centres (x, y, z) in the stand at turn 0, printed solid, 1.27 g/cm3. The generator
# accessory_desk_stand.py compares them with the model. Unit: base, lid, disc, board.
DENSITY = 1.27e-3  # g/mm3, PETG
BOARD_G = 12.0  # estimate
STAND_MASS = {
    "unit": (31.9, (-0.4, 7.5, 46.8)),
    "head": (13.8, (0.5, 9.2, 35.1)),
    "plate": (30.0, (0.0, -0.8, 11.0)),
    "foot": (73.2, (0.0, -0.3, 6.2)),
}
BUTTON_AT = (0.0, 2.0, 53.4)  # centre of the button disc


def nominal_jaw_gaps() -> tuple[float, float, float]:
    """Distance from the jaw to the lip: 8 mm without pads, then 20 and 40 mm with pads."""
    return (MON_T[0], 20.0 + MON_PADS, MON_T[1] + MON_PADS)
