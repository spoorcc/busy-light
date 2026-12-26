# SPDX-License-Identifier: Apache-2.0
"""Shared bayonet geometry: groove, tracks and lugs, and the release finger of an accessory.

Traces to MECH-007, ADR-0014 and ADR-0045 (plan 37 section 4.3).

Library for housing.py, coupons.py and accessory.py (run alone it does nothing).
Per 120 degrees of the base: entry sector (groove fully open), lock sector (groove
narrowed by a lip at the back face), then a solid stop.
The accessory lug enters at the entry sector and turns BAY_TURN_DEG into the lock sector,
where the head sits behind the lip.
Angles are measured from +X, counter-clockwise. Sector k starts at 90 + 120 k degrees.
The finger has a nub that runs in a track beside the groove and falls behind a straight face at
the end of the turn. A press on the pad of the finger, to the axis, frees it.
"""

import math
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
import housing_params as p  # noqa: E402

V = App.Vector
LUG_START_DEG = 0.5 * (p.BAY_ENTRY_DEG - p.BAY_LUG_ARC_DEG)  # lug in the entry sector
# the lock sector ends BAY_STOP_DEG after the locked lug
LOCK_DEG = LUG_START_DEG + p.BAY_LUG_ARC_DEG + p.BAY_TURN_DEG - p.BAY_ENTRY_DEG + p.BAY_STOP_DEG
FINGER_TIP_DEG = p.NUB_HALF_DEG + 7.8  # end of the finger after the nub centre


def sector(r_out, r_in, dims, start_deg, span_deg):
    """Annular sector r_in..r_out; dims = (height, z); from start_deg over span_deg."""
    h, z = dims
    outer = Part.makeCylinder(r_out, h, V(0, 0, z), V(0, 0, 1), span_deg)
    if r_in > 0:
        outer = outer.cut(Part.makeCylinder(r_in, h, V(0, 0, z)))
    outer.rotate(V(0, 0, 0), V(0, 0, 1), start_deg)
    return outer


def start_of(k):
    return 90.0 + 120.0 * k


def groove_cut():
    """Solid to remove from the base: the groove minus the lock lips."""
    groove = sector(p.BAY_R_OUT, p.BAY_R_IN, (p.BAY_DEPTH, 0.0), 0.0, 360.0)
    for k in range(p.BAY_LUGS):
        a0 = start_of(k) + p.BAY_ENTRY_DEG
        for r_a, r_b in (
            (p.BAY_R_IN + p.BAY_LIP_W, p.BAY_R_IN),
            (p.BAY_R_OUT, p.BAY_R_OUT - p.BAY_LIP_W),
        ):
            groove = groove.cut(sector(r_a, r_b, (p.BAY_LIP_T, 0.0), a0, LOCK_DEG))
        # stop: the rest up to the next entry sector is solid, so the ring cannot turn on
        a_stop = a0 + LOCK_DEG
        groove = groove.cut(
            sector(
                p.BAY_R_OUT,
                p.BAY_R_IN,
                (p.BAY_DEPTH, 0.0),
                a_stop,
                120.0 - p.BAY_ENTRY_DEG - LOCK_DEG,
            )
        )
    return groove


def accessory_ring(r_inner=14.0, r_outer=None, thick=3.0):
    """Ring-shaped accessory blank: body under the back face (z -thick..0), three T-lugs above z 0.
    Placed in the entry position (lugs in the entry sectors)."""
    r_outer = r_outer if r_outer is not None else p.D_OUT / 2.0
    body = sector(r_outer, r_inner, (thick, -thick), 0.0, 360.0)
    r_in_n = p.BAY_R_IN + p.BAY_LIP_W + p.BAY_CLEAR
    r_out_n = p.BAY_R_OUT - p.BAY_LIP_W - p.BAY_CLEAR
    r_in_h = p.BAY_R_IN + p.BAY_CLEAR
    r_out_h = p.BAY_R_OUT - p.BAY_CLEAR
    z_head = p.BAY_LIP_T + p.BAY_CLEAR_Z
    h_head = p.BAY_DEPTH - p.BAY_CLEAR_Z - z_head
    for k in range(p.BAY_LUGS):
        a0 = start_of(k) + LUG_START_DEG
        body = body.fuse(sector(r_out_n, r_in_n, (z_head + 0.01, 0.0), a0, p.BAY_LUG_ARC_DEG))
        body = body.fuse(sector(r_out_h, r_in_h, (h_head, z_head), a0, p.BAY_LUG_ARC_DEG))
    return body.removeSplitter()


