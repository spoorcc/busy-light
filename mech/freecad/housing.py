# SPDX-License-Identifier: Apache-2.0
"""Housing generator, concept B (opaque base + translucent lid), prototype geometry.

Run headless: scripts/ci_mech.sh (it pipes exec(open(this file).read()) into freecad -c).
Traces to MECH-001, MECH-004, MECH-006, MECH-007, MECH-009, MECH-015, MECH-016 (ADR-0011,
ADR-0014, ADR-0026, ADR-0027, ADR-0045; centre button: docs/plans/17-centre-button-housing.md).
Dimensions come from mech/analysis/housing_params.py (one source, also used by the checks).
Scope: base with the flat USB face, the parts that hold the board (usb_side.py, ADR-0045), annular
bayonet groove (lips, stop) and the tracks of the release finger, lid spigot with grooves; lid
with skirt, snap bumps, the aperture of the centre disc and the wall ring; the centre disc (at
rest) and its split stop ring (button_geometry.py). The side button hole of plan 05 is removed
(superseded by ADR-0026). NOT modelled: the disc support springs (open in ADR-0026), the
construction A cap, inserts and light walls of ADR-0027 (the lid is one plate), the PCB itself (a
board cylinder of the stored round 58.5 mm board, J1, the whole module, the ring LEDs, the switch
and the centre LEDs are stand-ins for the interference check). Sized for the round 58.5 mm board
since 2026-12-07 (65.5 mm housing).
Output goes to the build folder (not committed).
"""

import math
import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import bayonet_geometry as bg  # noqa: E402
import button_geometry as btn  # noqa: E402
import housing_params as p  # noqa: E402
import usb_side as usb  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
os.makedirs(BUILD, exist_ok=True)

V = App.Vector
EPS_MM3 = 1e-6
R_OUT = p.D_OUT / 2.0
R_IN = R_OUT - p.WALL
H_TOTAL = p.Z_PCB_BOT + p.T_PCB + p.H_LED + p.D_LED + p.LID_T


def cyl(r, h, z=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z))


def rot_z(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), deg)
    return s


def box_at(size, corner, az):
    """Box of size (dx, dy, dz) with its corner at (x, y, z), turned by az degrees about Z."""
    return rot_z(Part.makeBox(*size, V(*corner)), az)


def build_base(ribs=True):
    """The base; ribs=False leaves out the crush ribs, for the interference checks."""
    # wall with a chamfered inner ledge from LEDGE_Z to H_JOINT so that the spigot has support
    r_spig_out = R_OUT - p.SKIRT_T - p.SPIGOT_CLEAR
    r_spig_in = r_spig_out - p.SPIGOT_T
    base = cyl(R_OUT, p.H_JOINT)
    cavity = cyl(R_IN, p.LEDGE_Z - p.FLOOR, p.FLOOR).fuse(
        Part.makeCone(R_IN, r_spig_in, p.H_JOINT - p.LEDGE_Z, V(0, 0, p.LEDGE_Z))
    )
    base = base.cut(cavity)
    # lid spigot above the joint plane, with grooves for the lid snap bumps on its outer face
    spigot = cyl(r_spig_out, p.Z_SPIGOT_TOP - p.H_JOINT, p.H_JOINT).cut(
        cyl(r_spig_in, p.Z_SPIGOT_TOP - p.H_JOINT, p.H_JOINT)
    )
    base = base.fuse(spigot)
    z0, z1 = p.H_JOINT + 0.4, p.Z_SPIGOT_TOP - 0.25
    for az in p.LID_HOOK_DEG:
        groove = box_at(
            (p.LID_BUMP + 0.1, p.LID_HOOK_W, z1 - z0),
            (r_spig_out - p.LID_BUMP, -p.LID_HOOK_W / 2, z0),
            az,
        )
        base = base.cut(groove)
    base = usb.flat_face(base)
    # annular bayonet groove with lock lips and stop, and the finger tracks, in the back
    base = base.cut(bg.groove_cut()).cut(bg.tracks_cut())
    # PCB posts under the board, none at the USB-C azimuth
    for az in p.POST_DEG:
        post = box_at(
            (p.POST_PAD_R, p.POST_PAD_W, p.POST_H + 0.2),
            (p.POST_R - p.POST_PAD_R / 2, -p.POST_PAD_W / 2, p.FLOOR - 0.2),
            az,
        )
        base = base.fuse(post)
    for part in usb.board_supports(ribs):
        base = base.fuse(part)
    return base.removeSplitter()


