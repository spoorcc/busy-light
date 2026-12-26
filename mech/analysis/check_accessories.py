#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Checks of the USB loads, the lock and the accessories (plan 37 rows M3 to M6).

MECH-004, MECH-007, MECH-008, MECH-009, MECH-016, MECH-017, MECH-018.

Run: python3 -I mech/analysis/check_accessories.py   (standard library only)
Analysis only: beam formulas and rigid bodies. The material values are assumptions and nothing is
measured. Exit code 1 when a check fails.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accessory_params as a  # noqa: E402
import housing_params as p  # noqa: E402

E_PETG = 1500.0  # MPa, plan 17 (assumption)
STRESS_ACROSS = 20.0  # MPa, limit across the print layers (assumption, test_button_disc.py)
STRESS_ALONG = 30.0  # MPa, limit in the plane of the layers (assumption)
G = 9.81e-3  # N per g
PLUG_PUSH_N = 20.0  # MECH-016
PLUG_SIDE_N = 10.0
BUTTON_N = 5.0  # MECH-017, MECH-018
BUTTON_OFF = 9.0  # mm from the centre
PULL_SIDE_N = 15.0  # MECH-008 amendment
PULL_STRAIGHT_N = 60.0
PULL_OUT_MM = 20.0
CABLE_PULL_N = 3.0  # MECH-017
SIDE_MOVE_LIMIT = 0.7  # mm, MECH-016
PUSH_MOVE_LIMIT = 0.5
NUB_HOLD_MIN = 0.4  # mm, plan 37 section 6
NUB_TOL = 0.4  # mm, plan 37 section 4.3
MIN_WALL = 0.8

Vec = tuple[float, float, float]


def cantilever(thick: float, width: float, length: float, bend: float) -> dict[str, float]:
    """End-loaded beam: strain, stress (MPa) and force (N) for a bend at its end."""
    strain = 1.5 * thick * bend / length**2
    force = E_PETG * width * thick**3 * bend / (4.0 * length**3)
    return {"strain": strain, "stress": strain * E_PETG, "force": force}


def spring_hook() -> dict[str, float]:
    r_mid = p.D_OUT / 2 - p.WALL - p.SPRING_SPACE - p.SPRING_T / 2
    length = math.radians(p.SPRING_ARC_DEG) * r_mid
    height = p.SPRING_Z[1] - p.SPRING_Z[0]
    out = cantilever(p.SPRING_T, height, length, p.SPRING_BEND)
    out["length"] = length
    return out


def finger() -> dict[str, float]:
    out = cantilever(p.FINGER_T, p.FINGER_H, p.FINGER_L, p.NUB_CATCH)
    out["hold"] = p.NUB_CATCH - NUB_TOL
    out["in_track"] = min(p.NUB_H, p.TRACK_DEPTH)
    return out


def jaw_spring() -> dict[str, float]:
    bend = a.PAWL_H + a.JAW_STRIP_Z[1]
    return cantilever(a.SPRING_T, 2 * a.SPRING_HALF_W, a.SPRING_PAWL_Y - a.SPRING_ROOT_Y, bend)


