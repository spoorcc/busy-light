# SPDX-License-Identifier: Apache-2.0
"""Small helpers for the FreeCAD generators (library, run alone it does nothing).

Traces to MECH-004, MECH-016 to MECH-019 (plan 37). Units: mm and degrees.
"""

import FreeCAD as App
import Part

V = App.Vector
Z = V(0, 0, 1)


def cyl(r, h, at=(0.0, 0.0, 0.0), axis=Z):
    return Part.makeCylinder(r, h, V(*at), axis)


def box(lo, hi):
    """Box between two corners."""
    return Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], V(*lo))


def rot_z(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), Z, deg)
    return s


def moved(shape, x=0.0, y=0.0, z=0.0):
    s = shape.copy()
    s.translate(V(x, y, z))
    return s


def radial_box(radii, width, heights, deg):
    """Box from radii[0] to radii[1], width across, from heights[0] to heights[1], at deg."""
    lo, hi = (radii[0], -width / 2, heights[0]), (radii[1], width / 2, heights[1])
    return rot_z(box(lo, hi), deg)


def prism(points, direction):
    """Straight solid from a closed outline of 3D points."""
    pts = [V(*q) for q in points]
    return Part.Face(Part.makePolygon([*pts, pts[0]])).extrude(V(*direction))


def stadium(x0, x1, width, height, zc):
    """Bar along X with round ends in Y, centred on y 0 and height zc."""
    r = height / 2
    s = box((x0, -width / 2 + r, zc - r), (x1, width / 2 - r, zc + r))
    for y in (-width / 2 + r, width / 2 - r):
        s = s.fuse(cyl(r, x1 - x0, (x0, y, zc), V(1, 0, 0)))
    return s.removeSplitter()


def rounded(shape, radius, select):
    """Fillet of the selected edges. An empty selection or an invalid result is an error."""
    edges = [e for e in shape.Edges if select(e)]
    if not edges:
        raise ValueError("fillet: no edge selected")
    out = shape.makeFillet(radius, edges)
    if not out.isValid() or out.Volume <= 0:
        raise ValueError(f"fillet of {radius} mm failed on {len(edges)} edges")
    return out


def overlap(a, b):
    """Common volume, mm3."""
    return a.common(b).Volume
