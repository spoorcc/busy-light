#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Graphics of the documentation site (plan 28): logo, ring illustration and board maps.

Every position comes from the board file, every board picture is the 3D render that the repository
already keeps (docs/verification/reports/images). Nothing is drawn by hand. Colours: docs/design.md.
"""

from __future__ import annotations

import html
import math
import re
import shutil
import textwrap
from dataclasses import dataclass
from pathlib import Path

import docs_circuits as dc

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


def _hole(ref: str, position: Position, attributes: str) -> str:
    x, y, rx, ry = _extent(ref, position)
    if ref in LARGE:
        return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" {attributes}/>'
    return f'<circle cx="{x}" cy="{y}" r="{rx}" {attributes}/>'


DESIGNATOR_SIZE = 34  # font size of a designator, in picture units (the picture is 1400 wide)
GAP = 8  # from the edge of a mark to the nearest edge of its designator
STEPS = 24  # directions tried around a mark, nearest to the outward one first
FAR = 70  # a designator that cannot sit next to its mark is set this far out, with a leader line
FARTHER = 150  # and, when that is taken too, this far
CHAR_WIDTH = 0.62  # the width of a character of the designator font, in font sizes
EDGE = 1400.0  # the picture; a designator stays inside it


def _rect_hit(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def designators(refs: list[str], found: dict[str, Position]) -> str:
    """One designator next to the mark of each part, away from the other marks and labels.

    A designator sits next to its circle on the side that points away from the centre of the board.
    When every side is taken, it moves out along the same direction with a leader line.
    """
    extents = {r: _extent(r, found[r]) for r in refs}
    taken = [(x - rx, y - ry, x + rx, y + ry) for x, y, rx, ry in (extents[r] for r in refs)]
    centre_x, centre_y = CENTRE_PX
    parts: list[str] = []
    for ref in refs:
        cx, cy, rx, ry = extents[ref]
        width = CHAR_WIDTH * DESIGNATOR_SIZE * len(ref)
        height = DESIGNATOR_SIZE
        dx, dy = cx - centre_x, cy - centre_y
        outward = math.atan2(dy, dx) if math.hypot(dx, dy) > 1 else -math.pi / 2
        own = (cx - rx, cy - ry, cx + rx, cy + ry)
        others = [box for box in taken if box != own]
        chosen = None
        for extra, leader in ((GAP, False), (FAR, True), (FARTHER, True)):
            for step in sorted(
                range(STEPS), key=lambda s: abs(_turn(s * math.tau / STEPS - outward))
            ):
                ux, uy = math.cos(step * math.tau / STEPS), math.sin(step * math.tau / STEPS)
                reach = 1 / math.hypot(ux / rx, uy / ry)  # the edge of the mark in this direction
                support = abs(ux) * width / 2 + abs(uy) * height / 2
                lx, ly = cx + ux * (reach + extra + support), cy + uy * (reach + extra + support)
                box = (lx - width / 2, ly - height / 2, lx + width / 2, ly + height / 2)
                inside = box[0] >= 0 and box[1] >= 0 and box[2] <= EDGE and box[3] <= EDGE
                if inside and not any(_rect_hit(box, other) for other in others):
                    chosen = (box, (lx, ly), (cx + ux * reach, cy + uy * reach), leader)
                    break
            if chosen:
                break
        if chosen is None:  # every place is taken: the designator stays on the outward side
            ux, uy = math.cos(outward), math.sin(outward)
            reach = 1 / math.hypot(ux / rx, uy / ry)
            support = abs(ux) * width / 2 + abs(uy) * height / 2
            lx, ly = cx + ux * (reach + GAP + support), cy + uy * (reach + GAP + support)
            chosen = (None, (lx, ly), (cx + ux * reach, cy + uy * reach), False)
        box, (lx, ly), (ex, ey), leader = chosen
        if box is not None:
            taken.append(box)
        if leader:
            parts.append(f'<path class="leader" d="M{ex:.1f} {ey:.1f} L{lx:.1f} {ly:.1f}"/>')
        parts.append(
            f'<text class="designator" x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
            f'dominant-baseline="central" font-size="{DESIGNATOR_SIZE}">{html.escape(ref)}</text>'
        )
    return "".join(parts)


def _turn(angle: float) -> float:
    """The angle folded into -pi..pi."""
    return math.atan2(math.sin(angle), math.cos(angle))


def block_side(refs: list[str], found: dict[str, Position]) -> str:
    bottom = sum(found[r][2] == "B.Cu" for r in refs)
    return "B.Cu" if bottom * 2 > len(refs) else "F.Cu"


def spotlight(key: str, refs: list[str], found: dict[str, Position], base: str) -> str:
    """The board with everything dimmed except the parts of one block."""
    side = block_side(refs, found)
    shown = [r for r in refs if r in found and found[r][2] == side]
    name = "bottom" if side == "B.Cu" else "top"
    holes = "".join(_hole(r, found[r], 'fill="black"') for r in shown)
    marks = "".join(_hole(r, found[r], 'class="mark"') for r in shown)
    title = html.escape(BLOCKS[key][0])
    other = len(refs) - len(shown)
    note = f" {other} of them are on the other side." if other else ""
    where = "bottom" if side == "B.Cu" else "top"
    return (
        "```{raw} html\n"
        '<figure class="board-where">\n'
        f'<svg viewBox="0 0 1400 1400" role="img" aria-label="Board {where} side with the parts of '
        f'{title} highlighted">\n'
        f'<defs><mask id="m-{key}">'
        f'<rect width="1400" height="1400" fill="white"/>{holes}</mask></defs>\n'
        + _board_image(base, name)
        + f'<circle class="dim" cx="699.5" cy="699" r="668" mask="url(#m-{key})"/>\n'
        f"{marks}\n{designators(shown, found)}\n</svg>\n"
        f"<figcaption><strong>Where it is.</strong> {len(shown)} parts highlighted on the "
        f"{where} side of the board.{note}</figcaption>\n</figure>\n```\n"
    )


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
    box = f"40 {y0} 1240 {height}"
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
    (art / "logo.svg").write_text(logo_svg(), encoding="utf-8")
    for key, refs in blocks.items():
        (out / f"where-{key}.md").write_text(
            spotlight(key, refs, found, "../_static/"), encoding="utf-8"
        )
    (out / "board-map-home.md").write_text(
        board_map(blocks, found, "_static/", "explanation/"), encoding="utf-8"
    )
    (out / "board-map.md").write_text(board_map(blocks, found, "../_static/", ""), encoding="utf-8")
    net = dc.read_netlist(dc.NETLIST)
    (out / "test-points.md").write_text(
        testpoint_figure(net, found, "../_static/"), encoding="utf-8"
    )
    (out / "processor-pins.md").write_text(pin_figure(net, "U9", "../_static/"), encoding="utf-8")
    (out / "ring.md").write_text("```{raw} html\n" + ring_svg(found) + "\n```\n", encoding="utf-8")