def build_lid():
    """Plate on the spigot top, skirt around the spigot with the clearance, three snap bumps."""
    r_skirt_in = R_OUT - p.SKIRT_T
    lid = cyl(R_OUT, H_TOTAL - p.Z_SPIGOT_TOP, p.Z_SPIGOT_TOP)
    skirt = cyl(R_OUT, p.Z_SPIGOT_TOP - p.H_JOINT, p.H_JOINT).cut(
        cyl(r_skirt_in, p.Z_SPIGOT_TOP - p.H_JOINT, p.H_JOINT)
    )
    lid = lid.fuse(skirt)
    z0, z1 = p.H_JOINT + 0.4, p.Z_SPIGOT_TOP - 0.25
    r_tip = R_OUT - p.SKIRT_T - p.SPIGOT_CLEAR - p.LID_BUMP + 0.05
    for az in p.LID_HOOK_DEG:
        bump = box_at(
            (r_skirt_in + 0.1 - r_tip, p.LID_HOOK_W, z1 - z0),
            (r_tip, -p.LID_HOOK_W / 2, z0),
            az,
        )
        lid = lid.fuse(bump)
    # centre button: wall ring under the plate, then the aperture of the disc (plan 17)
    lid = lid.fuse(btn.wall_ring()).cut(btn.aperture_cut())
    return lid.removeSplitter()


# The side hole of plan 05 (D 7.0 mm at azimuth 240 degrees, 1.0 mm above the PCB top) must be
# gone: a probe in the wall there must be all material. Hard-coded: the constants are removed.
OLD_HOLE_DEG = 240.0
OLD_HOLE_Z = p.Z_PCB_TOP + 1.0
OLD_HOLE_PROBE = 1.0  # mm, cube edge


def old_hole_probe():
    r_mid = R_OUT - p.WALL / 2.0
    c = Part.makeBox(
        OLD_HOLE_PROBE,
        OLD_HOLE_PROBE,
        OLD_HOLE_PROBE,
        V(r_mid - OLD_HOLE_PROBE / 2, -OLD_HOLE_PROBE / 2, OLD_HOLE_Z - OLD_HOLE_PROBE / 2),
    )
    return rot_z(c, OLD_HOLE_DEG)


RING_LED_R = 26.0  # mech_outline R_RING
ARC_STEP = 131.0 / 15  # mech_outline: arcs from 24.5 and 204.5 degrees, 131 degrees, 16 LEDs
RING_LED_DEG = [a0 + ARC_STEP * k for a0 in (24.5, 204.5) for k in range(16)]
RING_LED_SIZE = (2.2, 2.0)  # WS2812B-2020 body (hw/evidence/parts/ws2812b-2020-v6.yaml)


def board_parts():
    """Stand-ins of the stored board: J1 shell, the ring LEDs (the switch, module and centre LEDs
    come from button_geometry.board_standins)."""
    j1 = Part.makeBox(
        31.7 - 22.5, 2 * p.J1_HALF_W, 3.2, V(22.5, -p.J1_HALF_W, p.Z_PCB_BOT + 1.8)
    )  # kicad-cli glb of the stored board: x 22.5 to 31.7, 1.8 to 5.0 above the board underside
    out = {"J1": j1}
    w, d = RING_LED_SIZE
    for k, az in enumerate(RING_LED_DEG):
        led = Part.makeBox(d, w, p.H_LED, V(RING_LED_R - d / 2, -w / 2, p.Z_PCB_TOP))
        out[f"ring_led_{k + 1}"] = rot_z(led, az)
    return out


RIB_MAX_MM3 = 0.6  # four crush ribs, 0.2 mm into the largest board


