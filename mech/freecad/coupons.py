# SPDX-License-Identifier: Apache-2.0
"""Print coupons (test pieces) for the diffuser, the bayonet floor and the centre button.

Traces to MECH-002 (diffuser coupons: lid thickness 0.8 / 1.2 / 1.6 mm over a ring of 16 LEDs at
4 / 6 / 8 mm) and MECH-007 (bayonet floor skin, ADR-0014 coupon gate). Dimensions from
mech/analysis/housing_params.py. Output goes to the build folder (not committed).

Diffuser set: 3 plates (one per thickness) and 3 spacer rings (one per LED distance). A plate on a
spacer ring on the LED board gives 9 combinations, so 6 prints cover the whole matrix.
Bayonet set: one disc with the annular groove, the lock lips and the 0.8 mm floor skin of the
housing, and the mating accessory ring from accessory.py (print both to test the lock action).
Centre button set (plan 17 section 4.6, from plan 09 step 3; MECH-004, MECH-015, ADR-0026,
ADR-0027): one lid section with the aperture, the full-height wall ring (no module notch) and the
stop ring groove; six discs (recess 0 / 0.15 / 0.30 mm; plate 0.8 and 1.6 mm at 0.30 mm; the
0.8 mm gap made by a 10.6 mm disc in the same frame); one split stop ring; three spring arm coupons
(hub on three radial arms, thickness 0.8 / 1.0 / 1.2 mm) for the stiffness of the disc support
(M1, open in ADR-0026).
Set of plan 37 (MECH-007, MECH-009, MECH-016 to MECH-018): pieces cut from the real parts, so
housing.py and the accessory generators run first: the USB corner, a spring hook, the release finger
with its track, the arm joint of the stand, and the tongue and the jaw of the monitor mount.
Not made: the stand-in board, the S3 coupons, the plunger length steps
(plan 17 section 4.6).
"""

import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import bayonet_geometry as bg  # noqa: E402
import button_disc as bd  # noqa: E402
import button_geometry as btn  # noqa: E402
import housing_params as p  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
os.makedirs(BUILD, exist_ok=True)

V = App.Vector
R_OUT = p.D_OUT / 2.0
R_IN = R_OUT - p.WALL
PLATE_T = (0.8, 1.2, 1.6)
SPACER_H = (4.0, 6.0, 8.0)
EPS_MM3 = 1e-6
SKIN_TOL = 1e-4
Z_TOL = 1e-6  # mm, model heights
# Centre button coupons (plan 17 section 4.6)
FRAME_R = 16.0
DISC_RECESS_SET = (0.0, 0.15, 0.30)
DISC_PLATE_SET = (0.8, 1.6)
WIDE_GAP = 0.8
ARM_T = (0.8, 1.0, 1.2)
ARM_W = 1.2
ARM_L = 8.0
HUB_R = 4.0
ARM_RING_W = 2.0
ARM_BASE_T = 2.0  # hub and outer ring, stiff against the arms
ARM_DEG = (90.0, 210.0, 330.0)
E_PETG_MPA = 1500.0  # plan 09 A2, the coupon replaces it


def cyl(r, h, z=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z))


def plate(t):
    return cyl(R_OUT, t)


def spacer(h):
    return cyl(R_OUT, h).cut(cyl(R_IN, h))


def bayonet_disc():
    return cyl(R_OUT, p.FLOOR).cut(bg.groove_cut())


def button_frame():
    """Lid section: plate of FRAME_R, aperture, wall ring at full height, no module notch."""
    frame = cyl(FRAME_R, p.LID_T, p.Z_LID_BOT).fuse(btn.wall_ring(notch=False))
    return frame.cut(btn.aperture_cut()).removeSplitter()


def arm_coupon(t):
    """Hub on three radial arms to an outer ring; arms of thickness t at the top (guided beams)."""
    r_ring = HUB_R + ARM_L
    shape = cyl(HUB_R, ARM_BASE_T).fuse(btn.tube(r_ring, r_ring + ARM_RING_W, 0.0, ARM_BASE_T))
    for az in ARM_DEG:
        arm = btn.radial_box(
            HUB_R - btn.EPS, r_ring + btn.EPS, ARM_W, ARM_BASE_T - t, ARM_BASE_T, az
        )
        shape = shape.fuse(arm)
    return shape.removeSplitter()