def connector() -> dict[str, float]:
    """Place and movement of the connector mouth, and the load on the parts that hold the board.

    The tolerance is the root of the sum of the squares of the placement of J1, the board edge and
    the stops, as in check_tolerance.py for small features.
    """
    tol = math.sqrt(0.10**2 + (p.TOL_PCB_D / 2) ** 2 + p.TOL_FDM_FINE**2)
    proud = p.J1_MOUTH_X - p.USB_FACE_X
    play = p.EDGE_CLEAR / math.cos(math.radians(180.0 - p.STOP_DEG[0]))
    # across the plug: the key and the stops leave the play on the edge plus a turn at the key
    notch = p.KEY_NOTCH_R - p.KEY_R
    turn = notch / (p.D_PCB / 2)
    side = p.EDGE_CLEAR + turn * (p.J1_MOUTH_X)
    stop_n = PLUG_PUSH_N / (2 * math.cos(math.radians(180.0 - p.STOP_DEG[0])))
    height = p.Z_PCB_TOP - p.STOP_BELOW_TOP - p.FLOOR
    contact = p.STOP_W * (p.T_PCB - p.STOP_BELOW_TOP)
    lip_arm = p.HOOK_LIP + p.EDGE_CLEAR
    return {
        "proud_min": proud - play - tol,
        "proud_max": proud + play + tol,
        "push_move": play,
        "side_move": side,
        "stop_force": stop_n,
        "stop_pressure": stop_n / contact,
        "stop_shear": stop_n / (p.STOP_W * height),
        # a force across the flat of the plug lifts or presses the board at the two lips
        "lip_stress": (PLUG_SIDE_N / 2) * lip_arm / (p.HOOK_W * 0.8**2 / 6),
        "face_wall": p.USB_FACE_X - p.USB_PAD_X,
        "track_floor": p.FLOOR - p.TRACK_DEPTH,
    }


def usb_opening() -> dict[str, float]:
    """Space around the shell of the connector, less the tolerance of the opening."""
    stack = 2 * (0.10 + p.TOL_PLACE + p.TOL_FDM_FINE)
    return {
        "width": p.USB_OPEN_W - p.TOL_FDM - p.J1_SHELL_W - stack,
        "height": p.USB_OPEN_H - p.TOL_FDM - p.J1_SHELL_H - stack,
    }


def lug_load(r_body: float, force: float, arm_out: float) -> float:
    """Force on the lug nearest the cable: a pull off the back, arm_out from the axis.

    Rigid ring that turns about its edge on the other side; lugs at 0 and +-120 degrees.
    """
    r = (p.BAY_R_IN + p.BAY_R_OUT) / 2
    near, far = r_body + r, r_body - r / 2
    return force * (arm_out + r_body) * near / (near**2 + 2 * far**2)


def lip_stress(lug_n: float) -> float:
    """Bending of the two lips of the groove under one lug, load in the middle of the overlap."""
    arc = math.radians(p.BAY_LUG_ARC_DEG)
    length = arc * ((p.BAY_R_IN + p.BAY_LIP_W) + (p.BAY_R_OUT - p.BAY_LIP_W))
    arm = p.BAY_CLEAR + (p.BAY_LIP_W - p.BAY_CLEAR) / 2
    return lug_n * arm / (length * p.BAY_LIP_T**2 / 6)


# ---- desk stand
def _unit(v: Vec) -> Vec:
    n = math.sqrt(sum(x * x for x in v))
    return (v[0] / n, v[1] / n, v[2] / n)


def _stand_weight(fill: float) -> tuple[float, float, float]:
    """Weight (N) and centre (x, y); fill: mass of the printed accessory parts against solid."""
    total = sx = sy = 0.0
    for name, (grams, at) in a.STAND_MASS.items():
        m = grams if name == "unit" else grams * fill
        total, sx, sy = total + m, sx + m * at[0], sy + m * at[1]
    return total * G, sx / total, sy / total


def tip_reserve(fill: float, slant_deg: float, off: float, push: float = BUTTON_N) -> float:
    """Smallest reserve (Nmm) against tipping over the edge of the non-slip ring.

    All directions of the edge, places of the push at `off` from the centre, and directions of the
    slant. The foot is round, so a turn of the plate gives the same result; only the 0.3 mm offset
    of the weight of the foot changes, and that is left out.
    """
    weight, cx, cy = _stand_weight(fill)
    rs = a.TPU_R[1]
    th = math.radians(a.TILT_DEG)
    press: Vec = (0.0, math.sin(th), -math.cos(th))
    u: Vec = (1.0, 0.0, 0.0)
    w: Vec = (0.0, math.cos(th), math.sin(th))
    bx, by, bz = a.BUTTON_AT
    bz += a.PAD_PROUD
    worst = math.inf
    sl = math.radians(slant_deg)
    for fa in range(0, 360, 15):
        f = math.radians(fa)
        q = [
            b + off * (u[i] * math.cos(f) + w[i] * math.sin(f)) for i, b in enumerate((bx, by, bz))
        ]
        for ta in range(0, 360, 30) if slant_deg else (0,):
            g = math.radians(ta)
            side = [u[i] * math.cos(g) + w[i] * math.sin(g) for i in range(3)]
            d = [press[i] * math.cos(sl) + side[i] * math.sin(sl) for i in range(3)]
            for ph in range(0, 360, 5):
                ex, ey = math.cos(math.radians(ph)), math.sin(math.radians(ph))
                hold = weight * (rs - (cx * ex + cy * ey))
                out = d[0] * ex + d[1] * ey
                tip = push * (out * q[2] - d[2] * (q[0] * ex + q[1] * ey - rs))
                worst = min(worst, hold - tip)
    return worst