def check_board_and_plug(parts):
    """MECH-004, MECH-009, MECH-016: the board, the connector and the plugs in the housing."""
    clean = build_base(ribs=False)
    for extra in (0.0, p.TOL_PCB_D):
        clash = clean.common(usb.board(extra)).Volume
        assert clash < EPS_MM3, f"board +{extra} mm interferes with the base: {clash:.3f} mm3"
    crushed = parts["base"].common(usb.board(p.TOL_PCB_D)).Volume
    assert EPS_MM3 < crushed < RIB_MAX_MM3, f"crush ribs: {crushed:.3f} mm3"
    print(f"housing: board clear of the base; the crush ribs press {crushed:.2f} mm3")
    for name in ("lid", "disc", "stop_ring"):
        clash = parts[name].common(usb.board()).Volume
        assert clash < EPS_MM3, f"board interferes with the {name}: {clash:.2f} mm3"
    # a board that is turned by more than the play hits the key
    wrong = rot_z(usb.board(), 3.0)
    assert clean.common(wrong).Volume > EPS_MM3, "the key does not stop a turned board"
    solids = {
        "J1 shell": usb.shell(),
        "plug, Type-C envelope": usb.plug(depth=0.3),
        "plug, body 16 x 9 mm": usb.plug(p.PLUG_BODY_W, p.PLUG_BODY_H, depth=0.3),
        "angled plug": usb.angled_plug(),
    }
    for sname, solid in solids.items():
        for name, shape in parts.items():
            clash = shape.common(solid).Volume
            assert clash < EPS_MM3, f"{sname} interferes with the {name}: {clash:.3f} mm3"
    gap = clean.distToShape(usb.shell())[0]
    mouth = usb.shell().BoundBox.XMax - p.USB_FACE_X
    print(
        f"housing: plugs clear; mouth {mouth:.2f} mm in front of the face, shell gap {gap:.2f} mm"
    )


def main():
    doc = App.newDocument("lumnal_housing")
    parts = {
        "base": build_base(),
        "lid": build_lid(),
        "disc": btn.disc(),
        "stop_ring": btn.stop_ring(),
    }
    for name, shape in parts.items():
        assert shape.isValid(), f"{name}: invalid shape"
        assert shape.Volume > 0, f"{name}: no volume"
        assert len(shape.Solids) == 1, f"{name}: {len(shape.Solids)} solids, expected 1"
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        bb = shape.BoundBox
        print(
            f"housing: {name} volume {shape.Volume:.0f} mm3, "
            f"box {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}"
        )
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            common = parts[a].common(parts[b]).Volume
            assert common < EPS_MM3, f"{a} and {b} overlap: {common:.3f} mm3"
    print("housing: no overlap between", ", ".join(names))
    probe = old_hole_probe()
    left = parts["base"].common(probe).Volume
    assert abs(left - probe.Volume) < EPS_MM3, "the side hole of plan 05 is still in the base"
    print("housing: no side button hole (ADR-0026)")
    for sname, solid in btn.board_standins().items():
        for name, shape in parts.items():
            clash = shape.common(solid).Volume
            assert clash < EPS_MM3, f"{sname} stand-in interferes with {name}: {clash:.3f} mm3"
    print("housing: switch, module and centre LED stand-ins clear of every part")
    for sname, solid in board_parts().items():
        for name, shape in parts.items():
            clash = shape.common(solid).Volume
            assert clash < EPS_MM3, f"{sname} stand-in interferes with {name}: {clash:.3f} mm3"
    print("housing: J1 and the 32 ring LED stand-ins clear of every part")
    gap = parts["disc"].BoundBox.ZMin - (p.Z_SW_TOP)
    print(f"housing: plunger pad {gap:.2f} mm above the switch top at rest")
    assert gap > 0, "plunger pad rests on the switch"
    check_board_and_plug(parts)
    box = parts["base"].BoundBox.YLength
    assert math.isclose(box, p.D_OUT, abs_tol=1e-3), "outer diameter differs from the parameter"
    # for housing_assembly.py: the base without the crush ribs
    build_base(ribs=False).exportBrep(os.path.join(BUILD, "base_without_ribs.brep"))
    doc.recompute()
    for name, shape in parts.items():
        shape.exportStep(os.path.join(BUILD, f"{name}.step"))
    doc.saveAs(os.path.join(BUILD, "lumnal_housing.FCStd"))
    print("housing: OK, written to", BUILD)


main()
