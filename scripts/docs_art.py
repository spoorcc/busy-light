#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Graphics of the documentation site (plan 28): logo, ring illustration and board maps.

Every position comes from the board file, every board picture is the 3D render that the repository
already keeps (docs/verification/reports/images). Nothing is drawn by hand. Colours: docs/design.md.
"""

from __future__ import annotations

import functools
import html
import math
import re
import shutil
import textwrap
from dataclasses import dataclass
from pathlib import Path

import docs_circuits as dc
import docs_dark

BOARD = dc.ROOT / "hw" / "kicad" / "board" / "lumnal.kicad_pcb"
RENDERS = dc.ROOT / "docs" / "verification" / "reports" / "images"
ART = dc.ROOT / "docs" / "site" / "_art"  # generated, served as static files

# the renders are 1400 px square, seen straight from above; the board centre is at (40, 40) mm
CENTRE_MM = (40.0, 40.0)
CENTRE_PX = (699.5, 699.0)
PX_PER_MM = 22.85

RING = [f"D{i}" for i in range(1, 33)]
CENTRE_LEDS = [f"D{i}" for i in range(33, 37)]
CENTRE_COLOUR = "#F2C14E"
RAMP = ("#C52525", "#E55E02", "#E57513", "#E6A01C", "#E6D09E", "#308C89", "#1E4E5A")

BLOCKS = {  # key: title, question
    "usb-input": ("USB input", "How does 5 V get in, and what limits the current?"),
    "supply-detection": ("Supply detection", "How much may the board draw from this source?"),
    "power": ("Power", "Where does 3.3 V come from?"),
    "processor": ("Processor", "What runs the product, and how does it start?"),
    "button": ("Button", "How does a press reach the processor?"),
    "led-data": ("LED data", "How does a 3.3 V signal drive 5 V LEDs?"),
    "led-ring": ("LED ring", "How do 36 LEDs share one data line?"),
    "test-and-assembly": ("Test and assembly", "How can the board be measured?"),
}

# large parts whose outline is not centred on the footprint origin: centre and radii in pixels
LARGE = {"U9": (239, 699, 200, 165), "J1": (1292, 699, 108, 118), "SW1": (699, 699, 62, 62)}

Position = tuple[float, float, str]


def positions(board: Path = BOARD) -> dict[str, Position]:
    """Reference -> x, y in mm and copper layer, from the footprints of the board file."""
    tree = dc.parse_sexp(board.read_text(encoding="utf-8"))[0]
    assert isinstance(tree, list)
    found: dict[str, Position] = {}
    for footprint in dc._children(tree, "footprint"):
        at = dc._children(footprint, "at")[0]
        for prop in dc._children(footprint, "property"):
            if prop[1] == "Reference" and isinstance(prop[2], str):
                found[prop[2]] = (
                    float(str(at[1])),
                    float(str(at[2])),
                    dc._atom(footprint, "layer"),
                )
    return found


def _courtyard_corners(footprint: dc.Sexp) -> list[tuple[float, float]]:
    """The corners of the courtyard lines of a footprint, in its own coordinates."""
    corners: list[tuple[float, float]] = []
    for item in footprint:
        if not isinstance(item, list) or not item or item[0] not in ("fp_rect", "fp_line"):
            continue
        if not str(dc._atom(item, "layer")).endswith("CrtYd"):
            continue
        start, end = dc._children(item, "start")[0], dc._children(item, "end")[0]
        sx, sy = float(str(start[1])), float(str(start[2]))
        ex, ey = float(str(end[1])), float(str(end[2]))
        if item[0] == "fp_rect":
            corners += [(sx, sy), (ex, sy), (ex, ey), (sx, ey)]
        else:
            corners += [(sx, sy), (ex, ey)]
    return corners


@functools.cache
def outlines(board: Path = BOARD) -> dict[str, list[tuple[float, float]]]:
    """Per reference: the outline of the part in picture units, the convex hull of its pads.

    A footprint without pads is outlined by its courtyard.
    """
    tree = dc.parse_sexp(board.read_text(encoding="utf-8"))[0]
    assert isinstance(tree, list)
    shapes: dict[str, list[tuple[float, float]]] = {}
    for footprint in dc._children(tree, "footprint"):
        ref = str(next(p[2] for p in dc._children(footprint, "property") if p[1] == "Reference"))
        at = dc._children(footprint, "at")[0]
        ax, ay = float(str(at[1])), float(str(at[2]))
        turn = math.radians(float(str(at[3]))) if len(at) > ANGLE_FIELD else 0.0
        layer = dc._atom(footprint, "layer")
        local: list[tuple[float, float]] = []
        for pad in dc._children(footprint, "pad"):
            px, py = (float(str(v)) for v in dc._children(pad, "at")[0][1:3])
            w, h = (float(str(v)) for v in dc._children(pad, "size")[0][1:3])
            local += [(px + sx * w / 2, py + sy * h / 2) for sx in (-1, 1) for sy in (-1, 1)]
        if not local:
            local = _courtyard_corners(footprint)
        cos, sin = math.cos(turn), math.sin(turn)
        world = [pixel((ax + x * cos + y * sin, ay - x * sin + y * cos, layer)) for x, y in local]
        shapes[ref] = _hull(world)
    return shapes


MIN_POLYGON = 3  # a hull needs three corners
PAIR = 2  # the hull keeps the last two corners while it turns


def _hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set(points))
    if len(pts) < MIN_POLYGON:
        return pts

    def turn(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p_ in pts:
        while len(lower) >= PAIR and turn(lower[-2], lower[-1], p_) <= 0:
            lower.pop()
        lower.append(p_)
    upper: list[tuple[float, float]] = []
    for p_ in reversed(pts):
        while len(upper) >= PAIR and turn(upper[-2], upper[-1], p_) <= 0:
            upper.pop()
        upper.append(p_)
    return lower[:-1] + upper[:-1]


def pixel(position: Position) -> tuple[float, float]:
    """The place of a part on the render of its side. The bottom render is mirrored."""
    x, y, layer = position
    dx = (x - CENTRE_MM[0]) * PX_PER_MM
    if layer == "B.Cu":
        dx = -dx
    return round(CENTRE_PX[0] + dx, 1), round(CENTRE_PX[1] + (y - CENTRE_MM[1]) * PX_PER_MM, 1)


def _board_image(base: str, name: str) -> str:
    """The render, cut to the board outline and its connector (the render has a light surround)."""
    x = CENTRE_PX[0] if name == "top" else 1400 - CENTRE_PX[0]
    connector = 1300.0 if name == "top" else 8.0
    image = f'href="{base}board-{name}.png" width="1400" height="1400" clip-path="url(#c-{name})"'
    return (
        f'<clipPath id="c-{name}"><circle cx="{x}" cy="{CENTRE_PX[1]}" r="669"/>'
        f'<rect x="{connector}" y="598" width="90" height="202" rx="8"/></clipPath>\n'
        f"<image {image}/>\n"
    )


def _extent(ref: str, position: Position) -> tuple[float, float, float, float]:
    """Centre and radii (x, y) of the mark of one part, in picture units."""
    if ref in LARGE:
        return LARGE[ref]
    at_x, at_y = pixel(position)
    radius = 44 if ref.startswith(("D", "U")) else 30
    return at_x, at_y, radius, radius


def _lit(ref: str, position: Position) -> str:
    """The cut-out in the dim layer of a lit part: its outline, grown a little for a clean edge."""
    shape = outlines().get(ref)
    if not shape:
        return _hole(ref, position, 'fill="black"')
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in shape)
    return (
        f'<polygon points="{points}" fill="black" stroke="black" stroke-width="10" '
        'stroke-linejoin="round"/>'
    )


def _hole(ref: str, position: Position, attributes: str) -> str:
    x, y, rx, ry = _extent(ref, position)
    if ref in LARGE:
        return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" {attributes}/>'
    return f'<circle cx="{x}" cy="{y}" r="{rx}" {attributes}/>'


LABEL_SIZE = (
    40  # font size of a part's text block, in picture units (the board picture is 1400 wide)
)
ROW = 56  # the smallest distance between two text blocks in one column
SPREAD = 240  # the largest distance between two text blocks when a column has few of them
COLUMN_SPAN = 1100  # a column with few text blocks spreads over this height
CHAR_WIDTH = 0.66  # width of one character of the label font, in font sizes
COLUMN = 10  # the leader lines start this far outside the board
TEXT_GAP = 14  # from a text block to the end of its leader line
ELBOW = 60  # a leader line runs straight out this far from the board before it turns to its part
PICTURE = 1400.0  # the board picture is square
FRAME_PAD = 200  # the picture keeps this much room round its parts, for the net names
FRAME_MIN = 760  # the picture is at least this big, in picture units
TRACE_MIN = 6.0  # the thinnest highlighted trace, in picture units (a 0.2 mm track is 4.6 units)

# the stored schematic is one sheet cut in four (hw/kicad/gen/render_board_readme_images.sh)
SHEETS = {
    1: "USB-C power input and supply supervisor",
    2: "Power rails",
    3: "ESP32-C3 module, button and LED buffer",
    4: "LED ring, chain positions 19 to 36",
}
SHEET_FILES = {
    1: "input",
    2: "power",
    3: "module",
    4: "leds",
}  # the file names of the stored renders
SHEET_OF_BLOCK = {  # the sheets that show the parts of each block, checked against the four renders
    "usb-input": [1],
    "supply-detection": [1],
    "power": [2],
    "processor": [3],
    "button": [3],
    "led-data": [3],
    "led-ring": [4],
    "test-and-assembly": [2, 3],
}


def block_side(refs: list[str], found: dict[str, Position]) -> str:
    bottom = sum(found[r][2] == "B.Cu" for r in refs)
    return "B.Cu" if bottom * 2 > len(refs) else "F.Cu"


def _is_rail(net: str) -> bool:
    """Supply and ground nets run through every block; lighting them would mark the whole board."""
    return net in {"GND", "VDD_U1"} or net.startswith(("+", "VBUS"))


def block_nets(refs: list[str], net: dc.Netlist) -> set[str]:
    """The signal nets that touch a part of the block."""
    wanted = set(refs)
    return {
        name
        for name, nodes in net.nets.items()
        if not _is_rail(name) and any(node.ref in wanted for node in nodes)
    }


Segment = tuple[
    str, str, tuple[float, float], tuple[float, float], float
]  # layer, net, start, end, width
Via = tuple[str, tuple[float, float], str]  # net, position, layer
Tracks = tuple[list[Segment], list[Via]]  # track segments and vias


@dataclass(frozen=True)
class Picture:
    """What a block picture needs beyond the board positions: part values, nets and tracks."""

    values: dict[str, str]
    net: dc.Netlist
    tracks: Tracks


def board_tracks(board: Path = BOARD) -> Tracks:
    """The track segments and the vias of the board file."""
    tree = dc.parse_sexp(board.read_text(encoding="utf-8"))[0]
    assert isinstance(tree, list)
    segments: list[Segment] = []
    for seg in dc._children(tree, "segment"):
        (_, x1, y1), (_, x2, y2) = dc._children(seg, "start")[0], dc._children(seg, "end")[0]
        width = float(str(dc._children(seg, "width")[0][1]))
        segments.append(
            (
                dc._atom(seg, "layer"),
                dc._atom(seg, "net"),
                (float(str(x1)), float(str(y1))),
                (float(str(x2)), float(str(y2))),
                width,
            )
        )
    vias: list[Via] = []
    for via in dc._children(tree, "via"):
        at = dc._children(via, "at")[0]
        vias.append(
            (dc._atom(via, "net"), (float(str(at[1])), float(str(at[2]))), dc._atom(via, "layer"))
        )
    return segments, vias


TEXT_MARGIN = 60  # the first and last text block of a column keep this much room from the frame


def _rows(count: int, centre: float, span: float) -> list[float]:
    """Vertical places of the text blocks of one column, spread over a span centred on the frame."""
    if count == 1:
        return [centre]
    pitch = max(ROW, min(SPREAD, span / (count - 1)))
    return [centre + (n - (count - 1) / 2) * pitch for n in range(count)]


def _label(ref: str, values: dict[str, str]) -> str:
    """The text of a text block as it is drawn: the designator, then the value."""
    return f"{ref} · {values[ref]}" if values.get(ref) else ref


def _text(ref: str, value: str, x: float, y: float, anchor: str) -> str:
    detail = f'<tspan class="value"> · {html.escape(value)}</tspan>' if value else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central">'
        f"<tspan>{html.escape(ref)}</tspan>{detail}</text>"
    )


def net_name(name: str) -> str:
    """The name of a net on the picture. An unnamed net reads as the pin it joins: D17 DIN."""
    unnamed = re.match(r"Net-\((\w+)-([A-Za-z0-9]+)", name)
    return f"{unnamed[1]} {unnamed[2]}" if unnamed else name.removeprefix("/")


NET_TEXT = 30  # font size of a net name, in picture units
NET_OFFSET = 24  # a net name stands this far beside its track
NET_FRACTIONS = (
    0.5,
    0.3,
    0.7,
    0.15,
    0.85,
)  # the places along a track where a name may stand, in order
NET_GAP = 6  # names keep this much room between their boxes, in picture units
NET_TIERS = (
    1.0,
    2.2,
    3.4,
    4.8,
    6.2,
)  # how far a name may stand from its track, as multiples of its offset
Box = tuple[float, float, float, float]


def _box(x: float, y: float, name: str) -> Box:
    """The box a net name takes up, centred on its place."""
    half_w = CHAR_WIDTH * NET_TEXT * len(name) / 2 + NET_GAP
    half_h = NET_TEXT * 0.6 + NET_GAP
    return (x - half_w, y - half_h, x + half_w, y + half_h)


def _overlap(a: Box, b: Box) -> float:
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    return width * height if width > 0 and height > 0 else 0.0


def net_labels(nets: set[str], layer: str, found_tracks: Tracks) -> list[str]:
    """A name beside the longest track of each net on one copper layer.

    Each name takes the first place along its track that does not cover a name already placed.
    The longest tracks are placed first: they have the most room.
    """
    segments, _ = found_tracks
    longest = {}
    for name in sorted(nets):
        on_layer = [s for s in segments if s[0] == layer and s[1] == name]
        if on_layer:
            longest[name] = max(on_layer, key=lambda s: math.dist(s[2], s[3]))
    placed: list[Box] = []
    out = []
    for name in sorted(longest, key=lambda n: -math.dist(longest[n][2], longest[n][3])):
        _, _, start, end, _ = longest[name]
        (x1, y1), (x2, y2) = pixel((*start, layer)), pixel((*end, layer))
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length  # the normal of the track
        text = net_name(name)
        ux, uy = (x2 - x1) / length, (y2 - y1) / length  # along the track
        half_w = CHAR_WIDTH * NET_TEXT * len(text) / 2 + NET_GAP
        spots = [
            (px, py, px + dx * distance, py + dy * distance, tier)
            for tier in NET_TIERS
            for t in NET_FRACTIONS
            for px, py in [(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)]
            for dx, dy, base in (
                (nx, ny, NET_OFFSET),
                (-nx, -ny, NET_OFFSET),
                (ux, uy, half_w + NET_GAP),
                (-ux, -uy, half_w + NET_GAP),
            )
            for distance in [base * tier]
        ]
        px, py, x, y, tier = min(
            spots, key=lambda s: sum(_overlap(_box(s[2], s[3], text), p) for p in placed)
        )
        placed.append(_box(x, y, text))
        if tier > NET_TIERS[0]:  # a name far from its track gets a short leader
            out.append(f'<path class="net-lead" d="M{px:.1f} {py:.1f} L{x:.1f} {y:.1f}"/>')
        out.append(
            f'<text class="net" x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
            f'dominant-baseline="central">{html.escape(text)}</text>'
        )
    return out


def traces(nets: set[str], layer: str, found_tracks: Tracks) -> list[str]:
    """SVG lines for the tracks of the given nets on one copper layer, and their vias."""
    segments, vias = found_tracks
    out = []
    for seg_layer, name, start, end, width in segments:
        if seg_layer == layer and name in nets:
            (x1, y1), (x2, y2) = pixel((*start, layer)), pixel((*end, layer))
            stroke = max(width * PX_PER_MM, TRACE_MIN)
            out.append(
                f'<line class="trace" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                f'stroke-width="{stroke:.1f}"/>'
            )
    for name, place, _ in vias:
        if name in nets:
            x, y = pixel((*place, layer))
            out.append(f'<circle class="via" cx="{x}" cy="{y}" r="9"/>')
    return out


NUMBERED_FROM = 24  # a block with more parts than this numbers them; leader lines would cross
TAG_OFFSET = 62  # a number stands this far outside its part, in picture units


def _ring_order(position: Position) -> tuple[float, float]:
    """Parts in the order of a ring, from the top, clockwise; ties by distance from the centre."""
    x, y = pixel(position)
    angle = (math.atan2(y - CENTRE_PX[1], x - CENTRE_PX[0]) + math.pi / 2) % (2 * math.pi)
    return round(angle, 3), math.dist((x, y), CENTRE_PX)


def _numbered_key(block: Block, ref: str) -> tuple[int, float, float]:
    """Ring LEDs by designator: D1 to D16 (arc), D17 to D32 (arc), D33 to D36 (centre), unbroken.

    Other numbered parts (U, after the LEDs) follow clockwise from the top.
    """
    if re.fullmatch(r"D\d+", ref):
        return 0, float(ref[1:]), 0.0
    angle, distance = _ring_order(block.found[ref])
    return 1, angle, distance


def _numbered(block: Block, lit: list[str], frame: tuple[float, float, float]) -> str:
    """The board with each LED and active part marked by a number; the key names them.

    The other parts (capacitors, resistors) are listed under the key without a number. Net names
    are not drawn here: the lit traces show them, and names would cover the numbers.
    """
    cx, cy, size = frame
    arrows = any(part.startswith('<path class="flow"') for part in lit)
    order = sorted(block.shown, key=lambda r: _ring_order(block.found[r]))
    numbered = sorted(
        (r for r in order if r.startswith(("D", "U"))), key=lambda r: _numbered_key(block, r)
    )
    rest = [r for r in order if r not in numbered]
    marks: list[str] = []
    items: list[str] = []
    for number, ref in enumerate(numbered, start=1):
        px, py = pixel(block.found[ref])
        dx, dy = px - CENTRE_PX[0], py - CENTRE_PX[1]
        length = math.hypot(dx, dy) or 1.0
        mx, my = px + dx / length * TAG_OFFSET, py + dy / length * TAG_OFFSET
        marks.append(
            f'<text class="tag" x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" '
            f'dominant-baseline="central">{number}</text>'
        )
        items.append(f'<li value="{number}">{_entry(block, ref)}</li>')
    part_key = '<ol class="part-key">' + "".join(items) + "</ol>\n"
    if rest:
        part_key += (
            '<ul class="part-rest"><li class="lead-in">Not numbered:</li>'
            + "".join(f"<li>{_entry(block, ref)}</li>" for ref in rest)
            + "</ul>\n"
        )
    margin = TAG_OFFSET + 90
    x0, y0 = cx - size / 2 - margin, cy - size / 2 - margin
    side_len = size + 2 * margin
    return _picture(
        Figure(
            block.key,
            block.side,
            block.base,
            f"{x0:.0f} {y0:.0f} {side_len:.0f} {side_len:.0f}",
            (x0, y0, side_len, side_len),
            "".join(_lit(r, block.found[r]) for r in block.shown),
            [*lit, *marks],
            _caption(block.refs, block.shown, block.side, numbered=True, arrows=arrows),
            part_key,
        )
    )


def _entry(block: Block, ref: str) -> str:
    """One part in the key: its designator in bold, then its value."""
    detail = f" {html.escape(block.values[ref])}" if block.values.get(ref) else ""
    return f"<strong>{html.escape(ref)}</strong>{detail}"


def _frame(
    shown: list[str], nets: set[str], layer: str, found: dict[str, Position], tracks: Tracks
) -> tuple[float, float, float]:
    """The square picture of a block: the centre and the side, round its parts and their traces."""
    segments, _ = tracks
    points: list[tuple[float, float]] = []
    for ref in shown:
        shape = outlines().get(ref)
        if shape:
            points += shape
        else:
            x, y, rx, ry = _extent(ref, found[ref])
            points += [(x - rx, y - ry), (x + rx, y + ry)]
    for seg_layer, name, start, end, _ in segments:
        if seg_layer == layer and name in nets:
            points += [pixel((*start, layer)), pixel((*end, layer))]
    if not points:
        return CENTRE_PX[0], CENTRE_PX[1], PICTURE
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    side = max(max(xs) - min(xs), max(ys) - min(ys)) + 2 * FRAME_PAD
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(side, FRAME_MIN)


def _fan(ref: str, found: dict[str, Position], edge: float, centre: float) -> float:
    """The order of a column's leaders: the angle of each part seen from the column's middle.

    Leaders in this order fan out without crossing each other.
    """
    x, y = pixel(found[ref])
    return math.atan2(y - centre, abs(x - edge))


def _edge_point(ref: str, position: Position, toward: tuple[float, float]) -> tuple[float, float]:
    """The point of a part's outline nearest to a place, so a leader line ends on the part."""
    shape = outlines().get(ref)
    if not shape:
        return pixel(position)
    best = None
    for (ax, ay), (bx, by) in zip(shape, shape[1:] + shape[:1], strict=True):
        dx, dy = bx - ax, by - ay
        length = dx * dx + dy * dy or 1.0
        t = max(0.0, min(1.0, ((toward[0] - ax) * dx + (toward[1] - ay) * dy) / length))
        point = (ax + t * dx, ay + t * dy)
        if best is None or math.dist(point, toward) < math.dist(best, toward):
            best = point
    return best or pixel(position)


