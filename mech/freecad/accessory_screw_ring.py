# SPDX-License-Identifier: Apache-2.0
"""Accessory 1: screw ring (MECH-019, MECH-003, MECH-007; plan 37 section 4.4, rows M4 and M7)."""

import math
import sys

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import accessory_checks as ck  # noqa: E402
import accessory_geometry as ag  # noqa: E402
import accessory_params as a  # noqa: E402
import shapes as sh  # noqa: E402

MIN_DISTANCE = 10.0  # mm, screw head to the box of MECH-003 in the marked position


def main():
    ring = ag.screw_ring()
    parts = ck.housing()
    ck.check_on_base("screw_ring", ring, parts["base"])
    box = sh.box((-60, -a.ANTENNA_BOX_HALF_Y, -20), (a.ANTENNA_BOX_X, a.ANTENNA_BOX_HALF_Y, 40))
    for turn in (0, 120, 240):
        gaps = []
        for deg in a.SCREW_DEG:
            q = math.radians(deg + turn)
            head = sh.cyl(
                a.SCREW_HEAD_D / 2, 30, (a.SCREW_R * math.cos(q), a.SCREW_R * math.sin(q), -30)
            )
            gaps.append(head.distToShape(box)[0])
            for name, shape in parts.items():
                screw = sh.moved(head, z=-0.3)
                ck.clear(f"screw at {deg + turn} and {name}", screw, shape)
        what = "marked" if turn == 0 else f"turned {turn}"
        print(f"screw_ring: {what} position, screws to the antenna box {min(gaps):.1f} mm")
        if turn == 0:
            assert min(gaps) >= MIN_DISTANCE, "a screw is too near the antenna"
    ck.export("screw_ring", {"screw_ring": ring})


main()
