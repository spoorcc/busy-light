# SPDX-License-Identifier: Apache-2.0
"""Write the placed meshes of the housing and the accessories to JSON (FreeCAD, headless).

Run through mech/render_readme_images.sh (needs the build folder of scripts/ci_mech.sh).
Writes <out>/accessories.json with the groups ring, stand and monitor. Nothing is edited by hand.
"""

import json
import os
import sys

import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import accessory_geometry as ag  # noqa: E402
import shapes as sh  # noqa: E402
import usb_side as usb  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
OUT = os.environ.get("MECH_RENDER_DIR", "build/mech-render")
TOL = 0.06  # mm
JAW_AT = 22.33  # mm, a monitor of about 20 mm


def step(name):
    return Part.read(os.path.join(BUILD, f"{name}.step"))


def cable(name):
    s = Part.Shape()
    s.importBrep(os.path.join(BUILD, f"{name}.brep"))
    return s


def groups():
    unit = {n: step(n) for n in ("base", "lid", "disc")}
    unit["plug"] = usb.angled_plug()
    ring = {**{n: sh.moved(s, z=30.0) for n, s in unit.items() if n != "plug"}}
    ring["plug"] = sh.moved(usb.plug(), z=30.0)
    ring["part"] = ag.locked(step("screw_ring"))
    stand = {n: ag.place_on_stand(s) for n, s in unit.items()}
    stand["head"] = ag.place_on_stand(ag.locked(step("stand_head")))
    stand["plate"], stand["foot"] = step("stand_plate"), step("stand_foot")
    stand["cable"] = cable("stand_cable")
    mon = {n: ag.place_on_monitor(s) for n, s in unit.items()}
    mon["head"] = ag.place_on_monitor(ag.locked(step("monitor_head")))
    mon["front"], mon["jaw"] = step("monitor_front"), sh.moved(step("monitor_jaw"), y=JAW_AT)
    mon["cable"] = cable("monitor_cable")
    mon["monitor"] = sh.box((-75, 0.02, -62), (75, JAW_AT - 0.05, -0.02))
    return {"ring": ring, "stand": stand, "monitor": mon}


def main():
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for group, shapes in groups().items():
        for name, shape in shapes.items():
            verts, tris = shape.tessellate(TOL)
            out[f"{group}/{name}"] = {
                "v": [[v.x, v.y, v.z] for v in verts],
                "t": [list(t) for t in tris],
            }
    with open(os.path.join(OUT, "accessories.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    print(f"render: {len(out)} placed parts of the accessories")


main()
