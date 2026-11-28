# SPDX-License-Identifier: Apache-2.0
"""LED cells of the P1 board: references, data chain and the capacitor rule (plan 08 section S).

Pure Python, no KiCad import. It owns the reference naming (`cell_refs`), the data chain
(`chain_links`), the bypass capacitor candidates of every LED (`led_cap_candidates`) and the
fixed courtyard pairs of U9 (`u9_courtyard_pairs`). `mech_outline` owns the geometry; this module
imports it and never the reverse.

Profiles: `r46` is the stored 46 mm board (D1 to D16, caps C8 to C23, one uniform ring); `r58` is
the round 58.5 mm board (ADR-0027): D1 to D16 arc A (24.5 to 155.5 degrees), D17 to D32 arc B
(204.5 to 335.5), D33 to D36 the centre LEDs at 135, 225, 315 and 45 degrees; caps C8 to C23, C35
to C50 and C51 to C54. Chain (r58): input, D17 to D32, across the J1 gap to D1, D1 to D16, D16 to
D33, D33 to D36 (D36 has no link).

Geometry in the mechanical frame (mm, azimuth 0 = +X, counter-clockwise). Courtyards are the file
coordinates of the library footprints. Analysis only: nothing here is a placement.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import mech_outline as mo
from mech_outline import Point, Poly

# Courtyard gap that counts as clear (touching courtyards are not accepted).
LED_CAP_GAP = 0.02
# Tangential slide of a cap beside its nominal position: the only slide limit.
CAP_SLIDE_MAX_MM = 1.5
CAP_SLIDE_STEP_MM = 0.05
CAP_INWARD_STEP_MM = 0.01
# The nominal position clears its own LED by exactly the gap: float noise must not decide.
CLEAR_EPS = 1e-6
OVERLAP_EPS = 1e-9
# 0603 pad centre from the cap centre along the long axis, and the pad size (along, across).
CAP_PAD_CENTRE_MM = 0.775
CAP_PAD_SIZE_MM = (0.9, 0.95)
FIRST_CAP_ARC_A = 8  # C8 to C23 for D1 to D16
FIRST_CAP_ARC_B = 35  # C35 to C50 for D17 to D32
FIRST_CAP_CENTRE = 51  # C51 to C54 for D33 to D36
NOTCH_POLY_SIDES = 48


class Cell(NamedTuple):
    """One LED with its capacitor. `pos` indexes the list of its own kind of geometry."""

    led: str
    cap: str
    kind: str  # "arc" (ring_azimuths) or "centre" (centre_positions)
    pos: int


class Link(NamedTuple):
    """One data connection.

    `kind` is "laid" (grid router), "long" or "input" (both left to Freerouting); `src` is
    "INPUT" for the input link.
    """

    src: str
    dst: str
    kind: str


class CapPose(NamedTuple):
    """A position of a cap: radial `side`, tangential `slide_mm` (+: counter-clockwise), inward."""

    side: str  # "inside" or "outside" the LED
    slide_mm: float
    inward_mm: float


def cell_refs(profile: str | None = None) -> list[Cell]:
    """All cells in reference order (D1 upwards)."""
    p = mo.prof(profile)
    if not p.n_arc:
        return [Cell(f"D{i + 1}", f"C{i + FIRST_CAP_ARC_A}", "arc", i) for i in range(p.n_ring)]
    n = p.n_arc
    cells = [Cell(f"D{i + 1}", f"C{i + FIRST_CAP_ARC_A}", "arc", i) for i in range(n)]
    cells += [Cell(f"D{n + i + 1}", f"C{i + FIRST_CAP_ARC_B}", "arc", n + i) for i in range(n)]
    cells += [
        Cell(f"D{p.n_ring + i + 1}", f"C{i + FIRST_CAP_CENTRE}", "centre", i)
        for i in range(p.n_centre)
    ]
    return cells


def _pairs(refs: list[str]) -> list[Link]:
    return [Link(a, b, "laid") for a, b in zip(refs, refs[1:], strict=False)]


def chain_links(profile: str | None = None) -> list[Link]:
    """The data chain in chain order."""
    p = mo.prof(profile)
    leds = [c.led for c in cell_refs(profile)]
    if not p.n_arc:
        return _pairs(leds)
    n = p.n_arc
    arc_a, arc_b, centre = leds[:n], leds[n : 2 * n], leds[2 * n :]
    links = [Link("INPUT", arc_b[0], "input")]
    links += _pairs(arc_b)
    links.append(Link(arc_b[-1], arc_a[0], "long"))
    links += _pairs(arc_a)
    links.append(Link(arc_a[-1], centre[0], "long"))
    links += _pairs(centre)
    return links


def chain_order(profile: str | None = None) -> list[Cell]:
    """The cells in chain order: D1 to D16 (r46); D17 to D32, D1 to D16, D33 to D36 (r58)."""
    cells = cell_refs(profile)
    p = mo.prof(profile)
    if not p.n_arc:
        return cells
    n = p.n_arc
    return cells[n : 2 * n] + cells[:n] + cells[2 * n :]


def _need_r58(profile: str | None, what: str) -> None:
    if not mo.prof(profile).n_arc:
        raise ValueError(f"{what} exists for the r58 profile only")


def _cell_geometry(profile: str | None, idx: int) -> tuple[float, float]:
    """(radius, azimuth) of LED number idx; the cell list index selects ring or centre."""
    cell = cell_refs(profile)[idx]
    if cell.kind == "arc":
        return mo.prof(profile).r_ring, mo.ring_azimuths(profile)[cell.pos]
    x, y, az = mo.centre_positions(profile)[cell.pos]
    return math.hypot(x, y), az


def led_court(profile: str | None, idx: int, grow_mm: float = 0.0) -> Poly:
    """Courtyard of LED number idx (index into `cell_refs`), grown by grow_mm per side."""
    r, az = _cell_geometry(profile, idx)
    return mo.led_court_poly(az, r, grow_mm)


def _arc_group(profile: str | None, idx: int) -> int:
    n = mo.prof(profile).n_arc
    return cell_refs(profile)[idx].pos // n if n else 0


def led_neighbours(profile: str | None, idx: int) -> list[int]:
    """Indices of the LEDs whose courtyards bound the cap band of LED idx.

    The next LEDs on the same arc, or the other centre LEDs.
    """
    cells = cell_refs(profile)
    if cells[idx].kind == "centre":
        return [j for j, c in enumerate(cells) if c.kind == "centre" and j != idx]
    return [
        j
        for j in (idx - 1, idx + 1)
        if 0 <= j < len(cells)
        and cells[j].kind == "arc"
        and _arc_group(profile, j) == _arc_group(profile, idx)
    ]


def cap_nominal_r(
    profile: str | None, side: str, grow_mm: float = 0.0, r_led: float | None = None
) -> float:
    """Nominal radius of a cap centre.

    LED courtyard half height + gap + cap courtyard half height from the LED centre: 24.00 inside
    and 28.00 outside for the ring LEDs at R 26.0. The courtyards may be grown (perturbation test).
    """
    r = mo.prof(profile).r_ring if r_led is None else r_led
    d = mo.LED_COURT_MM[1] / 2.0 + grow_mm + LED_CAP_GAP + mo.CAP_COURT_MM[1] / 2.0 + grow_mm
    if side == "inside":
        return r - d
    if side == "outside":
        return r + d
    raise ValueError(f"unknown side {side!r}")


def _cap_centre(
    profile: str | None, idx: int, pose: CapPose, grow_mm: float
) -> tuple[Point, float]:
    r, az = _cell_geometry(profile, idx)
    r_cap = cap_nominal_r(profile, pose.side, grow_mm, r) - pose.inward_mm
    cx, cy = mo.polar(r_cap, az)
    a = math.radians(az)
    return (cx - pose.slide_mm * math.sin(a), cy + pose.slide_mm * math.cos(a)), az


def cap_centre_mm(profile: str | None, idx: int, pose: CapPose) -> Point:
    """Centre of the cap of LED idx at `pose` (mechanical mm); the courtyard is drawn around it."""
    _need_r58(profile, "cap_centre_mm")
    return _cap_centre(profile, idx, pose, 0.0)[0]


def cap_court_poly(profile: str | None, idx: int, pose: CapPose, grow_mm: float = 0.0) -> Poly:
    """Courtyard of the cap of LED idx at `pose` (long axis tangential)."""
    (cx, cy), az = _cap_centre(profile, idx, pose, grow_mm)
    hx = mo.CAP_COURT_MM[0] / 2.0 + grow_mm
    hy = mo.CAP_COURT_MM[1] / 2.0 + grow_mm
    return mo.rect_poly(cx, cy, hx, hy, az - 90.0)


def cap_pad_polys(profile: str | None, idx: int, pose: CapPose) -> list[Poly]:
    """The two pads of the cap of LED idx at `pose` (rectangles of the file size)."""
    (cx, cy), az = _cap_centre(profile, idx, pose, 0.0)
    a = math.radians(az - 90.0)
    hx, hy = CAP_PAD_SIZE_MM[0] / 2.0, CAP_PAD_SIZE_MM[1] / 2.0
    return [
        mo.rect_poly(
            cx + s * CAP_PAD_CENTRE_MM * math.cos(a),
            cy + s * CAP_PAD_CENTRE_MM * math.sin(a),
            hx,
            hy,
            az - 90.0,
        )
        for s in (-1.0, 1.0)
    ]


def _polar_box(az: float, r0: float, r1: float, half: float) -> Poly:
    a = math.radians(az)
    corners = ((r0, -half), (r1, -half), (r1, half), (r0, half))
    return [
        (r * math.cos(a) - t * math.sin(a), r * math.sin(a) + t * math.cos(a)) for r, t in corners
    ]


def _sw1_box() -> Poly:
    hx, hy = mo.SW1_COURT_MM[0] / 2.0, mo.SW1_COURT_MM[1] / 2.0
    return mo.box_poly(-hx, -hy, hx, hy)


def fixed_obstacles(
    profile: str | None = None, foot_edge_y: float | None = None
) -> list[tuple[str, Poly, float]]:
    """Obstacles that do not depend on the placed board: (name, polygon, required gap in mm).

    The four wall feet (`foot_edge_y` moves their outer edge: other readings of the ADR figure),
    the notch, the three hook keep-outs, the panel tab boxes, the U9 library courtyard and antenna
    strip, and SW1. The placer adds the caps already placed and J1.
    """
    _need_r58(profile, "fixed_obstacles")
    p = mo.prof(profile)
    out: list[tuple[str, Poly, float]] = [
        (n, poly, LED_CAP_GAP) for n, poly in mo.wall_foot_keepouts(profile, edge_y=foot_edge_y)
    ]
    ncx, ncy = mo.polar(p.r_pcb, float(mo.m("NOTCH_AZ")))
    # Circumscribed polygon: never smaller than the notch circle.
    nr = float(mo.m("NOTCH_R")) / math.cos(math.pi / NOTCH_POLY_SIDES)
    angles = [2.0 * math.pi * k / NOTCH_POLY_SIDES for k in range(NOTCH_POLY_SIDES)]
    notch = [(ncx + nr * math.cos(t), ncy + nr * math.sin(t)) for t in angles]
    out.append(("notch", notch, mo.NOTCH_PART_GAP_MM))
    out += [
        (f"hook_{az:g}", _polar_box(az, r0, r1, half), LED_CAP_GAP)
        for az, r0, r1, half in mo.hook_keepouts(profile)
    ]
    out += [(n, poly, LED_CAP_GAP) for n, poly in mo.panel_tab_keepouts(profile)]
    out.append(("u9_courtyard", mo.u9_court_poly(profile), LED_CAP_GAP))
    out.append(("u9_strip", mo.box_poly(*mo.antenna_strip(profile)), LED_CAP_GAP))
    out.append(("sw1", _sw1_box(), LED_CAP_GAP))
    return out


def _bbox(poly: Poly) -> tuple[float, float, float, float]:
    xs = [q[0] for q in poly]
    ys = [q[1] for q in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _clear(a: Poly, b: Poly, gap: float) -> bool:
    """True when the polygons are at least `gap` apart (exact polygon distance).

    A bounding box test answers the far cases.
    """
    ax0, ay0, ax1, ay1 = _bbox(a)
    bx0, by0, bx1, by1 = _bbox(b)
    if ax0 - bx1 > gap or bx0 - ax1 > gap or ay0 - by1 > gap or by0 - ay1 > gap:
        return True
    return mo.poly_distance(a, b) >= gap - CLEAR_EPS


def led_cap_candidates(
    profile: str | None = None, grow_mm: float = 0.0, foot_edge_y: float | None = None
) -> dict[str, list[CapPose]]:
    """Free positions of the bypass cap of every LED, keyed by LED reference (r58 only).

    For each side (inside, outside; centre cells: outside only) and each tangential slide of
    -CAP_SLIDE_MAX_MM to +CAP_SLIDE_MAX_MM (0.05 mm steps) the cap radius is the nominal one
    shifted inward by the smallest amount (0.01 mm steps, at most the profile's `cap_inward_max`)
    that clears its own LED and the neighbour LED courtyards by LED_CAP_GAP. The pose is dropped
    when it meets a fixed obstacle (`fixed_obstacles`). Clearances are exact polygon distances.
    `grow_mm` grows the LED and cap courtyards per side (perturbation test); `foot_edge_y` moves
    the foot keep-out edge.
    """
    _need_r58(profile, "led_cap_candidates")
    p = mo.prof(profile)
    obstacles = fixed_obstacles(profile, foot_edge_y)
    n_slide = round(CAP_SLIDE_MAX_MM / CAP_SLIDE_STEP_MM)
    n_inward = round(p.cap_inward_max / CAP_INWARD_STEP_MM)
    out: dict[str, list[CapPose]] = {}
    for idx, cell in enumerate(cell_refs(profile)):
        leds = [led_court(profile, j, grow_mm) for j in [idx, *led_neighbours(profile, idx)]]
        poses: list[CapPose] = []
        for side in ("inside", "outside") if cell.kind == "arc" else ("outside",):
            for k in range(-n_slide, n_slide + 1):
                slide = round(k * CAP_SLIDE_STEP_MM, 10)
                for ik in range(n_inward + 1):
                    pose = CapPose(side, slide, round(ik * CAP_INWARD_STEP_MM, 10))
                    poly = cap_court_poly(profile, idx, pose, grow_mm)
                    if all(_clear(poly, led, LED_CAP_GAP) for led in leds):
                        if all(_clear(poly, ob, gap) for _, ob, gap in obstacles):
                            poses.append(pose)
                        break
        out[cell.led] = poses
    return out


def _pose_cost(pose: CapPose) -> float:
    return abs(pose.slide_mm) + 10.0 * pose.inward_mm + (0.5 if pose.side == "outside" else 0.0)


def _groups(profile: str | None) -> list[list[int]]:
    """Cell indices in runs of neighbouring caps: each arc, and each centre cell alone."""
    groups: list[list[int]] = []
    for idx, cell in enumerate(cell_refs(profile)):
        same_arc = (
            cell.kind == "arc"
            and bool(groups)
            and cell_refs(profile)[groups[-1][0]].kind == "arc"
            and _arc_group(profile, groups[-1][0]) == _arc_group(profile, idx)
        )
        if same_arc:
            groups[-1].append(idx)
        else:
            groups.append([idx])
    return groups


def cap_assignment(profile: str | None = None, grow_mm: float = 0.0) -> dict[str, CapPose]:
    """One pose per LED such that neighbouring caps clear each other by LED_CAP_GAP.

    The assignment has the lowest total cost (small slide, small inward shift, inside before
    outside): a dynamic programme along each arc. Raises ValueError when an arc has none.
    """
    cands = led_cap_candidates(profile, grow_mm)
    cells = cell_refs(profile)
    chosen: dict[str, CapPose] = {}
    for group in _groups(profile):
        poses = {i: cands[cells[i].led] for i in group}
        polys = {i: [cap_court_poly(profile, i, q, grow_mm) for q in poses[i]] for i in group}
        best: list[list[tuple[float, int]]] = []
        for step, i in enumerate(group):
            row: list[tuple[float, int]] = []
            for ci, pose in enumerate(poses[i]):
                if step == 0:
                    row.append((_pose_cost(pose), -1))
                    continue
                prev = group[step - 1]
                options = [
                    (cost, pj)
                    for pj, (cost, _) in enumerate(best[step - 1])
                    if cost < math.inf and _clear(polys[prev][pj], polys[i][ci], LED_CAP_GAP)
                ]
                if options:
                    cost, pj = min(options)
                    row.append((cost + _pose_cost(pose), pj))
                else:
                    row.append((math.inf, -1))
            best.append(row)
        if not best[-1] or min(best[-1])[0] == math.inf:
            raise ValueError(f"no cap assignment for the arc of {cells[group[0]].led}")
        ci = min(range(len(best[-1])), key=lambda c: best[-1][c][0])
        for step in range(len(group) - 1, -1, -1):
            chosen[cells[group[step]].led] = poses[group[step]][ci]
            ci = best[step][ci][1]
    return chosen


def u9_courtyard_pairs(profile: str | None = None) -> list[tuple[str, str]]:
    """Fixed parts whose courtyards overlap the U9 library courtyard (the LEDs and SW1).

    Expected exactly D15, D16, D17 and D18: four pairs, against the waiver of 14 for
    `courtyards_overlap`, which is not extended.
    """
    _need_r58(profile, "u9_courtyard_pairs")
    u9 = mo.u9_court_poly(profile)
    pairs = [
        (cell.led, "U9")
        for idx, cell in enumerate(cell_refs(profile))
        if mo.poly_distance(led_court(profile, idx), u9) < OVERLAP_EPS
    ]
    if mo.poly_distance(_sw1_box(), u9) < OVERLAP_EPS:
        pairs.append(("SW1", "U9"))
    return pairs