DRIVERS = frozenset({"output", "open_collector", "power_out"})  # a pin that sets a net
SINKS = frozenset({"input", "power_in"})  # a pin that reads a net
FLOW_MIN = 40  # a track shorter than this cannot carry an arrow, in picture units
FLOW_SIZE = 11  # the half-width of an arrow, in picture units


def _midpoint(segment: Segment, layer: str) -> tuple[float, float]:
    """The middle of a track segment, in picture units."""
    (x1, y1), (x2, y2) = pixel((*segment[2], layer)), pixel((*segment[3], layer))
    return (x1 + x2) / 2, (y1 + y2) / 2


def flow_marks(
    nets: set[str],
    layer: str,
    found: dict[str, Position],
    net: dc.Netlist,
    found_tracks: Tracks,
) -> list[str]:
    """An arrow per net with exactly one output and an input, on the track nearest the output.

    The arrow points away from the output. A bidirectional, passive or multi-driver net gets none.
    """
    segments, _ = found_tracks
    marks: list[str] = []
    for name in sorted(nets):
        nodes = net.nets[name]
        drivers = [n for n in nodes if n.pintype.removesuffix("+no_connect") in DRIVERS]
        if len(drivers) != 1 or not any(
            n.pintype.removesuffix("+no_connect") in SINKS for n in nodes
        ):
            continue
        driver = drivers[0]
        if found[driver.ref][2] != layer:
            continue
        at = pad_places(driver.ref, {driver.pin})[driver.pin]
        candidates = [
            seg
            for seg in segments
            if seg[0] == layer
            and seg[1] == name
            and math.dist(seg[2], seg[3]) * PX_PER_MM >= FLOW_MIN
        ]
        if not candidates:
            continue

        distances = [math.dist(_midpoint(c, layer), at) for c in candidates]
        seg = candidates[distances.index(min(distances))]
        (x1, y1), (x2, y2) = pixel((*seg[2], layer)), pixel((*seg[3], layer))
        length = math.hypot(x2 - x1, y2 - y1)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        if (mx - at[0]) * ux + (my - at[1]) * uy < 0:  # turn the arrow away from the output
            ux, uy = -ux, -uy
        tip = (mx + ux * FLOW_SIZE, my + uy * FLOW_SIZE)
        back = (mx - ux * FLOW_SIZE, my - uy * FLOW_SIZE)
        wing = (-uy * FLOW_SIZE * 0.8, ux * FLOW_SIZE * 0.8)
        left = (back[0] + wing[0], back[1] + wing[1])
        right = (back[0] - wing[0], back[1] - wing[1])
        marks.append(
            f'<path class="flow" d="M{left[0]:.1f} {left[1]:.1f} L{tip[0]:.1f} {tip[1]:.1f} '
            f'L{right[0]:.1f} {right[1]:.1f}"/>'
        )
    return marks


