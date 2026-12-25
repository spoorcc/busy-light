# SPDX-License-Identifier: Apache-2.0
"""Orientation marks: a dot on the top silkscreen at pin 1 (or the cathode) of each polarised part (plan 34 L1, rule RQ-15).

The list of parts and pads is the draft policy `scripts/hwq/policy/lumnal-draft.json`, the same list that the rule reads. The geometry is
in `dot_place` (pure; tests/test_orientation_marks.py). `pcb_finish.py` calls `add_marks` before it places the texts, so the texts
avoid the dots."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

POLICY = Path(__file__).resolve().parents[3] / "scripts" / "hwq" / "policy" / "lumnal-draft.json"
DOT_R = 0.2               # mm: dot of 0.4 mm
PAD_CLEAR = 0.15          # mm from the dot to a pad (shop value for silkscreen)
SPARE = 0.02              # mm above PAD_CLEAR, for the rounding of the file
VALUE_CLEAR = DOT_R + PAD_CLEAR + SPARE     # mm that a value text keeps from the centre of a dot and from a silkscreen name
REACH = 1.8               # mm, pad edge to the middle of the dot (the rule permits 2.0)
STEP = 0.05
NM = 1e6
Quad = list[tuple[float, float]]


def quad_dist(p: tuple[float, float], q: Quad) -> float:
    """Distance of a point to a convex polygon; 0 inside."""
    signs = set()
    best = math.inf
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        dx, dy = bx - ax, by - ay
        n = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / n)) if n else 0.0
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
        c = dx * (p[1] - ay) - dy * (p[0] - ax)
        if abs(c) > 1e-12:
            signs.add(c > 0)
    return best if len(signs) > 1 else 0.0


def wanted_pads(policy: dict, refs: list[str]) -> dict[str, str]:
    """ref -> pad that gets the mark, for the parts of the policy list."""
    return {r: str(rule["pad"]) for r in refs for rule in policy["polarised"] if re.fullmatch(rule["refs"], r)}


def dot_place(pad: Quad, centre: tuple[float, float], all_pads: list[Quad], rival_pads: list[Quad], bodies: list[Quad], dots: list[tuple[float, float]],
              inside) -> tuple[float, float] | None:
    """The free spot nearest to `pad`: clear of every pad, outside every body, nearer to `pad` than to a rival pad (a pad of a
    polarised part, the own part included), on the side of the pad away from the part `centre` when two spots are equal."""
    cx, cy = sum(x for x, _ in pad) / 4, sum(y for _, y in pad) / 4
    span = max(math.hypot(x - cx, y - cy) for x, y in pad) + REACH
    n = int(span / STEP) + 1
    near = [[q for q in qs if quad_dist((cx, cy), q) <= 2 * span] for qs in (rival_pads, all_pads, bodies)]       # the rest is out of reach
    rival_pads, all_pads, bodies = near
    best = None
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = (round(cx + i * STEP, 3), round(cy + j * STEP, 3))
            d = quad_dist(p, pad)
            if not DOT_R + PAD_CLEAR + SPARE <= d <= REACH:
                continue
            score = (round(d, 2), -round(math.hypot(p[0] - centre[0], p[1] - centre[1]), 3), p)
            if best is not None and score >= best:
                continue
            if any(quad_dist(p, q) < d + 0.1 for q in rival_pads):
                continue
            if any(quad_dist(p, q) < DOT_R + PAD_CLEAR + SPARE for q in all_pads):
                continue
            if any(quad_dist(p, q) < DOT_R + SPARE for q in bodies) or any(math.hypot(p[0] - x, p[1] - y) < 4 * DOT_R for x, y in dots) or not inside(*p):
                continue
            best = score
    return best[2] if best else None


def _quads(board):
    """Pads and F.Fab bodies of the top side as polygons: ref -> {pad number: [quads]}, ref -> body quad."""
    import pcbnew  # noqa: PLC0415
    pads, bodies = {}, {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            if not p.IsOnLayer(pcbnew.F_Cu):
                continue
            sx, sy = p.GetSizeX() / 2, p.GetSizeY() / 2
            a = p.GetOrientation().AsRadians()
            c, s = math.cos(a), math.sin(a)
            o = p.GetPosition()
            pads.setdefault(ref, {}).setdefault(p.GetNumber(), []).append(
                [((o.x + x * c + y * s) / NM, (o.y - x * s + y * c) / NM) for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))])
        if f.IsFlipped():
            continue
        a = f.GetOrientation().AsRadians()
        c, s = math.cos(a), math.sin(a)
        o = f.GetPosition()
        xs, ys = [], []
        for g in f.GraphicalItems():
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab:
                pts = [g.GetPolyShape().COutline(0).CPoint(k) for k in range(g.GetPolyShape().COutline(0).PointCount())] if g.GetShape() == pcbnew.SHAPE_T_POLY else [g.GetStart(), g.GetEnd()]
                for q in pts:
                    dx, dy = q.x - o.x, q.y - o.y
                    xs.append(dx * c - dy * s)
                    ys.append(dx * s + dy * c)
        if xs:
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            bodies[ref] = [((o.x + x * c + y * s) / NM, (o.y - x * s + y * c) / NM) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return pads, bodies


def line_test(board, margin: float):
    """`free(x, y)`: no drawn line on the top fab and courtyard layers within `margin` (mm). The strict DRC measures its
    silkscreen clearance to these layers too, so a dot across a courtyard line is a finding. The value texts give way to the dots (`move_values`)."""
    import pcbnew  # noqa: PLC0415
    layers = (pcbnew.F_Fab, pcbnew.F_CrtYd)
    lim = int(margin * NM)
    items = []
    for f in board.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() in layers and g.GetClass() == "PCB_SHAPE":
                box = g.GetBoundingBox()
                box.Inflate(lim)
                items.append((box, g.GetEffectiveShape()))

    def free(x: float, y: float) -> bool:
        q = pcbnew.VECTOR2I(int(round(x * NM)), int(round(y * NM)))
        return not any(box.Contains(q) and s.Collide(q, lim) for box, s in items)
    return free


def move_values(board, dots: list[tuple[float, float]], margin: float, names=()) -> list[str]:
    """Move each value text (F.Fab, not printed) that a dot or a box of `names` (x0, y0, x1, y1 in mm: the silkscreen names) touches
    to the nearest place without one. Returns the parts moved."""
    import pcbnew  # noqa: PLC0415
    lim = int(margin * NM)
    points = [pcbnew.VECTOR2I(int(round(x * NM)), int(round(y * NM))) for x, y in dots]
    named = [pcbnew.BOX2I(pcbnew.VECTOR2I(int(x0 * NM), int(y0 * NM)), pcbnew.VECTOR2L(int((x1 - x0) * NM), int((y1 - y0) * NM))) for x0, y0, x1, y1 in names]
    steps = sorted(((i * 0.25, j * 0.25) for i in range(-20, 21) for j in range(-20, 21)), key=lambda s: (round(math.hypot(*s), 3), s))
    moved = []
    for f in board.GetFootprints():
        v = f.Value()
        if v.GetLayer() != pcbnew.F_Fab or not v.IsVisible():
            continue
        home = v.GetPosition()
        for dx, dy in steps:
            v.SetPosition(pcbnew.VECTOR2I(int(home.x + dx * NM), int(home.y + dy * NM)))
            box = v.GetBoundingBox()
            box.Inflate(lim)
            if not any(box.Contains(q) for q in points) and not any(box.Intersects(n) for n in named):
                break
        else:
            raise ValueError(f"{f.GetReference()}: no place for the value text beside the orientation marks")
        if v.GetPosition() != home:
            moved.append(f.GetReference())
    return moved


def add_marks(board, inside) -> tuple[dict[str, tuple[float, float]], list[str]]:
    """Add a dot for every part of the policy list. Returns (ref -> position, parts without a free spot). `inside(x, y)`: on the board."""
    import pcbnew  # noqa: PLC0415
    pads, bodies = _quads(board)
    wanted = wanted_pads(json.loads(POLICY.read_text(encoding="utf-8")), sorted(pads))
    flat = [q for m in pads.values() for qs in m.values() for q in qs]
    free = line_test(board, DOT_R + PAD_CLEAR + SPARE)
    placed, missing = {}, []
    for ref, num in sorted(wanted.items()):
        own = pads[ref].get(num, [None])[0]
        f = board.FindFootprintByReference(ref)
        rivals = [q for r in wanted for n, qs in pads[r].items() if (r, n) != (ref, num) for q in qs]
        spot = own and dot_place(own, (f.GetPosition().x / NM, f.GetPosition().y / NM), flat, rivals, list(bodies.values()), list(placed.values()), lambda x, y: inside(x, y) and free(x, y))
        if not spot:
            missing.append(ref)
            continue
        placed[ref] = spot
        c = pcbnew.PCB_SHAPE(board)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE)
        c.SetLayer(pcbnew.F_SilkS)
        c.SetCenter(pcbnew.VECTOR2I(int(round(spot[0] * NM)), int(round(spot[1] * NM))))
        c.SetEnd(pcbnew.VECTOR2I(int(round((spot[0] + DOT_R / 2) * NM)), int(round(spot[1] * NM))))      # radius 0.1 and stroke 0.2: a full dot of 0.4 mm
        c.SetWidth(int(DOT_R * NM))
        c.SetFilled(True)
        board.Add(c)
    move_values(board, list(placed.values()), VALUE_CLEAR)
    return placed, missing
