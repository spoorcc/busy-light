# SPDX-License-Identifier: Apache-2.0
"""Ring blank with the release finger, and the check of the lock (MECH-007, MECH-008; plan 37 M4).

Checks against the back of the base, in each of the three lock positions:
  1. entry position: the ring goes in and out without contact;
  2. lock position: no contact; a pull, a turn back and a further turn are blocked;
  3. on the way only the nub touches, and the bend that this needs is in the limit.
The force that holds is a test (TC-308). Output goes to the build folder (not committed).
"""

import math
import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import bayonet_geometry as bg  # noqa: E402
import housing_params as p  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
os.makedirs(BUILD, exist_ok=True)
EPS_MM3 = 1e-6
PULL_MM = 0.5
BACK_DEG = 2.5
ON_DEG = 3.0
BLOCKED_MM3 = 0.05  # an overlap above this counts as blocked
THICK = 5.0
MAX_BEND_MM = 1.1  # plan 37 M4


def overlap(a, b):
    return a.common(b).Volume


def nub_bend(base, nub, deg):
    """Bend of the finger (mm, to the axis) that the nub needs at this turn, in steps of 0.1 mm."""
    a = math.radians(p.NUB_DEG - p.BAY_TURN_DEG + deg)
    for i in range(20):
        d = 0.1 * i
        s = bg.turned(nub, deg)
        s.translate(App.Vector(-d * math.cos(a), -d * math.sin(a), 0))
        if overlap(base, s) < EPS_MM3:
            return d
    return 99.0


def check_lock(base, acc):
    for k in range(p.BAY_LUGS):
        turn = 120.0 * k
        entry = bg.turned(acc, turn)
        locked = bg.turned(acc, turn + p.BAY_TURN_DEG)
        assert overlap(base, entry) < EPS_MM3, f"position {k}: the entry is not free"
        assert overlap(base, bg.turned(entry, 0.0, -PULL_MM)) < EPS_MM3, "no way out at the entry"
        assert overlap(base, locked) < EPS_MM3, f"position {k}: contact in the lock position"
        for what, s in (
            ("pull", bg.turned(locked, 0.0, -PULL_MM)),
            ("turn back", bg.turned(locked, -BACK_DEG)),
            ("turn on", bg.turned(locked, ON_DEG)),
        ):
            v = overlap(base, s)
            assert v > BLOCKED_MM3, f"position {k}: {what} is not blocked ({v:.3f} mm3)"
    print("accessory: 3 lock positions free; pull, turn back and turn on are blocked")


def main():
    base = Part.makeCylinder(p.D_OUT / 2.0, p.FLOOR).cut(bg.groove_cut()).cut(bg.tracks_cut())
    r_out = p.D_OUT / 2.0
    acc = bg.with_finger(bg.accessory_ring(thick=THICK), THICK, r_out, r_out + 1.6)
    assert acc.isValid()
    assert len(acc.Solids) == 1, f"accessory: {len(acc.Solids)} solids, expected 1"
    check_lock(base, acc)
    nub = acc.common(bg.sector(p.NUB_R + 2, p.NUB_R - 2, (p.NUB_H + 1, 0.0), 0.0, 360.0))
    bends = [nub_bend(base, nub, d) for d in range(0, 31)]
    print(f"accessory: the finger bends at most {max(bends):.1f} mm on the way")
    assert p.NUB_CATCH - 0.1 <= max(bends) <= MAX_BEND_MM, "bend of the finger"
    assert bends[0] == bends[-1] == 0.0, "the finger is bent at an end of the turn"
    doc = App.newDocument("lumnal_accessory")
    obj = doc.addObject("Part::Feature", "accessory_ring")
    obj.Shape = acc
    acc.exportStep(os.path.join(BUILD, "coupon_accessory_ring.step"))
    doc.recompute()
    doc.saveAs(os.path.join(BUILD, "lumnal_accessory.FCStd"))
    print("accessory: OK, written to", BUILD)


main()
