#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The drawings of the compliance view (plan 33, SYS-054, docs/design.md).

Line drawings, made from data: the housing from mech/analysis/housing_params.py, the places of the
parts from the board file, every number of a figure from a table of the controlled files. The page
and the print use the same drawings; the colours are classes in docs/site/_static/compliance.css.
"""

from __future__ import annotations

import datetime as dt
import html
import importlib.util
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_art as art  # noqa: E402
import docs_compliance_data as dc  # noqa: E402
import docs_compliance_tables as tab  # noqa: E402
import docs_led_layout as leds  # noqa: E402

Point = tuple[float, float]


def _housing() -> ModuleType:
    path = dc.ROOT / "mech" / "analysis" / "housing_params.py"
    spec = importlib.util.spec_from_file_location("housing_params", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HP = _housing()
esc = html.escape

# ---- a small oblique view: mm in, mm on paper out ---------------------------------------------

TURN = math.radians(38)  # the connector points to the front right
TILT = math.radians(27)  # how far the eye is above the desk
KY, KZ = math.sin(TILT), math.cos(TILT)


def flat(x: float, y: float) -> Point:
    return (x * math.cos(TURN) - y * math.sin(TURN), x * math.sin(TURN) + y * math.cos(TURN))


def view(x: float, y: float, z: float) -> Point:
    px, py = flat(x, y)
    return (px, py * KY - z * KZ)


def poly(points: list[Point], cls: str) -> str:
    return f'<path class="{cls}" d="M' + "L".join(f"{x:.2f} {y:.2f}" for x, y in points) + 'Z"/>'


def ellipse(z: float, r: float, cls: str) -> str:
    return f'<ellipse class="{cls}" cx="0" cy="{-z * KZ:.2f}" rx="{r:.2f}" ry="{r * KY:.2f}"/>'


def drum(z0: float, z1: float, r: float, top: str = "face", side: str = "side") -> str:
    """A closed cylinder on the axis."""
    y0, y1 = -z0 * KZ, -z1 * KZ
    return (
        f'<path class="{side}" d="M{-r:.2f} {y1:.2f}V{y0:.2f}A{r:.2f} {r * KY:.2f} 0 0 0 '
        f'{r:.2f} {y0:.2f}V{y1:.2f}Z"/>' + ellipse(z1, r, top)
    )


def block(at: Point, half: Point, z: Point, turn: float = 0.0, cls: str = "face") -> str:
    """A box on the board: centre, half sizes, bottom and top, turned about its own centre."""
    ca, sa = math.cos(turn), math.sin(turn)
    corners = [
        (
            at[0] + sx * half[0] * ca - sy * half[1] * sa,
            at[1] + sx * half[0] * sa + sy * half[1] * ca,
        )
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    out = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        middle = flat((a[0] + b[0]) / 2 - at[0], (a[1] + b[1]) / 2 - at[1])
        if middle[1] > 0:  # this side looks at the reader
            out.append(
                poly([view(*a, z[0]), view(*b, z[0]), view(*b, z[1]), view(*a, z[1])], "side")
            )
    return "".join([*out, poly([view(*c, z[1]) for c in corners], cls)])


# ---- the exploded drawing --------------------------------------------------------------------

# the height of each layer, mm: the gaps are free, the parts are to scale
LIFT = {"mount": -36.0, "label": -10.0, "base": 14.0, "board": 49.0, "lid": 79.0, "disc": 101.0}
RIGHT, LEFT = 50.0, -50.0


def _disc() -> str:
    z = LIFT["disc"]
    return drum(z, z + HP.DISC_T, HP.DISC_R)


def _lid() -> str:
    z = LIFT["lid"]
    high = HP.Z_LID_TOP - HP.H_JOINT
    r = HP.D_OUT / 2
    return (
        drum(z, z + high, r)
        + ellipse(z + high, HP.AP_R, "hollow")
        + '<clipPath id="ap"><ellipse cx="0" '
        + f'cy="{-(z + high) * KZ:.2f}" rx="{HP.AP_R}" ry="{HP.AP_R * KY:.2f}"/></clipPath>'
        + f'<g clip-path="url(#ap)">{ellipse(z + high - HP.LID_T, HP.AP_R, "line")}</g>'
    )


def _board(layer: str) -> str:
    """One kind of part on the board. The places are those of the board file."""
    z = LIFT["board"] + HP.T_PCB
    found = art.positions()
    cx, cy = art.CENTRE_MM

    def at(ref: str) -> Point:
        return (found[ref][0] - cx, found[ref][1] - cy)

    if layer == "board":
        sw = at("SW1")
        return (
            drum(LIFT["board"], z, HP.D_PCB / 2)
            + block(sw, (HP.SW_BODY_X / 2, HP.SW_BODY_Y / 2), (z, z + HP.SW_BODY_H))
            + block(at("U7"), (1.5, 1.5), (z, z + 1.0), cls="face mark")
        )
    if layer == "leds":
        out = []
        for x, y in sorted(leds.led_positions(), key=lambda p: flat(*p)[1]):
            out.append(block((x, y), (1.1, 1.0), (z, z + HP.H_LED), math.atan2(y, x), "face lamp"))
        return "".join(out)
    if layer == "module":
        length = HP.MOD_STANDIN_L
        x0 = -HP.MOD_INNER_R
        x1 = x0 - length
        can = 11.0  # the shield; the antenna is the rest, towards the board edge
        mid = (x0 + x1) / 2
        out = [block((mid, 0), (length / 2, HP.MOD_HALF_W), (z, z + 0.8))]
        shield = block(
            (x0 - can / 2, 0), (can / 2 - 0.4, HP.MOD_HALF_W - 0.5), (z + 0.8, z + HP.H_MODULE)
        )
        out.append(shield)
        trace = []  # the antenna drawn as the usual meander
        for i in range(5):
            y = -4.8 + i * 2.4
            pair = [(x1 + 0.8, y), (x1 + 4.0, y)]
            trace += pair if i % 2 == 0 else pair[::-1]
        out.append(
            '<path class="trace" d="M'
            + "L".join("{:.2f} {:.2f}".format(*view(*p, z + 0.8)) for p in trace)
            + '"/>'
        )
        return "".join(out)
    low, high = z + 0.2, z + 3.4  # J1: 1.8 to 5.0 mm above the underside of the board
    shell = block((27.1, 0), (4.6, HP.J1_HALF_W), (low, high))
    mouth = [
        view(31.7, y, low + 1.6 + dz)
        for y, dz in ((-3.4, 0.9), (3.4, 0.9), (4.0, 0), (3.4, -0.9), (-3.4, -0.9), (-4.0, 0))
    ]
    return shell + poly(mouth, "hollow")


def _base() -> str:
    z = LIFT["base"]
    r, inner = HP.D_OUT / 2, HP.D_OUT / 2 - HP.WALL
    top = z + HP.H_JOINT
    out = [drum(z, top, r), ellipse(top, inner, "hollow")]
    out.append(
        f'<clipPath id="in"><ellipse cx="0" cy="{-top * KZ:.2f}" rx="{inner}" ry="{inner * KY:.2f}"/>'
        '</clipPath><g clip-path="url(#in)">'
    )
    out.append(ellipse(z + HP.FLOOR, inner, "floor"))
    for deg in HP.POST_DEG:
        a = math.radians(deg)
        out.append(
            block(
                (HP.POST_R * math.cos(a), HP.POST_R * math.sin(a)),
                (HP.POST_PAD_R / 2, HP.POST_PAD_W / 2),
                (z + HP.FLOOR, z + HP.FLOOR + HP.POST_H),
                a,
            )
        )
    out.append("</g>")
    half = math.asin(HP.WIN_W / 2 / r)
    turns = [half * (i / 6 - 1) for i in range(13)]
    low, high = z + HP.WIN_ZC - HP.WIN_H / 2, z + HP.WIN_ZC + HP.WIN_H / 2
    rim = [view(r * math.cos(a), r * math.sin(a), low) for a in turns]
    rim += [view(r * math.cos(a), r * math.sin(a), high) for a in reversed(turns)]
    out.append(poly(rim, "hollow"))
    return "".join(out)


def _label() -> str:
    z = LIFT["label"]
    out = [block((0, 0), (10, 10), (z, z + 0.4), -TURN)]
    ca, sa = math.cos(-TURN), math.sin(-TURN)

    def at(x: float, y: float) -> Point:
        return view(x * ca - y * sa, x * sa + y * ca, z + 0.4)

    for y, x1 in ((-6.5, 2), (-3.5, 6), (-0.5, 4)):
        a, b = at(-7.5, y), at(x1, y)
        out.append(f'<path class="line" d="M{a[0]:.2f} {a[1]:.2f}L{b[0]:.2f} {b[1]:.2f}"/>')
    out.append(poly([at(1.5, 2.5), at(7.5, 2.5), at(7.5, 8), at(1.5, 8)], "hollow"))
    return "".join(out)


def _mount() -> str:
    """The locking ring of the accessory with its three lugs (MECH-007)."""
    z = LIFT["mount"]
    out = [drum(z, z + 1.6, HP.BAY_R_OUT + 2), ellipse(z + 1.6, HP.BAY_R_IN - 2, "hollow")]
    mid = (HP.BAY_R_IN + HP.BAY_R_OUT) / 2
    angles = sorted((math.radians(90 + 120 * i) for i in range(HP.BAY_LUGS)), key=math.sin)
    for a in angles:
        out.append(
            block(
                (mid * math.cos(a), mid * math.sin(a)),
                (1.6, mid * math.radians(HP.BAY_LUG_ARC_DEG) / 2),
                (z + 1.6, z + 1.6 + HP.BAY_LUG_W),
                a,
                "face mark",
            )
        )
    return "".join(out)


def _box() -> str:
    """Box and manual are not designed: dashed outlines."""
    y = 62.0
    return (
        f'<path class="ghost" d="M-20 {y}l12-6 28 4-12 6zM-20 {y}v13l28 5v-14M8 {y + 5}l12-7v13'
        f'l-12 7M-8 {y - 6}l3-3.4 25 3.4 0 3"/>'
        f'<path class="ghost" d="M-30 {y + 19}l9-4 8 3-9 4zM-22 {y + 22}l9-4 8 3-9 4z"/>'
    )


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}" if n else ""


def tally(part: dc.Part) -> str:
    """The second line of a call-out."""
    gaps = sum(r.state == "gap" for r in part.rows)
    words = [
        _count(len(part.hazards), "hazard", "hazards"),
        _count(gaps, "gap in the law list", "gaps in the law list"),
        _count(len(part.issues), "open point", "open points"),
    ]
    return " · ".join(w for w in words if w)


# part key -> (where the leader starts, x of the balloon, y of the balloon)
CALLS: dict[str, tuple[Point, float, float]] = {
    "housing": ((25.5, -LIFT["lid"] * KZ + 4), RIGHT, -82.0),
    "led-ring": ((26.8, -(LIFT["board"] + 2) * KZ - 6.2), RIGHT, -59.0),
    "radio": ((-18.5, -(LIFT["board"] + 4) * KZ - 3.5), LEFT, -65.0),
    "firmware": ((-10.5, -(LIFT["board"] + 4) * KZ - 4.0), LEFT, -86.0),
    "board": ((-16.5, -(LIFT["board"] + 1.6) * KZ + 9.0), LEFT, -36.0),
    "usb-input": ((23.6, -(LIFT["board"] + 2) * KZ + 7.8), RIGHT, -33.0),
    "label": ((9.0, 9.5), RIGHT, 0.0),
    "mount": ((-19.0, -LIFT["mount"] * KZ - 1), LEFT, 26.0),
    "box": ((-20.0, 69.0), LEFT, 58.0),
    "manufacturer": ((69.0, 72.0), 55.0, 43.0),
}


def balloon(part: dc.Part, url: str, current: bool) -> str:
    if part.key not in CALLS:
        raise dc.NavigationError(
            f"part {part.key!r} has no place on the drawing; add it to CALLS here"
        )
    (sx, sy), bx, by = CALLS[part.key]
    right = bx > 0
    maker = part.key == "manufacturer"
    edge = bx - 4.6 if right else bx + 4.6
    if maker:
        lead = (
            f'<path class="lead" d="M{sx:.1f} {sy:.1f}L{bx + 2.2:.1f} {by + 4.1:.1f}"/>'
            f'<circle class="dot" cx="{sx:.1f}" cy="{sy:.1f}" r=".9"/>'
        )
    else:
        lead = (
            f'<path class="lead" d="M{sx:.1f} {sy:.1f}L{edge:.1f} {by:.1f}"/>'
            f'<circle class="dot" cx="{sx:.1f}" cy="{sy:.1f}" r=".9"/>'
        )
    tx = bx + 7 if right else bx - 7
    side = "start" if right else "end"
    here = ' aria-current="page"' if current else ""
    lines = tally(part).split(" · ")
    second = " · ".join(lines[:2])
    third = " · ".join(lines[2:])
    text = (
        f'<text class="name" x="{tx}" y="{by - 0.4}" text-anchor="{side}">{esc(part.title)}</text>'
        f'<text class="tally" x="{tx}" y="{by + 4.0}" text-anchor="{side}">{esc(second)}</text>'
    )
    if third:
        text += (
            f'<text class="tally" x="{tx}" y="{by + 7.8}" text-anchor="{side}">{esc(third)}</text>'
        )
    x0 = bx - 5 if right else bx - 62
    return (
        f'<a class="call p{part.number}{" current" if current else ""}" href="{esc(url)}"{here}>'
        f'<rect class="hit" x="{x0}" y="{by - 6}" width="67" height="15"/>{lead}'
        f'<circle class="balloon" cx="{bx}" cy="{by}" r="4.6"/>'
        f'<text class="num" x="{bx}" y="{by + 1.75}" text-anchor="middle">{part.number}</text>'
        f"{text}</a>"
    )


def title_block(model: dc.Model) -> str:
    """As on a drawing sheet. The words come from `state` in navigation.yaml."""
    x, y, w = 42.0, 58.0, 76.0
    state = {k: s["value"] for k, s in model.nav["state"].items()}
    cells = [
        (0, 0, 46, "Product", "Lumnal", ""),
        (46, 0, 30, "Status", model.status, ""),
        (0, 9, 46, "Manufacturer", state["manufacturer"], "maker"),
        (46, 9, 30, "Test evidence", state["evidence"], ""),
        (0, 18, 46, "File", "docs/regulatory", ""),
        (46, 18, 30, "Assessed", model.assessed, ""),
    ]
    out = [f'<g class="titleblock"><rect class="frame" x="{x}" y="{y}" width="{w}" height="27"/>']
    for dx, dy, cw, head, value, cls in cells:
        out.append(
            f'<rect class="cell {cls and "p10"}" x="{x + dx}" y="{y + dy}" width="{cw}" height="9"/>'
            f'<text class="cap" x="{x + dx + 1.5}" y="{y + dy + 2.9}">{head}</text>'
            f'<text class="val" x="{x + dx + 1.5}" y="{y + dy + 7.4}">{esc(value)}</text>'
        )
    return "".join(out) + "</g>"


def exploded(model: dc.Model, url: Callable[[dc.Part], str], current: str = "") -> str:
    """Lumnal taken apart, from the button to the box, with one balloon per part."""
    top = -(LIFT["disc"] + 3) * KZ
    axis = f'<path class="axis" d="M0 {top - 14:.1f}V{-LIFT["mount"] * KZ + 14:.1f}"/>'
    kinds = [
        ("p9", _box()),
        ("p8", _mount()),
        ("p7", _label()),
        ("p1", _base()),
        ("p5", _board("board")),
        ("p3 p4", _board("module")),
        ("p2", _board("leds")),
        ("p6", _board("usb")),
        ("p1", _lid()),
        ("p1", _disc()),
    ]
    number = {p.key: p.number for p in model.parts}
    lit = f"p{number[current]}" if current else ""
    body = "".join(
        f'<g class="geo {k}{" lit" if lit and lit in k.split() else ""}">{shape}</g>'
        for k, shape in kinds
    )
    calls = "".join(balloon(p, url(p), p.key == current) for p in model.parts)
    block_ = title_block(model)
    if current == "manufacturer":
        block_ = block_.replace('class="cell p10"', 'class="cell p10 lit"')
    return (
        f'<svg class="exploded{" focus" if current else ""}" viewBox="-121 -108 242 196" '
        'role="group" aria-label="Lumnal taken apart into its layers. '
        f"{len(model.parts)} numbered parts, each a "
        f'link to its sheet">{axis}{body}{block_}{calls}</svg>'
    )


# ---- risk -------------------------------------------------------------------------------------

LOW_MAX, MEDIUM_MAX = 4, 9  # section 2 of the risk assessment


def level(s: int, li: int) -> str:
    n = s * li
    return "low" if n <= LOW_MAX else "medium" if n <= MEDIUM_MAX else "high"


def risk_mark(h: dc.Hazard | dc.Threat) -> str:
    """A 5 x 5 thumbnail: a filled dot for today, a ring for the target."""
    out = ['<svg class="riskmark" viewBox="0 0 30 30" role="img" aria-label="']
    s, li = h.initial
    goal = f"target {h.target[0] * h.target[1]}" if h.target else "no target yet"
    out.append(f'{h.hid}: {s * li} {h.level.lower()} today, {goal}">')
    for a in range(1, 6):
        for b in range(1, 6):
            out.append(
                f'<rect class="{level(a, b)}" x="{(b - 1) * 6}" y="{(5 - a) * 6}" width="6" height="6"/>'
            )

    def at(score: tuple[int, int]) -> Point:
        return ((score[1] - 0.5) * 6, (5.5 - score[0]) * 6)

    x, y = at(h.initial)
    if h.target and h.target != h.initial:
        tx, ty = at(h.target)
        out.append(f'<path class="go" d="M{x} {y}L{tx} {ty}"/>')
        out.append(f'<circle class="goal" cx="{tx}" cy="{ty}" r="2"/>')
    out.append(f'<circle class="now" cx="{x}" cy="{y}" r="2.2"/></svg>')
    return "".join(out)


def _matrix(hazards: list[dc.Hazard], goal: bool, x0: float, href: Callable[[str], str]) -> str:
    size = 58.0
    out = []
    for s in range(1, 6):
        for li in range(1, 6):
            x, y = x0 + (li - 1) * size, (5 - s) * size
            out.append(
                f'<rect class="{level(s, li)}" x="{x}" y="{y}" width="{size}" height="{size}"/>'
            )
            here = [h for h in hazards if (h.target if goal else h.initial) == (s, li)]
            for i, h in enumerate(here):
                cx, cy = x + 16 + (i % 2) * 26, y + 16 + (i // 2) * 26
                if len(here) == 1:
                    cx, cy = x + size / 2, y + size / 2
                out.append(
                    f'<a href="{esc(href(h.hid))}"><title>{h.hid} {esc(dc.plain(h.text))}</title>'
                    f'<circle class="{"goal" if goal else "now"}" cx="{cx}" cy="{cy}" r="12"/>'
                    f'<text class="{"" if goal else "on"}" x="{cx}" y="{cy + 4}" '
                    f'text-anchor="middle">{int(h.hid[2:])}</text></a>'
                )
    for li in range(1, 6):
        x = x0 + (li - 0.5) * size
        out.append(
            f'<text class="tick" x="{x}" y="{5 * size + 16}" text-anchor="middle">{li}</text>'
        )
    out.append(
        f'<text class="axisname" x="{x0 + 2.5 * size}" y="{5 * size + 34}" '
        'text-anchor="middle">likelihood</text>'
    )
    return "".join(out)


def risk_matrix(model: dc.Model, href: Callable[[str], str]) -> str:
    """Today beside the target: the same grid twice."""
    hazards = list(model.hazards.values())
    ticks = "".join(
        f'<text class="tick" x="-10" y="{(5.5 - s) * 58 + 4}" text-anchor="middle">{s}</text>'
        for s in range(1, 6)
    )
    without = ", ".join(str(int(h.hid[2:])) for h in hazards if h.target is None)
    high = sum(h.level == "High" for h in hazards)
    label = (
        f"Two grids of severity against likelihood. Today {high} hazards stand in the high zone; "
        "after proof none would."
    )
    return (
        f'<svg class="plate matrix" viewBox="-44 -32 690 394" role="group" aria-label="{label}">'
        '<text class="head" x="0" y="-12">Today, no test done</text>'
        '<text class="head" x="350" y="-12">Target, only after the tests pass</text>'
        f'<text class="axisname" x="-30" y="145" text-anchor="middle" transform="rotate(-90 -30 145)">'
        f"severity</text>{ticks}{_matrix(hazards, False, 0, href)}{_matrix(hazards, True, 350, href)}"
        f'<text class="note" x="0" y="350">No target yet: {without}. Dark cells: high. '
        "Hatched cells: medium.</text>"
        f"{HATCH}</svg>"
    )


HATCH = (
    '<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" '
    'patternTransform="rotate(45)"><path class="hatchline" d="M0 0V5"/></pattern></defs>'
)


# ---- rulers -----------------------------------------------------------------------------------

Bar = tuple[str, float, float]
Limit = tuple[str, float, float]


def ruler(
    bars: list[Bar], limits: list[Limit], span: tuple[int, int, int], unit: str, label: str
) -> str:
    """Ranges drawn on a scale rule, with the limits as bands through them."""
    low, high, step = span
    left, width, gap = 190.0, 460.0, 34.0

    def x(v: float) -> float:
        return left + (min(max(v, low), high) - low) / (high - low) * width

    top = 26.0 + 16 * (len(limits) - 1)
    bottom = top + gap * len(bars) + 8
    out = [
        f'<svg class="plate ruler" viewBox="0 0 740 {bottom + 40}" role="img" '
        f'aria-label="{esc(label)}">{HATCH}'
    ]
    for i, (name, a, b) in enumerate(limits):
        wide = max(x(b) - x(a), 0)
        if wide:
            out.append(
                f'<rect class="limit" x="{x(a):.1f}" y="{top - 8}" width="{wide:.1f}" '
                f'height="{bottom - top + 8}"/>'
            )
        out.append(f'<path class="limitline" d="M{x(a):.1f} {16 + i * 16}V{bottom}"/>')
        out.append(
            f'<text class="limitname" x="{x(a) + 5:.1f}" y="{16 + i * 16}">{esc(name)}</text>'
        )
    for i, (name, a, b) in enumerate(bars):
        y = top + gap * i + 8
        out.append(f'<text x="{left - 14}" y="{y + 12}" text-anchor="end">{esc(name)}</text>')
        out.append(
            f'<rect class="range" x="{x(a):.1f}" y="{y}" width="{x(b) - x(a):.1f}" height="16"/>'
        )
        out.append(f'<text class="ends" x="{x(b) + 7:.1f}" y="{y + 12}">{a:g} to {b:g}</text>')
    out.append(f'<path class="rule" d="M{left} {bottom}H{left + width}"/>')
    v = low
    while v <= high:
        big = (v - low) % (step * 2) == 0
        out.append(f'<path class="rule" d="M{x(v):.1f} {bottom}v{9 if big else 5}"/>')
        if big:
            out.append(
                f'<text class="tick" x="{x(v):.1f}" y="{bottom + 23}" text-anchor="middle">{v}</text>'
            )
        v += step
    out.append(
        f'<text class="tick" x="{left - 14}" y="{bottom + 23}" text-anchor="end">{unit}</text>'
    )
    return "".join(out) + "</svg>"


def _pair(text: str) -> tuple[float, float]:
    m = re.search(r"([\d.]+) to ([\d.]+)", text)
    if not m:
        raise dc.NavigationError(f"no range in {text!r}")
    return float(m.group(1)), float(m.group(2))


def _range_in(doc: dc.Doc, pattern: str) -> tuple[float, float]:
    m = re.search(pattern, doc.text)
    if not m:
        raise dc.NavigationError(f"{doc.key}: {pattern!r} is gone; correct the figure")
    return float(m.group(1)), float(m.group(m.lastindex or 1))


def temperature(model: dc.Model) -> str:
    doc = model.docs[dc.RISK_DOC]
    rows = dc.table(doc, "4.1")[1]
    bars = [(r[0].replace("load switch limit, fault", "fault"), *_pair(r[3])) for r in rows]
    limits = [
        ("touch limit (not confirmed)", *_range_in(doc, r"in the order of (\d+) to (\d+) degC")),
        ("PETG softens", *_range_in(doc, r"PETG softens near (\d+) to (\d+) degC")),
    ]
    over = sum(b[2] > limits[0][1] for b in bars)
    label = (
        f"Estimated surface temperature for {len(bars)} currents. {over} of them reach the touch "
        "limit of a plastic surface."
    )
    return ruler(bars, limits, (30, 120, 5), "°C", label)


def light(model: dc.Model) -> str:
    doc = model.docs[dc.RISK_DOC]
    bars = []
    for name, typical, bright in dc.table(doc, "4.3")[1]:
        cap = re.sub(r".*\((.+)\)", r"\1", name)
        bars.append((cap, float(typical.split()[0]), float(bright.split()[0])))
    lamp = _range_in(doc, r'lower limit of a "light source" is (\d+) lm')[0]
    label = "Estimated light output for three current caps, against the 60 lumen limit of a lamp."
    return ruler(bars, [("a lamp by law, from here up", lamp, lamp)], (0, 240, 10), "lumen", label)


# ---- time -------------------------------------------------------------------------------------


def _date(value: object) -> dt.date:
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))


def timeline(model: dc.Model) -> str:
    """A time line to scale, one lane per law."""
    start, end = dt.date(2025, 7, 1), dt.date(2028, 12, 31)
    left, width = 158.0, 650.0

    def x(d: dt.date) -> float:
        return left + (d - start).days / (end - start).days * width

    lanes = list(dict.fromkeys(d["law"] for d in model.nav["dates"]))
    gap, top = 52.0, 46.0
    bottom = top + gap * len(lanes)
    out = [
        f'<svg class="plate timeline" viewBox="0 0 872 {bottom + 16}" role="img" aria-label="Time '
        f'line from 2025 to 2028 with {len(model.nav["dates"])} legal dates in {len(lanes)} lanes">'
    ]
    for year in range(2025, 2029):
        for month in range(1, 13, 3):
            d = dt.date(year, month, 1)
            if d < start:
                continue
            cls = "year" if month == 1 else "quarter"
            out.append(f'<path class="{cls}" d="M{x(d):.1f} {28 if month == 1 else 34}V{bottom}"/>')
            if month == 1:
                out.append(f'<text class="yearname" x="{x(d) + 5:.1f}" y="26">{year}</text>')
    today = _date(model.assessed)
    for i, lane in enumerate(lanes):
        y = top + gap * i + 18
        out.append(f'<path class="rule" d="M0 {y + gap - 18}H{left + width}"/>')
        out.append(f'<text class="lane" x="0" y="{y + 5}">{esc(lane)}</text>')
        for d in (d for d in model.nav["dates"] if d["law"] == lane):
            a = _date(d["from"])
            when = f"{a.day} {a:%b %Y}"
            passed = a <= today
            if "until" in d:
                b = _date(d["until"])
                out.append(
                    f'<rect class="range" x="{x(a):.1f}" y="{y - 7}" width="{x(b) - x(a):.1f}" height="14"/>'
                )
                when = f"{when} to {b.day} {b:%b %Y}"
                tx = x(a) + 6 if x(b) - x(a) > 160 else x(b) + 8
                inside = tx < x(b)
                out.append(
                    f'<text class="{"in" if inside else "what"}" x="{tx:.1f}" y="{y + 4}">'
                    f'{esc(d["what"])}</text><text class="when" x="{x(a) + 1:.1f}" y="{y + 21}">{when}</text>'
                )
                continue
            out.append(
                f'<path class="flag{" past" if passed else ""}" d="M{x(a):.1f} {y - 9}v18"/>'
                f'<circle class="{"now" if passed else "goal"}" cx="{x(a):.1f}" cy="{y}" r="5"/>'
            )
            near = [x(_date(o["from"])) for o in model.nav["dates"] if o["law"] == lane]
            room = [*near, x(today), left + width + 60]  # what the words must not run into
            flip = any(x(a) < other < x(a) + 150 for other in room)
            tx = x(a) - 10 if flip else x(a) + 10
            anchor = "end" if flip else "start"
            out.append(
                f'<text class="what" x="{tx:.1f}" y="{y - 1}" text-anchor="{anchor}">{esc(d["what"])}</text>'
                f'<text class="when" x="{tx:.1f}" y="{y + 13}" text-anchor="{anchor}">{when}</text>'
            )
    out.append(f'<path class="today" d="M{x(today):.1f} 12V{bottom}"/>')
    out.append(
        f'<text class="todayname" x="{x(today) - 5:.1f}" y="12" text-anchor="end">assessed '
        f"{today.day} {today:%b %Y}</text>"
    )
    return "".join(out) + "</svg>"


def reporting(model: dc.Model) -> str:
    """The first two reports of CRA Art. 14 on a week-end: 24 and 72 hours to scale."""
    row = dc.table(model.docs["vulnerability-handling"], "3a")[1][0]
    first, second = (int(c.split()[0]) for c in row[1:3])
    if not row[1].endswith("hours") or not row[2].endswith("hours"):
        raise dc.NavigationError("vulnerability-handling: the reporting times are not in hours")
    start, per = 17, 7.0  # Friday 17:00; px per hour
    left, y, hours = 30.0, 74.0, 80

    def x(h: float) -> float:
        return left + h * per

    out = [
        f'<svg class="plate clock" viewBox="0 0 650 150" role="img" aria-label="Example: a flaw is '
        f"known on Friday at 17:00. The first report is due on Saturday, after {first} hours. The "
        f'second is due on Monday, after {second} hours.">'
    ]
    days = ("Friday", "Saturday", "Sunday", "Monday")
    for i, day in enumerate(days):
        a, b = max(24 * i - start, 0), min(24 * (i + 1) - start, hours)
        if day in ("Saturday", "Sunday"):
            out.append(
                f'<rect class="weekend" x="{x(a)}" y="40" width="{(b - a) * per}" height="68"/>'
            )
        out.append(
            f'<text class="tick" x="{x((a + b) / 2)}" y="126" text-anchor="middle">{day}</text>'
        )
    out.append(f'<path class="rule" d="M{x(0)} 108H{x(hours)}"/>')
    for h in range(0, hours + 1, 6):
        out.append(f'<path class="rule" d="M{x(h)} 108v-{8 if h % 24 == 0 else 4}"/>')
    out.append(f'<path class="run" d="M{x(0)} {y}H{x(second)}"/>')
    marks = ((0, "now", "Flaw known", "17:00"), (first, "goal", "First warning", f"{first} hours"))
    for h, cls, name, sub in (*marks, (second, "goal", "Notification", f"{second} hours")):
        side = "start" if h == 0 else "middle"
        out.append(f'<circle class="{cls}" cx="{x(h)}" cy="{y}" r="7"/>')
        tx = x(h) - 7 if h == 0 else x(h)
        out.append(f'<text class="what" x="{tx}" y="30" text-anchor="{side}">{name}</text>')
        out.append(f'<text class="when" x="{tx}" y="{y + 24}" text-anchor="{side}">{sub}</text>')
    return "".join(out) + "</svg>"


# ---- label, route, stack ----------------------------------------------------------------------


def label_figure(model: dc.Model) -> str:
    """The label area at its real size, with the smallest CE mark beside the list of its contents."""
    doc = model.docs["labelling-and-user-information"]
    side = int(_range_in(doc, r"label area is \[(\d+)\] x \[(\d+)\] mm")[0])
    mark = int(_range_in(doc, r"\| U1 \| CE marking[^|]*; (\d+) mm or higher")[0])
    rows = dc.table(doc, "1")[1]
    short: dict[str, str] = model.nav["label_items"]
    if list(short) != [r[0] for r in rows]:
        raise dc.NavigationError("the label list changed; correct label_items in navigation.yaml")
    high = 5.2 * len(rows) + 2
    out = [
        f'<svg class="plate label" style="width:130mm" viewBox="-12 -8 130 {high + 10}" role="img" '
        f'aria-label="The label area of {side} by {side} mm at real size, with a box of {mark} mm '
        f'for the smallest CE marking, beside the {len(rows)} items that belong on it">'
        f'<rect class="area" x="0" y="0" width="{side}" height="{side}"/>'
        f'<rect class="need" x="1.5" y="{side - mark - 1.5}" width="{mark * 1.4:.1f}" height="{mark}"/>'
        f'<path class="dim" d="M0 {side + 2.5}H{side}M0 {side + 1.3}v2.4M{side} {side + 1.3}v2.4"/>'
        f'<text class="mm" x="{side / 2}" y="{side + 6.3}" text-anchor="middle">{side} mm</text>'
        f'<path class="dim" d="M-2 {side - mark - 1.5}V{side - 1.5}M-3 {side - mark - 1.5}h2M-3 {side - 1.5}h2"/>'
        f'<text class="mm" x="-3.6" y="{side - mark / 2 - 0.5}" text-anchor="end">{mark} mm</text>'
    ]
    for i, (key, name) in enumerate(short.items()):
        y = 5.2 * i + 3
        out.append(f'<text class="key" x="34" y="{y:.1f}">{key}</text>')
        out.append(f'<text class="item" x="41" y="{y:.1f}">{name}</text>')
    return "".join(out) + "</svg>"


def route(model: dc.Model) -> str:
    """Three standards in full: no notified body is needed. One of them in part: it is."""
    text = model.docs["notified-body-dossier"].text
    m = re.search(r"\*\*No, if\*\* (.+?) are applied in full", text)
    names = re.findall(r"EN [\d-]+(?: \d+)?(?:-\d)?", m.group(1)) if m else []
    if len(names) != 3:
        raise dc.NavigationError("notified-body-dossier: the three standards are not in section 1")
    subject = ("radio", "network", "personal data")
    out = [
        '<svg class="plate route" viewBox="0 0 680 190" role="img" aria-label="Three gates in a row: '
        f"{', '.join(names)}. All applied in full: self-assessment is allowed. One applied in part: a "
        'notified body is mandatory for that article.">'
        '<path class="run" d="M10 66H520"/><path class="run head" d="M508 58l12 8-12 8"/>'
    ]
    for i, (name, what) in enumerate(zip(names, subject, strict=True)):
        x = 70 + i * 150
        out.append(
            f'<path class="gate" d="M{x} 34v64M{x + 86} 34v64M{x - 5} 34h96"/>'
            f'<text class="what" x="{x + 43}" y="24" text-anchor="middle">{name}</text>'
            f'<text class="when" x="{x + 43}" y="54" text-anchor="middle">{what}</text>'
            f'<path class="drop" d="M{x + 43} 66V146"/>'
        )
    out.append(
        '<path class="drop" d="M113 146H520"/><path class="drop head" d="M508 138l12 8-12 8"/>'
    )
    out.append(
        '<text class="what" x="530" y="63">Self-assessment</text>'
        '<text class="when" x="530" y="79">allowed (Module A)</text>'
        '<text class="what" x="530" y="143">Notified body</text>'
        '<text class="when" x="530" y="159">mandatory for that article</text>'
        '<text class="when" x="60" y="176">dashed: the standard is applied in part, or cannot be kept</text>'
    )
    return "".join(out) + "</svg>"


def stack(model: dc.Model, url: Callable[[str], str]) -> str:
    """The file as a pile of paper. The height of a section follows the number of its words."""
    docs = list(model.docs.values())
    per_mm = 90.0  # words in one unit of height
    left, width, skew = 30.0, 190.0, 34.0
    y = 44.0
    out: list[str] = []
    for n, s in enumerate(model.nav["sections"]):
        inside = [d for d in docs if d.section == s["nr"]]
        words = sum(d.words for d in inside)
        high = max(words / per_mm, 7.0)
        shift = (n * 37 % 9) - 4  # laid by hand, but always the same way
        x = left + shift
        note = "no document yet" if not inside else _count(len(inside), "document", "documents")
        paper = [
            f'<path class="sheet" d="M{x} {y:.1f}h{width}v{high:.1f}h{-width}z"/>',
            f'<path class="sheet side" d="M{x + width} {y:.1f}l{skew} -16v{high:.1f}l{-skew} 16z"/>',
        ]
        if inside:
            lines = int(high // 3)
            for i in range(1, lines + 1):
                inset = (i * 7 + n * 3) % 5
                ly = y + i * high / (lines + 1)
                paper.append(
                    f'<path class="page" d="M{x + inset} {ly:.1f}H{x + width}l{skew} -16"/>'
                )
        if n == 0:
            top = f"M{x} {y:.1f}l{skew} -16h{width}l{-skew} 16z"
            paper.insert(0, f'<path class="sheet top" d="{top}"/>')
        mid = max(y + high / 2, 0)
        out.append(f'<g class="{"" if inside else "empty"}">' + "".join(paper) + "</g>")
        out.append(f"@{n}|{mid - 8:.1f}|{s['nr']}|{s['title']}|{note}")
        y += high + 2.5
    # labels: spread so that they never touch
    rows = [r[1:].split("|") for r in out if r.startswith("@")]
    want = [float(r[1]) for r in rows]
    step = 25.0
    places: list[float] = []
    for w in want:
        places.append(max(w, places[-1] + step if places else 14.0))
    if places[-1] > y - 8:
        places[-1] = y - 8
        for i in range(len(places) - 2, -1, -1):
            places[i] = min(places[i], places[i + 1] - step)
    names = []
    for (_, middle, nr, title, note), ly in zip(rows, places, strict=True):
        names.append(
            f'<a href="{esc(url(nr))}"><rect class="hit" x="272" y="{ly - 12:.1f}" width="370" height="24"/>'
            f'<path class="lead" d="M{left + width + skew + 6} {float(middle):.1f}L276 {ly:.1f}h8"/>'
            f'<text class="nr" x="290" y="{ly + 5:.1f}">{nr}</text>'
            f'<text class="name" x="318" y="{ly + 5:.1f}">{esc(title)}</text>'
            f'<text class="tally" x="640" y="{ly + 5:.1f}" text-anchor="end">{note}</text></a>'
        )
    body = "".join(p for p in out if not p.startswith("@"))
    empty = [s["nr"] for s in model.nav["sections"] if not any(d.section == s["nr"] for d in docs)]
    gap = f" Without a document: {', '.join(empty)}." if empty else ""
    return (
        f'<svg class="plate stack" viewBox="0 {min(places[0] - 16, 20):.0f} 646 {y + 12:.0f}" role="group" '
        f'aria-label="The {len(rows)} sections of the file as a pile of paper. Each section is as thick as '
        f'its text is long.{gap}">{body}{"".join(names)}</svg>'
    )


# ---- who can reach what, and what guards it -----------------------------------------------------


def reach(model: dc.Model, href: Callable[[str], str]) -> str:
    """Each threat in the column of the farthest place from which it works, by class of today."""
    s = model.security
    wide, left, gap = 94.0, 62.0, 14.0
    levels = ("High", "Medium", "Low")
    cell: dict[tuple[str, str], list[dc.Threat]] = {}
    for t in sorted(s.threats.values(), key=lambda t: -t.initial[0] * t.initial[1]):
        cell.setdefault((s.reach(t), t.level), []).append(t)
    shown = [v for v in levels if any(k[1] == v for k in cell)]
    x = {p: left + i * wide + (gap if p == dc.REACH[-1] else 0) for i, p in enumerate(dc.REACH)}
    out, y = [], 46.0
    for v in shown:
        lines = max(-(-len(cell.get((p, v), [])) // 3) for p in dc.REACH)
        high = lines * 28 + 14
        out.append(f'<text class="axisname" x="0" y="{y + high / 2 + 4}">{v}</text>')
        for p in dc.REACH:
            out.append(
                f'<rect class="zone {v.lower()}" x="{x[p]}" y="{y}" width="{wide}" height="{high}"/>'
            )
            for i, t in enumerate(cell.get((p, v), [])):
                cx, cy = x[p] + 19 + (i % 3) * 28, y + 21 + (i // 3) * 28
                out.append(
                    f'<a href="{esc(href(t.hid))}"><title>{t.hid} {esc(dc.plain(t.text))}</title>'
                    f'<circle class="now" cx="{cx}" cy="{cy}" r="12"/><text class="on" x="{cx}" '
                    f'y="{cy + 4}" text-anchor="middle">{int(t.hid[2:])}</text></a>'
                )
        y += high
    for p in dc.REACH:
        out.append(
            f'<text class="head" x="{x[p] + wide / 2}" y="36" text-anchor="middle">{p}</text>'
        )
    end = x[dc.REACH[-2]] + wide
    out.append(
        f'<path class="rule" d="M{left} 14H{end}M{end - 7} 10l7 4l-7 4"/>'
        f'<text class="note" x="{left}" y="8">far from the unit</text>'
        f'<text class="note" x="{end}" y="8" text-anchor="end">near</text>'
    )
    count = len(s.threats)
    return (
        f'<svg class="plate reach" viewBox="0 -4 {x[dc.REACH[-1]] + wide + 2:.0f} {y + 8:.0f}" '
        f'role="group" aria-label="{count} threats in columns, by the place where the attacker must '
        f'be, and in rows, by the class of today">{"".join(out)}{HATCH}</svg>'
    )


GUARD = {"Approved": "firm", "Draft": "draft", "Open": "open"}


def guards(model: dc.Model, href: Callable[[str], str]) -> str:
    """Which mechanism protects which asset; the mark shows the state of the design."""
    s = model.security
    left, top, step = 290.0, 204.0, 20.0
    end, low = left + step * len(s.assets), top + step * len(s.mechanisms)
    col = {a: left + (i + 0.5) * step for i, a in enumerate(s.assets)}
    out = []
    for i, m in enumerate(s.mechanisms.values()):
        y = top + (i + 0.5) * step
        if m.state not in GUARD:
            raise dc.NavigationError(f"{m.mid}: unknown state {m.state!r}")
        out.append(f'<path class="hair" d="M0 {y + step / 2}H{end}"/>')
        out.append(
            f'<a href="{esc(href(m.mid))}"><text class="key" x="0" y="{y + 4}">{m.mid}</text>'
            f'<text class="item" x="38" y="{y + 4}">{esc(m.text)}</text></a>'
        )
        for a in m.assets:
            out.append(
                f'<circle class="{GUARD[m.state]}" cx="{col[a]}" cy="{y}" r="5.4">'
                f"<title>{esc(m.text)}: {esc(s.assets[a].short)}</title></circle>"
            )
    for a, x in col.items():
        out.append(f'<path class="hair" d="M{x} {top}V{low}"/>')
        out.append(
            f'<a href="{esc(href(a))}"><text class="item" transform="translate({x + 3} {top - 7}) '
            f'rotate(-58)">{esc(s.assets[a].short)}</text></a>'
        )
    x = 0.0
    for state, cls in GUARD.items():
        n = sum(m.state == state for m in s.mechanisms.values())
        out.append(
            f'<circle class="{cls}" cx="{x + 6}" cy="{low + 22}" r="5.4"/>'
            f'<text class="note" x="{x + 18}" y="{low + 26}">{state}: {n}</text>'
        )
        x += 110
    return (
        f'<svg class="plate guards" viewBox="0 0 {end + 112:.0f} {low + 34:.0f}" role="group" '
        f'aria-label="{len(s.mechanisms)} mechanisms in rows and {len(s.assets)} assets in columns. '
        f'A mark shows that the mechanism protects the asset.">{"".join(out)}</svg>'
    )


def barriers(model: dc.Model, href: Callable[[str], str]) -> str:
    """What each safeguard is made of; a hatched row has nothing left when the firmware fails."""
    left, top, step, wide = 300.0, 44.0, 24.0, 86.0
    end = left + wide * len(tab.KINDS)
    low = top + step * len(model.hazards)
    weak = tab.bare_hazards(model.lines, model.hazards)
    out = [HATCH]
    for i, kind in enumerate(tab.KINDS):
        x = left + wide * i
        out.append(f'<text class="head" x="{x + 6}" y="{top - 12}">{kind}</text>')
        out.append(f'<path class="hair" d="M{x} {top - 28}V{low}"/>')
    for i, h in enumerate(model.hazards.values()):
        y = top + step * i
        if h.hid in weak:
            out.append(f'<rect class="weak" x="0" y="{y}" width="{end}" height="{step}"/>')
        name = re.split(r"[;:(]| from | by ", dc.plain(h.text))[0].strip()
        name = name if len(name) <= 38 else name[:38].rsplit(" ", 1)[0] + " ..."
        out.append(f'<path class="hair" d="M0 {y + step}H{end}"/>')
        out.append(
            f'<a href="{esc(href(h.hid))}"><text class="key" x="4" y="{y + 16}">{h.hid}</text>'
            f'<text class="item" x="42" y="{y + 16}">{esc(name)}</text></a>'
        )
        for k, kind in enumerate(tab.KINDS):
            here = [
                g
                for g in model.lines["G"].values()
                if g.cells["Kind"] == kind and h.hid in g.ids("H", "Works against")
            ]
            for n, g in enumerate(here):
                out.append(
                    f'<a href="{esc(href(g.lid))}"><circle class="{GUARD[g.cells["State"]]}" '
                    f'cx="{left + wide * k + 13 + 16 * n}" cy="{y + step / 2}" r="5.4">'
                    f"<title>{g.lid} {esc(g.cells['Safeguard'])}</title></circle></a>"
                )
    x = 0.0
    for state, cls in GUARD.items():
        out.append(
            f'<circle class="{cls}" cx="{x + 10}" cy="{low + 22}" r="5.4"/>'
            f'<text class="note" x="{x + 22}" y="{low + 26}">{state}</text>'
        )
        x += 90
    out.append(f'<rect class="weak" x="{x + 4}" y="{low + 14}" width="26" height="16"/>')
    out.append(
        f'<text class="note" x="{x + 38}" y="{low + 26}">nothing is left when the firmware fails</text>'
    )
    return (
        f'<svg class="plate barriers guards" viewBox="0 0 {end + 4:.0f} {low + 38:.0f}" role="group" '
        f'aria-label="{len(model.hazards)} hazards in rows and what holds them back in columns. '
        f'{len(weak)} hazards have only firmware and words: {", ".join(weak)}.">{"".join(out)}</svg>'
    )


def _number(text: str) -> float:
    found = re.search(r"-?\d+(?:\.\d+)?", text)
    if not found:
        raise dc.NavigationError(f"no number in {text!r}")
    return float(found[0])


def power(model: dc.Model) -> str:
    """Conducted power and antenna gain in a row, against the limit."""
    rows = dc.table(model.docs[tab.RADIO_DOC], "3")[1]
    limit = _number(rows[0][4])
    left, top, step, scale = 250.0, 34.0, 30.0, 17.0
    end = 716.0  # the sums stand in one column, clear of the limit line
    low = top + step * len(rows) + 4
    out = [HATCH]
    over = 0
    for i, r in enumerate(rows):
        fed, gain, sent = (_number(c) for c in r[1:4])
        if abs(fed + gain - sent) > 0.011:
            raise dc.NavigationError(f"{r[0]}: {fed} + {gain} is not {sent}")
        over += sent > limit
        y = top + step * i
        pick = " pick" if r[0].startswith("**") else ""
        out.append(
            f'<text class="case{pick}" x="{left - 12}" y="{y + 14}" text-anchor="end">'
            f"{esc(dc.plain(r[0]))}</text>"
            f'<rect class="range" x="{left}" y="{y + 1}" width="{fed * scale:.1f}" height="17"/>'
            f'<rect class="gain" x="{left + fed * scale:.1f}" y="{y + 1}" '
            f'width="{gain * scale:.1f}" height="17"/>'
            f'<text class="ends" x="{end}" y="{y + 14}" text-anchor="end">{sent:.2f}</text>'
        )
    x = left + limit * scale
    out.append(f'<path class="limitline" d="M{x} 20V{low}"/>')
    out.append(
        f'<text class="limitname" x="{x - 6}" y="20" text-anchor="end">limit {limit:g} dBm EIRP</text>'
    )
    out.append(
        f'<rect class="range" x="{left}" y="{low + 14}" width="22" height="12"/>'
        f'<text class="tick" x="{left + 29}" y="{low + 25}">from the module, dBm</text>'
        f'<rect class="gain" x="{left + 190}" y="{low + 14}" width="22" height="12"/>'
        f'<text class="tick" x="{left + 219}" y="{low + 25}">antenna gain, dBi</text>'
    )
    return (
        f'<svg class="plate power" viewBox="0 0 720 {low + 34:.0f}" role="img" aria-label="'
        f"Radiated power for {len(rows)} settings, against the limit of {limit:g} dBm. "
        f'{over} of them are above it.">{"".join(out)}</svg>'
    )


def noise(model: dc.Model) -> str:
    """The two limits for the noise of the housing, as a field at 10 m, over the frequency."""
    rows = dc.table(model.docs[tab.EMC_DOC], "4")[1]
    left, right, top, low = 64.0, 700.0, 30.0, 210.0
    y0, y1 = 25.0, 40.0

    def x(f: float) -> float:
        return left + math.log(f / 30) / math.log(1000 / 30) * (right - left)

    def y(v: float) -> float:
        return low - (v - y0) / (y1 - y0) * (low - top)

    bands = [(_pair(r[0].replace(" MHz", "")), _number(r[1]), _number(r[2])) for r in rows]
    out = [HATCH]
    for (a, b), radio, home in bands:
        if home > radio:
            out.append(
                f'<rect class="limit" x="{x(a):.1f}" y="{y(home):.1f}" width="{x(b) - x(a):.1f}" '
                f'height="{y(radio) - y(home):.1f}"/>'
            )
            out.append(
                f'<text class="note" x="{(x(a) + x(b)) / 2:.1f}" y="{(y(home) + y(radio)) / 2 + 4:.1f}" '
                f'text-anchor="middle">passes the home limit, fails the radio limit</text>'
            )
    lines = {"radio": [(s, r) for s, r, _ in bands], "home": [(s, h) for s, _, h in bands]}
    for cls, steps in lines.items():
        shift = 2.0 if cls == "radio" else -2.0  # equal values stay visible side by side
        path = "L".join(
            f"{x(a):.1f} {y(v) + shift:.1f}L{x(b):.1f} {y(v) + shift:.1f}" for (a, b), v in steps
        )
        out.append(f'<path class="{cls}" d="M{path}"/>')
    out.append(
        f'<text class="limitname" x="{x(33):.1f}" y="{y(bands[0][1]) + 20:.1f}">radio standard, receive mode</text>'
        f'<text class="limitname" x="{x(33):.1f}" y="{y(bands[0][2]) - 11:.1f}">class B, the usual limit for a home</text>'
    )
    out.append(f'<path class="rule" d="M{left} {top}V{low}H{right}"/>')
    for v in (25, 30, 35, 40):
        out.append(
            f'<path class="rule" d="M{left - 5} {y(v):.1f}H{left}"/>'
            f'<text class="tick" x="{left - 9}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>'
        )
    for f in (30, 100, 230, 500, 1000):
        out.append(
            f'<path class="rule" d="M{x(f):.1f} {low}v6"/>'
            f'<text class="tick" x="{x(f):.1f}" y="{low + 20}" text-anchor="middle">{f}</text>'
        )
    out.append('<text class="tick" x="0" y="14">dBuV/m at 10 m</text>')
    out.append(f'<text class="tick" x="{right}" y="{low + 38}" text-anchor="end">MHz</text>')
    return (
        f'<svg class="plate noise" viewBox="0 0 724 {low + 44:.0f}" role="img" aria-label="'
        "Two limits for the noise of the housing. Above 230 MHz the radio standard is stricter "
        f'than class B.">{"".join(out)}</svg>'
    )


def standby(model: dc.Model) -> str:
    """Power with the ring off, against the two limits of the standby regulation, in milliwatts."""
    doc = model.docs["energy-assessment"]
    bars: list[Bar] = []
    for r in dc.table(doc, "2")[1]:
        best, worst = (re.search(r"([\d.]+) W\b", dc.plain(c)) for c in r[1:3])
        if best and worst:
            name = dc.plain(r[0]).replace("Total at 5 V", "at the 5 V input")
            name = name[0].lower() + name[1:]
            bars.append((name, float(best[1]) * 1000, float(worst[1]) * 1000))
    limits = {
        r[2]: _number(r[3]) * 1000
        for r in dc.table(doc, "1")[1]
        if r[2] in ("Networked standby", "Off mode")
    }
    names = [
        ("without network", limits["Off mode"], limits["Off mode"]),
        ("with network", limits["Networked standby"], limits["Networked standby"]),
    ]
    label = "Calculated power with the ring off, against the standby limits of 0.5 and 2 watt."
    return ruler(bars, names, (0, 2400, 100), "mW", label)


def figure(name: str, model: dc.Model, href: Callable[[str], str]) -> str:
    """One figure of navigation.yaml by its name."""
    linked = {"risk-matrix": risk_matrix, "reach": reach, "guards": guards, "barriers": barriers}
    if name in linked:
        return linked[name](model, href)
    draw: dict[str, Callable[[dc.Model], str]] = {
        "temperature": temperature,
        "light": light,
        "route": route,
        "reporting": reporting,
        "label": label_figure,
        "power": power,
        "noise": noise,
        "standby": standby,
    }
    return draw[name](model)


CAPTIONS = {
    "reach": "The threats by number: how near must an attacker be? A threat with more than one way "
    "in stands at the farthest. Source: sections 5 and 6.",
    "guards": "What protects what. No mechanism has passed a test; the marks show only the state of "
    "the design. Source: section 1.",
    "barriers": "Each mark is a safeguard, in the column of what it is made of. No safeguard has passed "
    "a test. Source: section 3.",
    "power": "Power that leaves the unit for each setting of the radio. Bold: the proposal. Nothing was "
    "measured on Lumnal. Source: radio assessment, section 3.",
    "noise": "Both limits as a field strength, by the free-space formula. The laboratory must confirm "
    "the comparison. Source: EMC assessment, section 4.",
    "standby": "Power with the ring off, best to worst case, calculated and not measured. Source: "
    "energy assessment, section 2.",
    "risk-matrix": "Severity and likelihood of each hazard, by hazard number. Source: section 3.",
    "temperature": "Surface temperature for each current, by hand calculation and not measured. "
    "Source: risk assessment, section 4.1.",
    "light": "Light output for each current limit, from the typical LED to the brightest. "
    "Source: risk assessment, section 4.3.",
    "route": "When a notified body is mandatory. Source: route and dossier, section 1.",
    "reporting": "Reports for an exploited flaw, on an example Friday. Source: vulnerability "
    "handling, section 3a.",
    "label": "The label area, real size when printed at 100 %. The filled box is the smallest CE "
    "marking. Source: labelling list, section 1.",
}
