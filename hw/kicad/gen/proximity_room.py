# SPDX-License-Identifier: Apache-2.0
"""Legal room for the plan 11 proximity rules (plan 11 C2 and C4, S1 test, S4 report; HW-018).

A part is legal at a centre when the placer would accept it: its rectangle (pad extent plus `MARGIN_EXT`, grown by
`PLACE_MARGIN` on every side, as `pcb_place.Placer.rect`) passes `pcb_full`'s `region_ok` (module, strip, J1 block, wall feet, U9 courtyard).
Room is measured for one part alone, so it bounds feasibility from above; it reads no part already in the land.
Frame: the placer's SA frame (origin at the board centre, y down). Pure functions on plain data; `stored_geometry` reads the stored board."""
import itertools
import math

import mech_outline as MO
import pcb_full

PLACE_GRID_MM = 1.0        # the placer grid of every stored batch (env PLACE_GRID)
ROOM_STEP_MM = 0.1         # step of the area figures
MODULE_RULES = (("U8", 8.0), ("C6", 6.0), ("C55", 4.0))     # rule limits to the +3V3 pad of U9 (plan 11 C2)


def rect_of(part, x, y, rot, margin=pcb_full.PLACE_MARGIN):
    """Placer rectangle of `part` ({'w','h'}) at (x, y), rotation `rot` degrees, as `Placer.rect`."""
    w, h = (part["w"], part["h"]) if rot % 180 == 0 else (part["h"], part["w"])
    return x - w / 2 - margin, y - h / 2 - margin, x + w / 2 + margin, y + h / 2 + margin


def region_checker(u9_mask):
    """`region_ok(x0, y0, x1, y1)` for side F in the SA frame, as `pcb_full.build.region_ok`."""
    def ok(x0, y0, x1, y1):
        return not u9_mask.hits_rect(x0, y0, x1, y1) and MO.movable_region_ok(x0, -y1, x1, -y0, "F")
    return ok


def legal_rotations(part, x, y, ok):
    """Rotations (0, 90) at which the part rectangle is legal at (x, y)."""
    return tuple(r for r in (0, 90) if ok(*rect_of(part, x, y, r)))


def room_mm2(part, pads, limit, ok, step=ROOM_STEP_MM):
    """Area (mm2) of the centres within `limit` mm of the nearest point of `pads` where the part is legal in some rotation."""
    x_lo = min(p[0] for p in pads) - limit
    y_lo = min(p[1] for p in pads) - limit
    span = int(math.ceil((max(p[0] for p in pads) - min(p[0] for p in pads) + 2 * limit) / step)) + 1
    spany = int(math.ceil((max(p[1] for p in pads) - min(p[1] for p in pads) + 2 * limit) / step)) + 1
    count = 0
    for i in range(span + 1):
        x = x_lo + i * step
        for j in range(spany + 1):
            y = y_lo + j * step
            if min(math.hypot(x - px, y - py) for px, py in pads) <= limit and legal_rotations(part, x, y, ok):
                count += 1
    return count * step * step


def grid_states(part, pads, limit, ok, grid=PLACE_GRID_MM):
    """Legal (x, y, rot) states of the part on the placer grid within `limit` mm of the nearest of `pads`."""
    xs = [p[0] for p in pads]
    ys = [p[1] for p in pads]
    out = []
    for gx in range(int(math.floor((min(xs) - limit) / grid)), int(math.ceil((max(xs) + limit) / grid)) + 1):
        for gy in range(int(math.floor((min(ys) - limit) / grid)), int(math.ceil((max(ys) + limit) / grid)) + 1):
            x, y = gx * grid, gy * grid
            if min(math.hypot(x - px, y - py) for px, py in pads) > limit:
                continue
            out.extend((x, y, r) for r in legal_rotations(part, x, y, ok))
    return out


def centres(states):
    """Distinct legal centres of a state list."""
    return {(x, y) for x, y, _ in states}


def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w > 0 and h > 0


def joint_combinations(parts, state_lists):
    """Number of ways to choose one legal state per part (same order as `state_lists`) with no two rectangles overlapping."""
    rects = [[rect_of(p, *s) for s in sts] for p, sts in zip(parts, state_lists)]
    total = 0
    for combo in itertools.product(*rects):
        if all(not _overlap(a, b) for a, b in itertools.combinations(combo, 2)):
            total += 1
    return total


def stored_geometry(board):
    """Parts and pads the room figures need, from a board file: ({ref: {'w','h'}}, u9_mask, {'+3V3': pads, 'VBUS': pads}).
    C55 does not exist on a board before plan 11 S2: it then takes the extent of C33 (the 100 nF 0402 of the same table). Pads are SA-frame points of U9
    (net +3V3) and J1 (net VBUS). Footprints are copied by rotating to 0 on side F as the placer does."""
    import pcbnew
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    parts = {}
    esd = "U16" if "U16" in fps else "U6"             # the ESD part near J1: the array U16 since plan 22 S5 (ADR-0035), U6 on older boards
    for ref, src in (("U8", "U8"), ("C6", "C6"), ("C55", "C55" if "C55" in fps else "C33"), (esd, esd)):
        fp = fps[src]
        pcb_full.orient(fp, 0, "F")
        x0, y0, x1, y1 = pcb_full.pad_extent_mm(fp, pcb_full.MARGIN_EXT)
        parts[ref] = {"w": x1 - x0 - 2 * pcb_full.MARGIN_EXT, "h": y1 - y0 - 2 * pcb_full.MARGIN_EXT}

    def pads(ref, net):
        return [(pcbnew.ToMM(p.GetPosition().x) - pcb_full.CX, pcbnew.ToMM(p.GetPosition().y) - pcb_full.CY)
                for p in fps[ref].Pads() if p.GetNetname() == net]
    return parts, region_checker(pcb_full.u9_courtyard_mask(fps["U9"])), {"+3V3": pads("U9", "+3V3"), "VBUS": pads("J1", "VBUS")}


def report(board):
    """The figures of plan 11 C2 and C4 as a dict (areas in mm2, counts of grid centres, joint combinations)."""
    parts, ok, pads = stored_geometry(board)
    out = {"area_mm2": {}, "centres": {}, "states": {}}
    esd = "U16" if "U16" in parts else "U6"
    cases = [("U8", "+3V3", 8.0), ("C6", "+3V3", 6.0), ("C55", "+3V3", 4.0), (esd, "VBUS", 4.0)]
    lists = {}
    for ref, net, lim in cases:
        out["area_mm2"][ref] = round(room_mm2(parts[ref], pads[net], lim, ok), 1)
        lists[ref] = grid_states(parts[ref], pads[net], lim, ok)
        out["centres"][ref] = len(centres(lists[ref]))
        out["states"][ref] = len(lists[ref])
    out["joint_module_rules"] = joint_combinations([parts[r] for r, _ in MODULE_RULES], [lists[r] for r, _ in MODULE_RULES])
    return out
