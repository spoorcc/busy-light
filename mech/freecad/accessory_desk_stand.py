# SPDX-License-Identifier: Apache-2.0
"""Accessory 2: desk stand (MECH-017, MECH-007; plan 37 section 4.6, rows M4 and M10).

Four printed parts: head, turning plate, foot, clip ring; and a non-slip ring of TPU.
The tipping calculation is in mech/analysis/check_accessories.py; this script checks that the
weights in accessory_params.py are those of the model.
"""

import sys

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import accessory_checks as ck  # noqa: E402
import accessory_geometry as ag  # noqa: E402
import accessory_params as a  # noqa: E402
import housing_params as p  # noqa: E402
import shapes as sh  # noqa: E402
import usb_side as usb  # noqa: E402

MASS_TOL_G = 1.0
PLACE_TOL = 1.0  # mm
MIN_BEND = 6.0  # mm, drawn path of the cable


def check_weights(groups):
    ok = True
    for name, shapes in groups.items():
        grams = sum(s.Volume for s in shapes) * a.DENSITY
        centre = sh.V(0, 0, 0)
        for s in shapes:
            for solid in s.Solids:
                centre = centre + solid.CenterOfMass * (solid.Volume * a.DENSITY / grams)
        if name == "unit":
            grams += a.BOARD_G
        got = (centre.x, centre.y, centre.z)
        want_g, want_at = a.STAND_MASS[name]
        near = all(abs(x - y) < PLACE_TOL for x, y in zip(got, want_at, strict=True))
        print(f"desk_stand: {name} {grams:.1f} g at ({got[0]:.1f}, {got[1]:.1f}, {got[2]:.1f})")
        ok = ok and near and abs(grams - want_g) < MASS_TOL_G
    at = ag.place_on_stand(sh.cyl(0.01, 0.01, (0, 0, p.Z_DISC_TOP))).BoundBox.Center
    print(f"desk_stand: button at ({at.x:.1f}, {at.y:.1f}, {at.z:.1f})")
    ok = ok and all(
        abs(x - y) < PLACE_TOL for x, y in zip((at.x, at.y, at.z), a.BUTTON_AT, strict=True)
    )
    assert ok, "STAND_MASS or BUTTON_AT in accessory_params.py differ from the model"


def cable_path():
    """Loose loop from an angled plug, through the plate, to the channel in the foot."""
    out = ag.place_on_stand(sh.cyl(0.01, 0.01, (p.J1_MOUTH_X + 5.2, 0, p.USB_ZC - 14.5)))
    on = ag.place_on_stand(sh.cyl(0.01, 0.01, (p.J1_MOUTH_X + 5.2, 0, p.USB_ZC - 19.0)))
    q0, q1 = out.BoundBox.Center, on.BoundBox.Center
    top, y = a.PLATE_Z + a.PLATE_H, a.HOLE_Y
    return [
        (q0.x, q0.y, q0.z),
        (q1.x, q1.y, q1.z),
        (33.5, 39.5, top + 3.5),
        (19.0, 44.0, top + 6.0),
        (5.5, 32.0, top + 13.0),
        (0.0, 14.0, top + 9.0),
        (0.0, y - 1.0, top - 2.0),
        (0.0, y + 1.5, a.PLATE_Z + 4.0),
        (0.0, y + 6.4, a.PLATE_Z - 0.6),
        (0.0, 24.5, 2.0),
        (0.0, 34.0, 2.55),
        (0.0, 45.0, 2.6),
        (0.0, 52.0, 2.0),
        (1.0, 62.0, 1.5),
        (6.0, 85.0, 1.5),
    ]


def main():
    unit = ck.housing()
    head, plate = ag.stand_head(), ag.turning_plate()
    foot, clip, pad = ag.foot(), ag.clip_ring(), ag.non_slip_ring()
    ck.check_on_base("stand_head", head, unit["base"])
    placed = ag.place_on_stand(ag.locked(head))
    unit = {n: ag.place_on_stand(s) for n, s in unit.items()}
    unit["plug"] = ag.place_on_stand(usb.plug())
    unit["angled plug"] = ag.place_on_stand(usb.angled_plug())
    for name, s in unit.items():
        for other, t in (("head", placed), ("plate", plate), ("foot", foot)):
            ck.clear(f"{name} and {other}", s, t)
    ck.clear("head and plate", placed, plate)
    ck.clear("plate and foot", plate, foot)
    ck.clear("clip ring and plate", clip, plate)
    # the plate turns, with the clip ring, and stops
    for deg in (-149, -100, -50, 0, 50, 100, 149):
        ck.clear(f"clip ring at {deg} degrees", sh.rot_z(clip, deg), foot)
    for deg in (-153, 153):
        ck.blocked(f"turn to {deg} degrees", sh.rot_z(clip, deg), foot)
    print("desk_stand: the plate turns 149 degrees to each side and stops before 153 degrees")
    ck.blocked("pull of the plate", sh.moved(clip, z=0.6), foot)
    ck.blocked("pull of the clip ring", sh.moved(clip, z=-0.5), plate)
    ck.blocked("clip ring turns with the plate", sh.rot_z(clip, 5), plate)
    along = ag.place_on_stand(sh.cyl(0.01, 1, axis=ag.Y_AXIS)).BoundBox.Center
    along = along - ag.place_on_stand(sh.cyl(0.01, 1, (0, -1, 0), ag.Y_AXIS)).BoundBox.Center
    out = placed.copy()
    out.translate(along * 0.5)
    ck.blocked("pull of the arm", out, plate)
    pipe, bend = ag.cable(cable_path(), a.CABLE_D)
    others = {"plate": plate, "foot": foot, "clip ring": clip, "head": placed}
    for name, s in {**others, "base": unit["base"], "lid": unit["lid"]}.items():
        ck.clear(f"cable and {name}", pipe, s)
    print(f"desk_stand: cable of {a.CABLE_D} mm has a free path, bend radius {bend:.1f} mm")
    assert bend >= MIN_BEND, "the drawn cable is too sharp"
    pipe.exportBrep(ck.BUILD + "/stand_cable.brep")
    check_weights(
        {
            "unit": [unit["base"], unit["lid"], unit["disc"]],
            "head": [placed],
            "plate": [plate, clip],
            "foot": [foot],
        }
    )
    ck.export(
        "desk_stand",
        {
            "stand_head": head,
            "stand_plate": plate,
            "stand_foot": foot,
            "stand_clip_ring": clip,
            "stand_non_slip_ring_tpu": pad,
        },
    )


main()
