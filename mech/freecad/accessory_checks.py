# SPDX-License-Identifier: Apache-2.0
"""Common steps of the accessory generators (library): load the housing, check, export.

Traces to MECH-007, MECH-017, MECH-018, MECH-019 (plan 37 section 6).
"""

import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import bayonet_geometry as bg  # noqa: E402
import shapes as sh  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
LIMIT_MM3 = 1e-3  # plan 37: overlap below this is none
BLOCKED_MM3 = 0.05


def housing():
    """Parts of the housing from the build folder (housing.py runs first)."""
    return {n: Part.read(os.path.join(BUILD, f"{n}.step")) for n in ("base", "lid", "disc")}


def clear(what, s1, s2):
    v = sh.overlap(s1, s2)
    assert v < LIMIT_MM3, f"{what}: overlap of {v:.3f} mm3"


def blocked(what, s1, s2):
    v = sh.overlap(s1, s2)
    assert v > BLOCKED_MM3, f"{what}: not blocked ({v:.3f} mm3)"


def check_on_base(name, part, base):
    """The accessory locks on the real base in each of the three positions (M4)."""
    for k in range(3):
        s = bg.turned(part, 120.0 * k + 30.0)
        clear(f"{name}, lock position {k}", base, s)
        blocked(f"{name}, pull in position {k}", base, bg.turned(s, 0, -0.5))
        blocked(f"{name}, turn back in position {k}", base, bg.turned(s, -2.5))
    print(f"{name}: locks in 3 positions")


def export(name, parts):
    doc = App.newDocument(f"lumnal_{name}")
    for part, shape in parts.items():
        assert shape.isValid(), f"{part}: invalid shape"
        assert len(shape.Solids) == 1, f"{part}: {len(shape.Solids)} solids, expected 1"
        doc.addObject("Part::Feature", part).Shape = shape
        shape.exportStep(os.path.join(BUILD, f"{part}.step"))
        bb = shape.BoundBox
        print(
            f"{name}: {part} volume {shape.Volume:.0f} mm3, "
            f"box {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}"
        )
    doc.recompute()
    doc.saveAs(os.path.join(BUILD, f"lumnal_{name}.FCStd"))
