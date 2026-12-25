# SPDX-License-Identifier: Apache-2.0
"""Check that the board goes into the base (MECH-009, plan 37 row M2). Runs after housing.py.

The connector goes in first: the board starts at 30 degrees and comes down to 0 degrees. At each
step the script looks for a place where the largest board (+0.2 mm) has no overlap with the base.
The noses of the spring hooks are left out, because the board bends them away; the check of that
bend is in mech/analysis/check_tolerance.py. The crush ribs are left out.
"""

import os
import sys

import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import housing_params as p  # noqa: E402
import shapes as sh  # noqa: E402
import usb_side as usb  # noqa: E402

BUILD = os.environ.get("MECH_BUILD_DIR", "build/mech")
LIMIT_MM3 = 1e-3
ANGLES = [x / 2 for x in range(0, 21)] + list(range(11, 31))
STEP = 0.1  # mm, search grid
PIVOT = sh.V(p.D_PCB / 2, 0, 0)  # the edge of the board at the connector


def load_base():
    base = Part.Shape()
    base.importBrep(os.path.join(BUILD, "base_without_ribs.brep"))
    base = base.common(sh.box((-40, -40, p.FLOOR), (40, 40, 20)))
    r0 = usb.spring_radii()[0]
    for a in p.SPRING_DEG:
        base = base.cut(sh.radial_box((28.0, r0 + 0.01), 5.4, (6.7, 8.4), a))
    return base


def board_with_parts():
    """Largest board, the shell of J1 and the radio module; underside at z 0."""
    pcb = usb.board(p.TOL_PCB_D, 0.0)
    shell = sh.moved(usb.shell(), z=-p.Z_PCB_BOT)
    module = sh.box(
        (-p.MOD_INNER_R - p.MOD_STANDIN_L, -p.MOD_HALF_W, p.T_PCB),
        (-p.MOD_INNER_R, p.MOD_HALF_W, p.T_PCB + p.H_MODULE),
    )
    return Part.makeCompound([pcb, shell, module])


def find_place(base, tilted, near):
    """Smallest move from `near` without overlap; the least overlap when there is none."""
    grid = [(i, k) for i in range(-30, 3) for k in range(-4, 16)]
    grid.sort(key=lambda c: abs(c[0] - near[0]) + abs(c[1] - near[1]))
    best = None
    for i, k in grid:
        v = base.common(sh.moved(tilted, i * STEP, 0, p.Z_PCB_BOT + k * STEP)).Volume
        if best is None or v < best[0]:
            best = (v, (i, k))
        if v < LIMIT_MM3:
            break
    return best


def main():
    base, board = load_base(), board_with_parts()
    near, worst = (0, 0), 0.0
    for deg in ANGLES:
        tilted = board.copy()
        tilted.rotate(PIVOT, sh.V(0, 1, 0), deg)
        clash, near = find_place(base, tilted, near)
        assert clash < LIMIT_MM3, f"the board does not go in at {deg} degrees: {clash:.3f} mm3"
        worst = max(worst, clash)
    print(f"assembly: the board goes in, {len(ANGLES)} steps, largest overlap {worst:.4f} mm3")


main()
