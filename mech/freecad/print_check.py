# SPDX-License-Identifier: Apache-2.0
"""Overhang check of the printed parts in their print position (plan 37 section 6, limits).

Traces to MECH-009, MECH-016 to MECH-019. Runs after the other generators and reads their STEP
files. Each part is turned as it goes on the print bed; the script then finds the surfaces that
look down at more than 45 degrees from the vertical. A flat one is a bridge or a ledge: its
smallest width must be at most the limit of 13 mm. The list of the parts and the areas goes into the
output. The script cannot judge the quality of a bridge; the coupons do that.
"""

import math
import os
import sys

import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import shapes as sh  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
BRIDGE_MM = 13.0
SLOPE_DEG = 46.0  # from the vertical; 45 with a margin for the mesh
SLOPE_ARM_DEG = 51.0  # the slot of the stand arm leans 40 degrees (plan 37 notes)
FIRST_ROUND_MM = 1.0  # rounded edge on the bed: the first layers have no slope limit
TINY_MM2 = 0.05  # smaller faces are noise of the mesh
TINY_MM = 1e-9
# part: (axis to turn about, angle, slope limit)
PRINT = {
    "base": ((0, 0, 1), 0, SLOPE_DEG),
    "screw_ring": ((0, 0, 1), 0, SLOPE_DEG),
    "stand_head": ((0, 0, 1), 0, SLOPE_DEG),
    "stand_plate": ((0, 0, 1), 0, SLOPE_ARM_DEG),
    "stand_foot": ((0, 0, 1), 0, SLOPE_DEG),
    "stand_clip_ring": ((1, 0, 0), 180, SLOPE_DEG),
    "monitor_head": ((0, 0, 1), 0, SLOPE_DEG),
    "monitor_front": ((1, 0, 0), 90, SLOPE_DEG),  # front face down, tongue up
    "monitor_jaw": ((1, 0, 0), 90, SLOPE_DEG),  # paddle down
}


def on_bed(name):
    axis, deg, limit = PRINT[name]
    s = Part.read(os.path.join(BUILD, f"{name}.step"))
    s.rotate(sh.V(0, 0, 0), sh.V(*axis), deg)
    low = min(v.z for v in s.tessellate(0.05)[0])
    return sh.moved(s, z=-low), limit


def down_faces(shape, limit):
    """(area, steepest angle, smallest width) of each face that looks down past the limit."""
    out = []
    for face in shape.Faces:
        verts, tris = face.tessellate(0.05)
        area, steep, pts = 0.0, 0.0, []
        for t in tris:
            q = [verts[i] for i in t]
            n = (q[1] - q[0]).cross(q[2] - q[0])
            if n.Length < TINY_MM:
                continue
            down = -n.z / n.Length
            angle = math.degrees(math.asin(max(-1.0, min(1.0, down))))
            if angle > limit and max(v.z for v in q) > FIRST_ROUND_MM:
                area += n.Length / 2
                steep = max(steep, angle)
                pts += q
        if area > TINY_MM2:
            out.append((area, steep, smallest_width(pts), pts))
    return out


def smallest_width(pts):
    """Smallest extent in the plane of the bed over all directions (steps of 5 degrees)."""
    best = math.inf
    for k in range(0, 180, 5):
        c, s = math.cos(math.radians(k)), math.sin(math.radians(k))
        d = [v.x * c + v.y * s for v in pts]
        best = min(best, max(d) - min(d))
    return best


def main():
    bad = []
    for name in PRINT:
        shape, limit = on_bed(name)
        faces = down_faces(shape, limit)
        widest = max((w for _, _, w, _ in faces), default=0.0)
        print(
            f"print: {name}: {len(faces)} faces past {limit:.0f} degrees, "
            f"{sum(f[0] for f in faces):.0f} mm2, widest {widest:.1f} mm"
        )
        if os.environ.get("PRINT_CHECK_LIST"):
            for area, steep, w, pts in sorted(faces, key=lambda f: -f[0])[:8]:
                c = [sum(getattr(v, k) for v in pts) / len(pts) for k in "xyz"]
                at = ", ".join(f"{x:.1f}" for x in c)
                print(f"    {area:7.1f} mm2 {steep:5.1f} deg width {w:5.1f} at ({at})")
        if widest > BRIDGE_MM:
            bad.append(name)
    assert not bad, f"surfaces that need a support: {bad}"


main()
