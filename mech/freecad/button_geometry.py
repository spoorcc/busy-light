# SPDX-License-Identifier: Apache-2.0
"""Shared centre button geometry: lid aperture, wall ring, disc, stop ring, board stand-ins.

Traces to MECH-004 (finger access to the button) and MECH-015 (border of the centre button);
ADR-0026 (S2: Omron B3U-1000P at the board centre) and ADR-0027 (disc of about 11 mm radius, wall
ring). Design note: docs/plans/17-centre-button-housing.md. Values: mech/analysis/housing_params.py.

Library for housing.py and coupons.py (run alone it does nothing).
Frame: the housing axis at the origin, +X towards the USB-C window, Z from the base outer face.
The disc is drawn at rest (flange against the lid underside). The disc support springs are not
modelled (open in ADR-0026); the plunger is the rigid placeholder P1 of plan 17.
"""

import math
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
import housing_params as p  # noqa: E402

V = App.Vector
EPS = 0.01  # overlap so that fused parts share volume, mm
STOP_SLOT_DEG = 0.0  # the slot of the split stop ring
STOP_BUMP_DEG = (60.0, 180.0, 300.0)


def cyl(r, h, z=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z))


def tube(r_in, r_out, z0, z1):
    return cyl(r_out, z1 - z0, z0).cut(cyl(r_in, z1 - z0, z0))


def rot_z(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), deg)
    return s


def radial_box(r0, r1, width, z0, z1, az):  # noqa: PLR0913, PLR0917
    """Box from radius r0 to r1, `width` across, z0 to z1, centred on azimuth az (degrees)."""
    return rot_z(Part.makeBox(r1 - r0, width, z1 - z0, V(r0, -width / 2.0, z0)), az)


def aperture_cut():
    """The hole of the disc through the lid plate."""
    return cyl(p.AP_R, p.LID_T + 2 * EPS, p.Z_LID_BOT - EPS)


def wall_ring(z_bot=p.Z_WALL_RING_BOT, notch=True):
    """Wall ring under the lid plate around the bore, with the groove of the stop ring.

    The top reaches EPS into the plate so that the fuse gives one solid. With `notch`, the ring
    stops MODULE_CLEAR above the module on its side (plan 17 section 4.2).
    """
    r_out = p.BORE_R + p.WALL_RING_T
    ring = tube(p.BORE_R, r_out, z_bot, p.Z_LID_BOT + EPS)
    groove = tube(
        p.BORE_R - EPS, p.BORE_R + p.GROOVE_DEPTH, p.Z_GROOVE_BOT, p.Z_GROOVE_BOT + p.STOP_GROOVE_H
    )
    ring = ring.cut(groove)
    if notch:
        half = p.MOD_HALF_W + p.NOTCH_SIDE
        cut = Part.makeBox(
            r_out + 1.0, 2 * half, p.Z_NOTCH_BOT - z_bot + 1.0, V(0.0, -half, z_bot - 1.0)
        )
        ring = ring.cut(rot_z(cut, p.MOD_AZ))
    return ring


def disc(recess=p.DISC_RECESS, plate_t=p.DISC_T, disc_r=p.DISC_R):
    """Disc part: plate, rim down to the flange, flange under the lid plate, plunger and pad."""
    z_top = p.Z_LID_TOP - recess
    z_plate_bot = z_top - plate_t
    plate = cyl(disc_r, plate_t, z_plate_bot)
    rim = tube(p.FLANGE_R_IN, disc_r, p.Z_LID_BOT - EPS, z_top)
    flange = tube(p.FLANGE_R_IN, p.FLANGE_R_OUT, p.Z_FLANGE_BOT, p.Z_LID_BOT)
    z_pad_top = p.Z_PAD_BOT + p.PAD_T
    column = cyl(p.PLUNGER_R, z_plate_bot + EPS - (z_pad_top - EPS), z_pad_top - EPS)
    root = Part.makeCone(
        p.PLUNGER_R,
        p.PLUNGER_ROOT_R,
        p.PLUNGER_ROOT_H + EPS,
        V(0, 0, z_plate_bot - p.PLUNGER_ROOT_H),
    )
    pad = cyl(p.PAD_R, p.PAD_T, p.Z_PAD_BOT)
    return plate.fuse(rim).fuse(flange).fuse(column).fuse(root).fuse(pad).removeSplitter()


def stop_ring():
    """Split stop ring with three bumps that snap into the groove of the bore."""
    r_out = p.BORE_R - p.STOP_OUTER_CLEAR
    ring = tube(p.STOP_R_IN, r_out, p.Z_STOP_BOT, p.Z_STOP_TOP)
    slot = radial_box(
        p.STOP_R_IN - 1.0,
        r_out + 1.0,
        p.STOP_SLOT,
        p.Z_STOP_BOT - 1.0,
        p.Z_STOP_TOP + 1.0,
        STOP_SLOT_DEG,
    )
    ring = ring.cut(slot)
    z0 = p.Z_GROOVE_BOT + (p.STOP_GROOVE_H - p.STOP_BUMP_H) / 2.0
    for az in STOP_BUMP_DEG:
        bump = radial_box(
            r_out - EPS, p.BORE_R + p.STOP_BUMP, p.STOP_BUMP_W, z0, z0 + p.STOP_BUMP_H, az
        )
        ring = ring.fuse(bump)
    return ring.removeSplitter()


def board_standins():
    """Switch body and actuator, inner end of the module, the four centre LEDs (board-p1 rev 8)."""
    sx, sy = p.SW_XY
    body = Part.makeBox(
        p.SW_BODY_X,
        p.SW_BODY_Y,
        p.SW_BODY_H,
        V(sx - p.SW_BODY_X / 2, sy - p.SW_BODY_Y / 2, p.Z_PCB_TOP),
    )
    actuator = Part.makeCylinder(p.SW_ACT_D / 2.0, p.SW_H, V(sx, sy, p.Z_PCB_TOP))
    module = rot_z(
        Part.makeBox(
            p.MOD_STANDIN_L,
            2 * p.MOD_HALF_W,
            p.H_MODULE,
            V(p.MOD_INNER_R, -p.MOD_HALF_W, p.Z_PCB_TOP),
        ),
        p.MOD_AZ,
    )
    out = {"switch": body.fuse(actuator), "module": module}
    for k, az in enumerate(p.CLED_DEG):
        a = math.radians(az)
        c = V(p.CLED_R * math.cos(a), p.CLED_R * math.sin(a), p.Z_PCB_TOP)
        led = Part.makeBox(
            p.CLED_SIZE, p.CLED_SIZE, p.H_LED, V(-p.CLED_SIZE / 2, -p.CLED_SIZE / 2, 0)
        )
        led.rotate(V(0, 0, 0), V(0, 0, 1), az)
        led.translate(c)
        out[f"centre_led_{k + 1}"] = led
    return out