def slide_friction(fill: float, push: float = BUTTON_N) -> float:
    """Friction value that the foot needs for a square push."""
    weight = _stand_weight(fill)[0]
    th = math.radians(a.TILT_DEG)
    return push * math.sin(th) / (weight + push * math.cos(th))


def cable_pull_reserve(fill: float) -> float:
    """Reserve (Nmm) for a level pull on the cable at the channel of the foot."""
    weight, cx, cy = _stand_weight(fill)
    height = 2 * a.CHANNEL_R + a.PAD_PROUD
    return weight * (a.TPU_R[1] - math.hypot(cx, cy)) - CABLE_PULL_N * height


def loop_need() -> float:
    """More length that the loop needs for a turn: hole to the channel, below the plate."""
    r, h = a.RECESS_R, a.HOLE_Y

    def way(deg: float) -> float:
        return math.sqrt(r * r + h * h - 2 * r * h * math.cos(math.radians(deg)))

    return way(a.TURN_DEG) - way(0.0)


# ---- monitor mount
def monitor_forces() -> dict[str, float]:
    """Push on the button to the rear; the lip and the jaw hold. The jaw force is taken at the
    middle of its disc and the lip force at half its height, which gives a small arm."""
    lip_z = -(a.CRESCENT_R[1] - a.MON_AXIS_Z) / 2
    arm = a.JAW_DROP + lip_z
    jaw = BUTTON_N * (a.MON_AXIS_Z - lip_z) / arm
    lip = jaw + BUTTON_N
    moment = jaw * (a.JAW_DROP + a.TONGUE_T / 2)
    strip_t = a.JAW_STRIP_Z[1] - a.JAW_STRIP_Z[0]
    strip_w = 2 * (a.JAW_HALF_W - a.SPRING_HALF_W - 0.7)
    neck_w = 2 * a.JAW_HALF_W
    # the spring takes a part of the strip; the teeth take 0.8 mm of the tongue
    tongue_z = a.TONGUE_T - a.TOOTH_DEPTH
    area = math.radians(2 * a.CRESCENT_HALF_DEG) * (a.CRESCENT_R[1] ** 2 - a.MON_AXIS_Z**2) / 2
    return {
        "jaw": jaw,
        "lip": lip,
        "tongue": moment / (a.TONGUE_W * tongue_z**2 / 6),
        "strip": moment / (strip_w * strip_t**2 / 6),
        "paddle": jaw * a.JAW_DROP / (neck_w * a.JAW_DISC_T**2 / 6),
        "pad_pressure": lip / area,
    }