def spotlight(
    key: str, refs: list[str], found: dict[str, Position], base: str, picture: Picture | None = None
) -> str:
    """The board with the parts and the signal traces of one block lit; a text block per part.

    The picture is cropped to the block. The text blocks stand in two columns, left and right of
    the picture, and each leader line runs from its text block to the outline of its part, as in
    the pin figure. The figure opens enlarged (lab.js).
    """
    values = picture.values if picture else {}
    side = block_side(refs, found)
    shown = [r for r in refs if r in found and found[r][2] == side]
    layer = "B.Cu" if side == "B.Cu" else "F.Cu"
    nets: set[str] = set()
    lit_traces: list[str] = []
    lit_names: list[str] = []
    flows: list[str] = []
    if picture is not None:
        nets = block_nets(refs, picture.net)
        lit_traces = traces(nets, layer, picture.tracks)
        lit_names = net_labels(nets, layer, picture.tracks)
        flows = flow_marks(nets, layer, found, picture.net, picture.tracks)
    cx, cy, size = _frame(shown, nets, layer, found, picture.tracks if picture else ([], []))
    fx0, fx1 = cx - size / 2, cx + size / 2
    block = Block(key, refs, shown, side, base, found, values)
    if len(shown) > NUMBERED_FROM:
        return _numbered(block, [*lit_traces, *flows], (cx, cy, size))
    ordered = sorted(shown, key=lambda r: pixel(found[r])[0])
    columns = {"left": ordered[: len(ordered) // 2], "right": ordered[len(ordered) // 2 :]}
    widths = {
        side_name: max(
            (CHAR_WIDTH * LABEL_SIZE * len(_label(r, values)) for r in column), default=0.0
        )
        for side_name, column in columns.items()
    }
    body: list[str] = []
    places: list[float] = []
    for side_name, column in columns.items():
        left = side_name == "left"
        edge = fx0 - COLUMN if left else fx1 + COLUMN
        bend = edge + ELBOW if left else edge - ELBOW
        text_x = edge - TEXT_GAP if left else edge + TEXT_GAP
        anchor = "end" if left else "start"
        ordered_column = sorted(column, key=lambda r: _fan(r, found, edge, cy))
        rows = _rows(len(ordered_column), cy, size - 2 * TEXT_MARGIN)
        for row, ref in zip(rows, ordered_column, strict=True):
            places.append(row)
            tx, ty = _edge_point(ref, found[ref], (bend, row))
            body.append(
                f'<path class="lead" d="M{edge:.1f} {row:.1f} H{bend:.1f} L{tx:.1f} {ty:.1f}"/>'
            )
            body.append(_text(ref, values.get(ref, ""), text_x, row, anchor))
    top = min([cy - size / 2, *places]) - TEXT_MARGIN
    bottom = max([cy + size / 2, *places]) + TEXT_MARGIN
    height = bottom - top
    x0 = fx0 - (COLUMN + TEXT_GAP + widths["left"] + 24)
    x1 = fx1 + COLUMN + TEXT_GAP + widths["right"] + 24
    holes = "".join(_lit(r, found[r]) for r in shown)
    box = f"{x0:.0f} {top:.0f} {x1 - x0:.0f} {height:.0f}"
    return _picture(
        Figure(
            key,
            side,
            base,
            box,
            (x0, top, x1 - x0, height),
            holes,
            [*lit_traces, *lit_names, *flows, *body],
            _caption(refs, shown, side, arrows=bool(flows)),
        )
    )


def _caption(
    refs: list[str], shown: list[str], side: str, numbered: bool = False, arrows: bool = False
) -> str:
    where = "bottom" if side == "B.Cu" else "top"
    other = len(refs) - len(shown)
    note = f" {other} of them are on the other side." if other else ""
    order = " The numbers follow the ring; the key below names them." if numbered else ""
    if arrows:
        order += " An arrow on a net points from its output to its inputs."
    return (
        f"<figcaption><strong>Where it is.</strong> {len(shown)} parts and their signal traces "
        f"highlighted on the {where} side of the board.{note}{order} Power and ground traces are "
        "not highlighted.</figcaption>"
    )


@dataclass(frozen=True)
class Block:
    """One block on one board side: its parts and where they are."""

    key: str
    refs: list[str]
    shown: list[str]  # the parts on the side of the picture
    side: str
    base: str
    found: dict[str, Position]
    values: dict[str, str]


@dataclass(frozen=True)
class Figure:
    """What one block picture is drawn from, as SVG strings."""

    key: str
    side: str
    base: str
    box: str  # the viewBox
    mask: tuple[float, float, float, float]  # the area of the dim layer: x, y, width, height
    holes: str  # the cut-outs of the lit parts
    drawn: list[str]  # the traces, names, leaders and text blocks, bottom to top
    caption: str
    part_key: str = ""  # the key of numbered parts, if any


def _picture(fig: Figure) -> str:
    """The fenced raw HTML of one block picture: board, dim layer, drawing, key and schematic."""
    name = "bottom" if fig.side == "B.Cu" else "top"
    where = name
    title = html.escape(BLOCKS[fig.key][0])
    x, y, width, height = fig.mask
    return (
        "```{raw} html\n"
        '<figure class="where-figure zoomable">\n'
        f'<svg viewBox="{fig.box}" role="img" aria-label="Board {where} side with the parts '
        f'and the traces of {title} highlighted, each part marked">\n'
        f'<defs><mask id="m-{fig.key}"><rect x="{x:.0f}" y="{y:.0f}" width="{width:.0f}" '
        f'height="{height:.0f}" fill="white"/>{fig.holes}</mask></defs>\n'
        + _board_image(fig.base, name)
        + f'<circle class="dim" cx="699.5" cy="699" r="668" mask="url(#m-{fig.key})"/>\n'
        + "\n".join(fig.drawn)
        + "\n</svg>\n"
        + fig.part_key
        + fig.caption
        + "\n</figure>\n"
        + schematic(fig.key, fig.base)
        + "```\n"
    )


def schematic(key: str, base: str) -> str:
    """The stored sheets that show the parts of a block; each opens enlarged (lab.js)."""
    figures = []
    for number in SHEET_OF_BLOCK[key]:
        title = html.escape(SHEETS[number])
        figures.append(
            '<figure class="schematic-figure zoomable">\n'
            f'<img class="light-only" src="{base}schematic-{number}.png" loading="lazy" '
            f'alt="Schematic sheet part {number} of 4: {title}">\n'
            f'<img class="dark-only" src="{base}schematic-{number}-dark.png" loading="lazy" '
            f'alt="Schematic sheet part {number} of 4: {title} (dark colours)">\n'
            f"<figcaption><strong>Schematic.</strong> Sheet part {number} of 4: {title}."
            "</figcaption>\n</figure>\n"
        )
    return "".join(figures)


def board_map(
    blocks: dict[str, list[str]], found: dict[str, Position], base: str, pages: str
) -> str:
    """The clickable overview: pointing at a block lights its parts."""
    groups, links = [], []
    for key, refs in blocks.items():
        if block_side(refs, found) != "F.Cu":
            continue
        shown = [r for r in refs if found.get(r, (0, 0, ""))[2] == "F.Cu"]
        marks = "".join(_hole(r, found[r], 'class="mark"') for r in shown)
        groups.append(f'<g class="g" data-block="{key}">{marks}</g>')
    for key in blocks:
        title, question = BLOCKS[key]
        links.append(
            f'<a class="map-link" data-block="{key}" href="{pages}{key}.html">'
            f"<strong>{html.escape(title)}</strong><span>{html.escape(question)}</span></a>"
        )
    return (
        "```{raw} html\n"
        '<div class="board-map">\n'
        '<svg viewBox="0 0 1400 1400" role="img" aria-label="Top of the board">\n'
        + _board_image(base, "top")
        + "\n".join(groups)
        + '\n</svg>\n<nav class="map-links" aria-label="Circuit blocks">\n'
        + "\n".join(links)
        + "\n</nav>\n</div>\n```\n"
    )


def pad_places(ref: str, pins: set[str], board: Path = BOARD) -> dict[str, tuple[float, float]]:
    """Pin number -> place on the render of its side, from the pads of one footprint."""
    tree = dc.parse_sexp(board.read_text(encoding="utf-8"))[0]
    assert isinstance(tree, list)
    for footprint in dc._children(tree, "footprint"):
        if any(p[1] == "Reference" and p[2] == ref for p in dc._children(footprint, "property")):
            at = dc._children(footprint, "at")[0]
            turn = math.radians(float(str(at[3]))) if len(at) > ANGLE_FIELD else 0.0
            layer = dc._atom(footprint, "layer")
            found: dict[str, tuple[float, float]] = {}
            for pad in dc._children(footprint, "pad"):
                if pad[1] in pins:
                    place = dc._children(pad, "at")[0]
                    x, y = float(str(place[1])), float(str(place[2]))
                    found[str(pad[1])] = pixel(
                        (
                            float(str(at[1])) + x * math.cos(turn) + y * math.sin(turn),
                            float(str(at[2])) - x * math.sin(turn) + y * math.cos(turn),
                            layer,
                        )
                    )
            return found
    raise ValueError(f"{ref} is not on the board")


def short_purpose(purpose: str) -> str:
    """The schematic field without the words that every test point label would repeat."""
    text = re.sub(r"^(Second )?(GND )?[Tt]est point (on )?(the )?", r"\1\2", purpose)
    text = re.sub(r" \([^)]*\)", "", text)
    return text[:1].upper() + text[1:]


WRAP = 30  # characters of a test point text on one line
NO_WRAP = 100  # a pin text stays on one line
ANGLE_FIELD = 3  # (at x y angle)


def signal_name(net_name: str) -> str:
    """KiCad names an unnamed net after one of its pins; that is no signal name."""
    return "no signal name" if net_name.startswith("Net-") else net_name


@dataclass(frozen=True)
class Callout:
    """One label: the leader line, the dot on the part, and where and how the text stands."""

    path: str
    dot: tuple[float, float]
    text_x: float
    row: float
    title: str
    detail: str


def _callout(c: Callout, anchor: str, line_height: int, wrap: int) -> str:
    title, detail = html.escape(c.title), html.escape(c.detail)
    wrapped = "".join(
        f'<text class="detail" x="{c.text_x}" y="{c.row - 6 + line_height * n}" '
        f'text-anchor="{anchor}">{html.escape(part)}</text>'
        for n, part in enumerate(textwrap.wrap(c.detail, wrap), 1)
    )
    return (
        f'<g class="callout" tabindex="0"><title>{title}: {detail}</title>'
        f'<path d="{c.path}"/><circle cx="{c.dot[0]}" cy="{c.dot[1]}" r="7"/>'
        f'<text x="{c.text_x}" y="{c.row - 6}" text-anchor="{anchor}">{title}</text>{wrapped}</g>'
    )


def _figure(kind: str, box: str, label: str, body: str) -> str:
    return (
        "```{raw} html\n"
        f'<figure class="callouts {kind}">\n'
        f'<svg viewBox="{box}" role="group" aria-label="{html.escape(label)}">\n'
        f"{body}\n</svg>\n</figure>\n```\n"
    )


def testpoint_figure(net: dc.Netlist, found: dict[str, Position], base: str) -> str:
    """The bottom of the board with a label at every test point, in a column left and right."""
    rows = dc.testpoint_rows(net)
    places = {ref: pixel(found[ref]) for ref, _, _ in rows}
    middle = 1400 - CENTRE_PX[0]
    order = sorted(rows, key=lambda r: places[r[0]][0])
    half = len(order) // 2
    parts = [_board_image(base, "bottom")]
    for side, column in (("left", order[:half]), ("right", order[half:])):
        ordered = sorted(column, key=lambda r: places[r[0]][1])
        for index, (ref, name, purpose) in enumerate(ordered):
            row = 80 + index * 1180 / max(len(ordered) - 1, 1)
            x, y = places[ref]
            edge = -10 if side == "left" else 1410
            bend = edge + 60 if side == "left" else edge - 60
            label = Callout(
                f"M{edge} {row} H{bend} L{x} {y}",
                (x, y),
                edge - 14 if side == "left" else edge + 14,
                row,
                f"{ref} · {signal_name(name)}",
                short_purpose(purpose),
            )
            parts.append(_callout(label, "end" if side == "left" else "start", 44, WRAP))
    box = f"{middle - 1350} 0 2700 1400"
    return _figure("testpoints", box, "Test points on the bottom of the board", "\n".join(parts))


def pin_figure(net: dc.Netlist, ref: str, base: str, board: Path = BOARD) -> str:
    """The top of the board around the module, with a label at every connected pin."""
    rows = {row[0]: row for row in dc.pin_rows(net, ref)}
    places = pad_places(ref, set(rows), board)
    if set(places) != set(rows):
        raise ValueError(f"{ref}: pins {set(rows) - set(places)} have no pad on the board")
    top_y = min(y for _, y in places.values())
    low_y = max(y for _, y in places.values())
    right_x = max(x for x, _ in places.values())
    # pads of the upper edge, then of the inner edge, then of the lower edge: no line crosses
    upper = sorted((p for p in places if places[p][1] == top_y), key=lambda p: places[p][0])
    lower = sorted((p for p in places if places[p][1] == low_y), key=lambda p: -places[p][0])
    inner = sorted(
        (p for p in places if p not in upper and p not in lower), key=lambda p: places[p][1]
    )
    order = upper + inner + lower
    first, pitch, edge = 220.0, 76.0, 710.0
    window = f"40 {first - 70} 620 {(len(order) - 1) * pitch + 150}"
    x0, y0, width, height = window.split()
    parts = [
        f'<svg x="{x0}" y="{y0}" width="{width}" height="{height}" viewBox="{window}">\n'
        f"{_board_image(base, 'top')}</svg>"
    ]
    for index, pin in enumerate(order):
        x, y = places[pin]
        row = first + index * pitch
        if pin in inner:
            path = f"M{edge} {row} H{edge - 50} L{right_x + 40} {y} H{x}"
        else:
            path = f"M{edge} {row} H{x} V{y}"
        _, function, name, connected = rows[pin]
        signal = function.replace("_", " ")
        title = f"Pin {pin} · {signal}"
        detail = f"{signal_name(name)} → {connected}"
        label = Callout(path, (x, y), edge + 14, row, title, detail)
        parts.append(_callout(label, "start", 30, NO_WRAP))
    # wide enough for the longest pin list (the last pin lists its connected parts past 1280)
    box = f"40 {y0} 1300 {height}"
    return _figure("pins", box, "Connected pins of the radio module", "\n".join(parts))


def _ramp_colour(t: float) -> str:
    """The colour at t (0 top, 1 bottom) on the ring ramp of docs/design.md."""
    scaled = min(max(t, 0.0), 1.0) * (len(RAMP) - 1)
    low = int(scaled)
    high = min(low + 1, len(RAMP) - 1)
    mix = scaled - low
    a, b = RAMP[low], RAMP[high]
    parts = (
        round(int(a[i : i + 2], 16) * (1 - mix) + int(b[i : i + 2], 16) * mix) for i in (1, 3, 5)
    )
    return "#{:02X}{:02X}{:02X}".format(*parts)


def ring_svg(found: dict[str, Position]) -> str:
    """The lit ring, turned so that the two arcs are left and right. LED places are the board's."""
    size = 640
    scale = 10.0  # px per mm
    mid = size / 2
    dots: list[str] = []
    arcs: dict[bool, list[tuple[float, float]]] = {}
    for ref in RING + CENTRE_LEDS:
        x, y, _ = found[ref]
        dx, dy = x - CENTRE_MM[0], y - CENTRE_MM[1]
        px, py = mid - dy * scale, mid + dx * scale  # a quarter turn
        if ref in RING:
            radius = math.hypot(dx, dy) * scale
            colour = _ramp_colour((py - (mid - radius)) / (2 * radius))
            arcs.setdefault(px < mid, []).append((math.atan2(py - mid, px - mid), radius))
        else:
            colour = CENTRE_COLOUR
        delay = len(dots) * 0.07
        dots.append(
            f'<g class="led" style="--c:{colour};animation-delay:-{delay:.2f}s">'
            f'<circle class="halo" cx="{px:.1f}" cy="{py:.1f}" r="17"/>'
            f'<circle class="core" cx="{px:.1f}" cy="{py:.1f}" r="8"/></g>'
        )
    bands = []
    for left, angles in sorted(arcs.items()):
        radius = angles[0][1]
        # the angles of the left arc cross the +/-pi seam
        turned = sorted(a % (2 * math.pi) for a, _ in angles)
        if not left:
            turned = sorted(a for a, _ in angles)
        start, end = turned[0], turned[-1]
        ax, ay = mid + radius * math.cos(start), mid + radius * math.sin(start)
        bx, by = mid + radius * math.cos(end), mid + radius * math.sin(end)
        large = 1 if end - start > math.pi else 0
        arc = f"M{ax:.1f} {ay:.1f} A{radius:.1f} {radius:.1f} 0 {large} 1 {bx:.1f} {by:.1f}"
        bands.append(f'<path class="band" d="{arc}"/>')
    return (
        f'<svg class="ring" viewBox="0 0 {size} {size}" role="img" '
        'aria-label="Illustration of the Lumnal ring: two arcs of 16 lit LEDs and 4 centre LEDs">\n'
        f'<circle class="body" cx="{mid}" cy="{mid}" r="312"/>\n'
        f'<circle class="well" cx="{mid}" cy="{mid}" r="132"/>\n'
        + "\n".join(bands + dots)
        + "\n</svg>"
    )


def logo_svg() -> str:
    """The mark: two arcs and four dots."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
        '<defs><linearGradient id="r" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#C52525"/><stop offset="0.35" stop-color="#E55E02"/>'
        '<stop offset="0.65" stop-color="#E6A01C"/><stop offset="1" stop-color="#308C89"/>'
        "</linearGradient></defs>\n"
        '<circle cx="32" cy="32" r="31" fill="#1B1E23"/>\n'
        '<path d="M28 9.4A23 23 0 0 0 28 54.6M36 9.4A23 23 0 0 1 36 54.6" fill="none" '
        'stroke="url(#r)" stroke-width="7" stroke-linecap="round"/>\n'
        '<g fill="#F2C14E"><circle cx="32" cy="24.5" r="3"/><circle cx="24.5" cy="32" r="3"/>'
        '<circle cx="39.5" cy="32" r="3"/><circle cx="32" cy="39.5" r="3"/></g>\n</svg>\n'
    )


def generate(out: Path = dc.OUT, art: Path = ART) -> None:
    found = positions()
    blocks = {b.key: [r for refs, _ in b.groups for r in refs] for b in dc.load_blocks()}
    if list(blocks) != list(BLOCKS):
        raise ValueError(f"block titles {list(BLOCKS)} do not match the block file {list(blocks)}")
    out.mkdir(parents=True, exist_ok=True)
    art.mkdir(parents=True, exist_ok=True)
    for side in ("top", "bottom"):
        shutil.copyfile(RENDERS / f"board-pcb-{side}3d.png", art / f"board-{side}.png")
    for number in SHEETS:
        light = RENDERS / f"board-schematic-{number}-{SHEET_FILES[number]}.png"
        docs_dark.recolour(light, art / f"schematic-{number}.png", docs_dark.LIGHT)
        docs_dark.recolour(light, art / f"schematic-{number}-dark.png", docs_dark.DARK)
    (art / "logo.svg").write_text(logo_svg(), encoding="utf-8")
    net = dc.read_netlist(dc.NETLIST)
    values = {ref: part.value for ref, part in net.parts.items()}
    tracks = board_tracks()
    for key, refs in blocks.items():
        (out / f"where-{key}.md").write_text(
            spotlight(key, refs, found, "../_static/", Picture(values, net, tracks)),
            encoding="utf-8",
        )
    (out / "board-map-home.md").write_text(
        board_map(blocks, found, "_static/", "explanation/"), encoding="utf-8"
    )
    (out / "board-map.md").write_text(board_map(blocks, found, "../_static/", ""), encoding="utf-8")
    (out / "test-points.md").write_text(
        testpoint_figure(net, found, "../_static/"), encoding="utf-8"
    )
    (out / "processor-pins.md").write_text(pin_figure(net, "U9", "../_static/"), encoding="utf-8")
    (out / "ring.md").write_text("```{raw} html\n" + ring_svg(found) + "\n```\n", encoding="utf-8")