def button_coupons():
    parts = {"button_frame": button_frame()}
    for r in DISC_RECESS_SET:
        parts[f"button_disc_recess_{r:.2f}mm"] = btn.disc(recess=r)
    for t in DISC_PLATE_SET:
        parts[f"button_disc_plate_{t:.1f}mm"] = btn.disc(plate_t=t)
    parts[f"button_disc_gap_{WIDE_GAP:.1f}mm"] = btn.disc(disc_r=p.AP_R - WIDE_GAP)
    parts["button_stop_ring"] = btn.stop_ring()
    for t in ARM_T:
        parts[f"button_arms_{t:.1f}mm"] = arm_coupon(t)
    return parts


def check_button_coupons(parts):
    frame = parts["button_frame"]
    for name, shape in parts.items():
        if name.startswith("button_disc") or name == "button_stop_ring":
            clash = frame.common(shape).Volume
            assert clash < EPS_MM3, f"{name} interferes with the frame: {clash:.3f} mm3"
    for r in DISC_RECESS_SET:
        top = parts[f"button_disc_recess_{r:.2f}mm"].BoundBox.ZMax
        assert abs((frame.BoundBox.ZMax - top) - r) < Z_TOL, f"recess {r} not in the model"
    print("coupons: discs and stop ring clear of the frame; recess 0 / 0.15 / 0.30 mm confirmed")
    for t in ARM_T:
        k = bd.guided_beam_stiffness(E_PETG_MPA, ARM_W, t, ARM_L)
        print(f"coupons: arm {t:.1f} mm, expected {k:.2f} N/mm per arm, {3 * k:.2f} N/mm for three")


def _step(name):
    return Part.read(os.path.join(BUILD, f"{name}.step"))


def mount_coupons():
    """Pieces of the parts of plan 37, to print before the whole parts."""
    base, ring = _step("base"), _step("screw_ring")
    box = Part.makeBox
    plate = _step("stand_plate").common(box(30, 26, 40, V(-15, -31, 0)))
    arm = _step("stand_head").common(bg.sector(60.0, 25.0, (10.0, -8.0), -155.0, 70.0))
    return {
        "usb_corner": base.common(box(20, 36, 14, V(20, -18, 0))),
        "spring_hook": base.common(bg.sector(40.0, 22.5, (9.0, 0.0), 138.0, 50.0)),
        "finger_track": base.common(bg.sector(40.0, 14.0, (p.FLOOR, 0.0), 85.0, 112.0)),
        "finger_ring": ring.common(bg.sector(40.0, 13.0, (10.0, -6.0), 86.0, 84.0)),
        "arm_joint_plate": plate,
        "arm_joint_arm": arm,
        "jaw_tongue": _step("monitor_front").common(box(30, 60, 10, V(-15, 20, -2))),
        "jaw": _step("monitor_jaw"),
    }


def main():
    doc = App.newDocument("lumnal_coupons")
    parts = {f"diffuser_plate_{t:.1f}mm": plate(t) for t in PLATE_T}
    parts.update({f"diffuser_spacer_{h:.0f}mm": spacer(h) for h in SPACER_H})
    parts["bayonet_floor_disc"] = bayonet_disc()
    parts.update(button_coupons())
    parts.update(mount_coupons())
    for name, shape in parts.items():
        assert shape.isValid(), f"{name}: invalid shape"
        assert len(shape.Solids) == 1, f"{name}: {len(shape.Solids)} solids, expected 1"
        assert shape.Volume > EPS_MM3, f"{name}: no volume"
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        shape.exportStep(os.path.join(BUILD, f"coupon_{name}.step"))
        print(
            f"coupons: {name} volume {shape.Volume:.0f} mm3, height {shape.BoundBox.ZLength:.2f} mm"
        )
    skin = p.FLOOR - p.BAY_DEPTH
    bb = parts["bayonet_floor_disc"]
    # probe the material left under the groove in an entry sector, at the ring mid radius
    mid = (p.BAY_R_IN + p.BAY_R_OUT) / 2.0
    probe = Part.makeBox(0.2, 0.2, p.FLOOR, V(mid, 5.0, 0.0))
    left = probe.common(bb)
    assert abs(left.Volume - 0.2 * 0.2 * (p.FLOOR - p.BAY_DEPTH)) < 1e-6 * 100, (
        "floor skin differs from the parameters"
    )
    print(f"coupons: bayonet floor skin {skin:.2f} mm confirmed in the model")
    check_button_coupons(parts)
    doc.recompute()
    doc.saveAs(os.path.join(BUILD, "lumnal_coupons.FCStd"))
    print("coupons: OK, written to", BUILD)


main()