def _track_narrowing():
    """Narrow place before the end of a track: a slope, then a straight face behind the nub."""
    a1 = p.NUB_DEG - p.NUB_HALF_DEG - p.NUB_PLAY_DEG
    a0, am = a1 - 3.0, a1 - 9.0
    r_in, r_out = p.NUB_R + p.NUB_HALF_R - p.NUB_CATCH, p.TRACK_R_OUT + 0.6

    def pt(r, a):
        return V(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0)

    pts = [pt(r_out, am), pt(r_in, a0), pt(r_in, a1), pt(r_out, a1), pt(r_out, am)]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, p.TRACK_DEPTH + 0.05))


def tracks_cut():
    """Solid to remove from the back of the base: one track for each of the lock positions."""
    a0 = p.NUB_DEG - p.BAY_TURN_DEG - p.NUB_HALF_DEG - 2.0
    span = p.BAY_TURN_DEG + 2 * p.NUB_HALF_DEG + 4.0
    one = sector(p.TRACK_R_OUT, p.TRACK_R_IN, (p.TRACK_DEPTH, 0.0), a0, span)
    one = one.cut(_track_narrowing())
    out = one
    for k in range(1, p.BAY_LUGS):
        out = out.fuse(turned(one, 120.0 * k))
    return out


def with_finger(body, thick, r_body, r_pad):
    """Cut the release finger free in an accessory body (entry position, body z -thick..0).

    r_body: outer radius of the body there; r_pad: outer radius of the thumb pad.
    """
    az = p.NUB_DEG - p.BAY_TURN_DEG
    span = math.degrees(p.FINGER_L / p.NUB_R)
    r0, r1 = p.NUB_R - p.FINGER_T / 2, p.NUB_R + p.FINGER_T / 2
    tip, end = az + FINGER_TIP_DEG, az + FINGER_TIP_DEG + 1.2
    full = (thick + 2.0, -thick - 1.0)
    room = sector(r0, r0 - 1.4, full, az - span, end - az + span)
    room = room.fuse(sector(r1 + 1.35, r1 - 0.01, full, az - span, end - az + span))
    room = room.fuse(sector(r1, r0, full, tip - 0.1, end - tip + 0.1))
    room = room.fuse(sector(r_body + 9.0, r0 - 1.4, full, az - 4.5, end - az + 4.5))
    dims = (p.FINGER_H, -thick)
    finger = sector(r1, r0, dims, az - span - 3.0, tip - az + span + 3.0)
    finger = finger.fuse(sector(r_pad, r0, dims, az - 3.0, tip - az + 3.0)).removeSplitter()
    corners = [
        e
        for e in finger.Edges
        if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > p.FINGER_H - 0.1
        and math.hypot(e.CenterOfMass.x, e.CenterOfMass.y) > r_pad - 0.05
    ]
    finger = finger.makeFillet(1.2, corners)
    nub = sector(
        p.NUB_R + p.NUB_HALF_R,
        p.NUB_R - p.NUB_HALF_R,
        (p.NUB_H + thick - p.FINGER_H + 0.1, -thick + p.FINGER_H - 0.1),
        az - p.NUB_HALF_DEG,
        2 * p.NUB_HALF_DEG,
    )
    return body.cut(room).fuse(finger).fuse(nub).removeSplitter()


def turned(shape, deg, dz=0.0):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), deg)
    s.translate(V(0, 0, dz))
    return s
