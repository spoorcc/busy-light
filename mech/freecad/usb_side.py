# SPDX-License-Identifier: Apache-2.0
"""USB side of the base and the parts that hold the board (library for housing.py).

Traces to MECH-004, MECH-009 and MECH-016 (ADR-0045, plan 37 sections 4.1 and 4.2).
Flat face with an opening around the connector; two solid stops take a push on the plug; two solid
lips and two spring hooks hold the board down; a key in the notch of the board sets the position.
"""

import sys

import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import bayonet_geometry as bg  # noqa: E402
import housing_params as p  # noqa: E402
import shapes as sh  # noqa: E402

R_OUT = p.D_OUT / 2.0
R_IN = R_OUT - p.WALL
R_EDGE = p.D_PCB / 2.0
Z_LIP = p.Z_PCB_TOP + p.BOARD_FLOAT
LIP_H = 0.8
NEAR = 1e-2
INTO_WALL = 0.2  # overlap of a part with the wall, for one solid


def flat_face(base):
    """Wall behind the connector: thicker inside, flat outside, with the opening."""
    pad = sh.box(
        (p.USB_PAD_X, -p.USB_PAD_HALF_W, p.FLOOR),
        (R_OUT, p.USB_PAD_HALF_W, p.H_JOINT),
    ).common(sh.cyl(R_OUT, p.H_JOINT))
    base = base.fuse(pad)
    base = base.cut(sh.box((p.USB_FACE_X, -R_OUT, -1.0), (R_OUT + 5.0, R_OUT, p.USB_FACE_Z_TOP)))
    return base.cut(
        sh.stadium(p.USB_PAD_X - 1.0, R_OUT + 1.0, p.USB_OPEN_W, p.USB_OPEN_H, p.USB_ZC)
    )


def _lip(deg):
    arm = sh.radial_box(
        (p.HOOK_R + p.EDGE_CLEAR, R_IN + INTO_WALL), p.HOOK_W, (p.FLOOR, Z_LIP), deg
    )
    nose = sh.radial_box(
        (p.HOOK_R - p.HOOK_LIP, R_IN + INTO_WALL), p.HOOK_W, (Z_LIP, Z_LIP + LIP_H), deg
    )
    return arm.fuse(nose)


def spring_radii():
    """Inner and outer radius of the finger."""
    outer = R_IN - p.SPRING_SPACE
    return outer - p.SPRING_T, outer


def spring_hook(deg):
    """Finger along the wall with a nose over the board; a slope of 45 degrees on the nose."""
    r0, r1 = spring_radii()
    z0, z1 = p.SPRING_Z
    dims = (z1 - z0, z0)
    s = bg.sector(r1, r0, dims, deg - 4.0, p.SPRING_ARC_DEG + 4.0)
    s = s.fuse(bg.sector(R_IN + INTO_WALL, r0, dims, deg + p.SPRING_ARC_DEG, 5.0))
    r_tip, half = p.HOOK_R - p.HOOK_LIP, p.HOOK_W / 2
    back = r0 + p.SPRING_T / 2
    side = [
        (r_tip, -half, Z_LIP),
        (r_tip, -half, Z_LIP + 0.2),
        (r_tip + z1 - Z_LIP - 0.2, -half, z1),
        (back, -half, z1),
        (back, -half, Z_LIP),
    ]
    return s.fuse(sh.rot_z(sh.prism(side, (0, p.HOOK_W, 0)), deg))


def _rib(deg):
    """Crush rib under a lip: it ends 0.1 mm below the nominal top of the board."""
    return sh.radial_box(
        (p.HOOK_R - p.HOOK_LIP, p.HOOK_R + p.EDGE_CLEAR),
        p.RIB_W,
        (Z_LIP - p.RIB_H, Z_LIP + 0.1),
        deg,
    )


def board_supports(ribs=True):
    """List of solids to add to the base (the three posts of POST_DEG are in housing.py)."""
    out = [_lip(a) for a in p.LIP_DEG]
    out += [spring_hook(a) for a in p.SPRING_DEG]
    out += [
        sh.radial_box(
            (p.POST_R - p.POST_PAD_R / 2, p.POST_R + p.POST_PAD_R / 2),
            p.POST_PAD_W,
            (p.FLOOR - 0.2, p.Z_PCB_BOT),
            a,
        )
        for a in p.USB_POST_DEG
    ]
    out += [
        sh.radial_box(
            (R_EDGE + p.EDGE_CLEAR, R_IN + INTO_WALL),
            p.STOP_W,
            (p.FLOOR - 0.1, p.Z_PCB_TOP - p.STOP_BELOW_TOP),
            a,
        )
        for a in p.STOP_DEG
    ]
    key = sh.cyl(p.KEY_R, p.Z_PCB_TOP - p.FLOOR + 0.2, (R_EDGE, 0, p.FLOOR - 0.2))
    out.append(sh.rot_z(key, p.KEY_DEG))
    out.append(
        sh.radial_box((R_EDGE, R_IN + INTO_WALL), 2 * p.KEY_R, (p.FLOOR, p.Z_PCB_TOP), p.KEY_DEG)
    )
    if ribs:
        out += [_rib(a) for a in (*p.LIP_DEG, *p.SPRING_DEG)]
    return out


# Stand-ins for the interference checks
def board(extra_d=0.0, z=p.Z_PCB_BOT):
    """The board with its notch; extra_d is added to the diameter."""
    disc = sh.cyl(R_EDGE + extra_d / 2, p.T_PCB, (0, 0, z))
    notch = sh.rot_z(sh.cyl(p.KEY_NOTCH_R, p.T_PCB + 2, (R_EDGE, 0, z - 1)), p.KEY_DEG)
    return disc.cut(notch)


def shell():
    """The metal shell of J1 with its round ends."""
    return sh.stadium(22.5, p.J1_MOUTH_X, p.J1_SHELL_W, p.J1_SHELL_H, p.USB_ZC)


def plug(body_w=p.PLUG_W, body_h=p.PLUG_H, depth=0.0):
    """Plug with a body of the given size; depth: how far it stands deeper than the mouth."""
    x = p.J1_MOUTH_X - depth
    body = sh.box(
        (x, -body_w / 2, p.USB_ZC - body_h / 2), (x + 25.0, body_w / 2, p.USB_ZC + body_h / 2)
    )
    return body.fuse(sh.stadium(x - 6.6, x + 0.1, 8.3, 2.5, p.USB_ZC))


def angled_plug():
    """Plug whose cable leaves to the back ("up/down" angle), 10.9 wide (plan 37 section 4.9)."""
    x = p.J1_MOUTH_X
    body = sh.box((x, -5.45, p.USB_ZC - 14.5), (x + 10.5, 5.45, p.USB_ZC + 3.25))
    body = sh.rounded(body, 3.0, lambda e: abs(e.Vertexes[0].X - e.Vertexes[-1].X) < NEAR)
    return body.fuse(sh.stadium(x - 6.6, x + 0.1, 8.3, 2.5, p.USB_ZC))


def compound(shapes):
    return Part.makeCompound(shapes)