def run() -> tuple[list[str], list[str]]:
    """Return (report lines, failures)."""
    out: list[str] = []
    fail: list[str] = []

    def need(ok: bool, text: str) -> None:
        if not ok:
            fail.append(text)

    c, o = connector(), usb_opening()
    out.append(
        f"Connector mouth {c['proud_min']:+.2f} to {c['proud_max']:+.2f} mm in front of the face; "
        f"opening reserve {o['width']:.2f} x {o['height']:.2f} mm"
    )
    out.append(
        f"Push of {PLUG_PUSH_N:.0f} N on the plug: {c['stop_force']:.1f} N on each stop, "
        f"{c['stop_pressure']:.1f} MPa contact, move {c['push_move']:.2f} mm; "
        f"across the plug {c['side_move']:.2f} mm, lip {c['lip_stress']:.1f} MPa"
    )
    need(min(o.values()) >= 0, "the shell of the connector can touch the opening")
    need(c["side_move"] <= SIDE_MOVE_LIMIT, "the connector moves too much across the plug")
    need(c["push_move"] <= PUSH_MOVE_LIMIT, "the connector moves too much along the plug")
    need(max(c["lip_stress"], c["stop_pressure"]) <= STRESS_ACROSS, "board holders overloaded")
    need(min(c["face_wall"], c["track_floor"]) >= MIN_WALL - 1e-9, "a wall is below two lines")
    for name, s in (
        ("Spring hook", spring_hook()),
        ("Release finger", finger()),
        ("Jaw spring", jaw_spring()),
    ):
        out.append(
            f"{name}: strain {100 * s['strain']:.2f} %, {s['stress']:.1f} MPa, {s['force']:.1f} N"
        )
        need(s["stress"] <= STRESS_ACROSS, f"{name.lower()} overloaded")
    f = finger()
    out.append(f"Nub holds {f['hold']:.2f} mm at worst case")
    need(f["hold"] >= NUB_HOLD_MIN, "the nub does not hold at worst case")
    side = lug_load(a.STAND_HEAD_R, PULL_SIDE_N, p.D_OUT / 2 + PULL_OUT_MM)
    straight = PULL_STRAIGHT_N / p.BAY_LUGS
    out.append(
        f"Lug: {side:.1f} N at a side pull of {PULL_SIDE_N:.0f} N, {straight:.1f} N at a straight "
        f"pull of {PULL_STRAIGHT_N:.0f} N; groove lip {lip_stress(max(side, straight)):.1f} MPa"
    )
    need(lip_stress(max(side, straight)) <= STRESS_ALONG, "the lip of the groove is overloaded")
    for fill, what in ((1.0, "solid print"), (0.5, "half the mass")):
        centre, edge = tip_reserve(fill, 0, 0), tip_reserve(fill, 0, BUTTON_OFF)
        out.append(
            f"Stand, {what}: reserve {centre:.0f} Nmm on the centre, {edge:.0f} Nmm at "
            f"{BUTTON_OFF:.0f} mm, {tip_reserve(fill, 15, 0):.0f} Nmm at 15 degrees out of square; "
            f"friction {slide_friction(fill):.2f}; cable pull {cable_pull_reserve(fill):.0f} Nmm"
        )
        if fill == 1.0:
            need(min(centre, edge) > 0, "the stand tips at a square push")
            need(cable_pull_reserve(fill) > 0, "a pull on the cable tips the stand")
    out.append(f"Cable loop: {loop_need():.0f} mm more length for a turn of {a.TURN_DEG:.0f} deg")
    need(loop_need() < a.LOOP_SPARE, "the cable loop is too short for the turn")
    m = monitor_forces()
    out.append(
        f"Monitor mount: jaw {m['jaw']:.1f} N, lip {m['lip']:.1f} N ({m['pad_pressure']:.2f} MPa); "
        f"tongue {m['tongue']:.1f}, strip {m['strip']:.1f}, paddle {m['paddle']:.1f} MPa"
    )
    need(max(m["tongue"], m["strip"]) <= STRESS_ACROSS, "the jaw or its tongue is overloaded")
    need(m["paddle"] <= STRESS_ALONG, "the paddle of the jaw is overloaded")
    return out, fail


def main() -> int:
    out, fail = run()
    print("check_accessories (material and FDM values assumed, nothing measured)")
    for line in out:
        print(" ", line)
    for f in fail:
        print("FAIL:", f)
    print("RESULT:", "FAIL" if fail else "PASS (analysis only)")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
