#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""LED layout of the PC simulation, read from the board file at each build (plan 32, SYS-037).

Writes a JSON file with the 36 LEDs in the order of the data chain (frame index 0 first), each with
its position, KiCad angle, body corners (F.Fab) and pad 1 (DOUT), and the outlines of the board and
of the USB connector. Unit: mm from the board centre, x to the right, y down, seen from the LED
side. All points are in board coordinates, so a drawing needs no further turn. KiCad angles are
positive counter-clockwise on the screen (SVG angles are clockwise).

Usage: sim_led_layout.py BOARD OUTPUT [--count N]    (exit 0 written, 1 the board does not fit)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_circuits as dc  # noqa: E402

Point = tuple[float, float]
Segment = tuple[Point, Point]

CENTRE_MM = (40.0, 40.0)  # the board centre in the board file
FOOTPRINT = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"
PAD_DOUT = "1"
PAD_DIN = "3"
CONNECTOR = "J1"
DECIMALS = 6  # the resolution of the board file
JOIN_MM = 0.0001  # end points of neighbour lines differ by up to 0.000002 mm


class LayoutError(Exception):
    """The board file does not hold the LEDs that the firmware expects."""


@dataclass(frozen=True)
class Led:
    """One LED of the board, points in mm from the board centre."""

    ref: str
    at: Point
    rot: float
    body: list[Point]
    pad1: Point
    din: str
    dout: str


def _numbers(node: dc.Sexp, name: str) -> list[float]:
    return [float(str(v)) for v in dc._children(node, name)[0][1:]]


def _reference(footprint: dc.Sexp) -> str:
    for prop in dc._children(footprint, "property"):
        if prop[1] == "Reference":
            return str(prop[2])
    return ""


def to_board(local: Point, at: Point, rot: float) -> Point:
    """A footprint point in mm from the board centre."""
    angle = math.radians(rot)
    x = at[0] + local[0] * math.cos(angle) + local[1] * math.sin(angle)
    y = at[1] - local[0] * math.sin(angle) + local[1] * math.cos(angle)
    return (round(x, DECIMALS), round(y, DECIMALS))


def _placement(footprint: dc.Sexp) -> tuple[Point, float]:
    at = _numbers(footprint, "at")
    rot = at[2] if len(at) > 2 else 0.0  # noqa: PLR2004  (x, y and an optional angle)
    return (round(at[0] - CENTRE_MM[0], DECIMALS), round(at[1] - CENTRE_MM[1], DECIMALS)), rot


def _fab_lines(footprint: dc.Sexp) -> list[Segment]:
    at, rot = _placement(footprint)
    lines: list[Segment] = []
    for line in dc._children(footprint, "fp_line"):
        if dc._atom(line, "layer") == "F.Fab":
            start, end = _numbers(line, "start"), _numbers(line, "end")
            lines.append(
                (to_board((start[0], start[1]), at, rot), to_board((end[0], end[1]), at, rot))
            )
    return lines


def _same(a: Point, b: Point) -> bool:
    return math.dist(a, b) < JOIN_MM


def polygon(lines: list[Segment], ref: str) -> list[Point]:
    """The corners of a closed outline, in order."""
    if not lines:
        raise LayoutError(f"{ref}: no F.Fab outline")
    rest = list(lines[1:])
    corners = [lines[0][0], lines[0][1]]
    while rest:
        for line in rest:
            if _same(line[0], corners[-1]) or _same(line[1], corners[-1]):
                corners.append(line[1] if _same(line[0], corners[-1]) else line[0])
                rest.remove(line)
                break
        else:
            raise LayoutError(f"{ref}: the F.Fab outline is not one closed line")
    if not _same(corners[0], corners[-1]):
        raise LayoutError(f"{ref}: the F.Fab outline is not closed")
    return corners[:-1]


def _led(footprint: dc.Sexp, ref: str) -> Led:
    if str(footprint[1]) != FOOTPRINT:
        raise LayoutError(f"{ref}: unknown footprint {footprint[1]}")
    if dc._atom(footprint, "layer") != "F.Cu":
        raise LayoutError(f"{ref}: not on the LED side (F.Cu)")
    at, rot = _placement(footprint)
    nets: dict[str, str] = {}
    pads: dict[str, Point] = {}
    for pad in dc._children(footprint, "pad"):
        name = str(pad[1])
        net = dc._children(pad, "net")
        nets[name] = str(net[0][-1]) if net else ""
        local = _numbers(pad, "at")
        pads[name] = to_board((local[0], local[1]), at, rot)
    if not nets.get(PAD_DOUT) or not nets.get(PAD_DIN):
        raise LayoutError(f"{ref}: pad {PAD_DOUT} or {PAD_DIN} has no net")
    body = polygon(_fab_lines(footprint), ref)
    return Led(ref, at, rot, body, pads[PAD_DOUT], nets[PAD_DIN], nets[PAD_DOUT])


def chain(leds: list[Led]) -> list[Led]:
    """The LEDs in the order of the data line: DOUT of one is DIN of the next."""
    by_din: dict[str, Led] = {}
    for led in leds:
        if led.din in by_din:
            raise LayoutError(f"{led.ref} and {by_din[led.din].ref} share one data input net")
        by_din[led.din] = led
    outputs = {led.dout for led in leds}
    if len(outputs) != len(leds):
        raise LayoutError("two LEDs share one data output net")
    first = [led for led in leds if led.din not in outputs]
    if len(first) != 1:
        raise LayoutError(f"the data chain has {len(first)} starts, expected 1")
    order = [first[0]]
    while order[-1].dout in by_din:
        order.append(by_din[order[-1].dout])
    if len(order) != len(leds):
        raise LayoutError(f"the data chain reaches {len(order)} of {len(leds)} LEDs")
    return order


def _arc_path(start: Point, mid: Point, end: Point) -> str:
    """An arc through three points as an SVG path."""
    (ax, ay), (bx, by), (cx, cy) = start, mid, end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if d == 0:
        raise LayoutError("an arc of the board outline is a straight line")
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    radius = math.hypot(ax - ux, ay - uy)
    # y points down: a positive turn from start over mid to end is clockwise, SVG sweep flag 1
    sweep = 1 if d > 0 else 0
    turn = math.atan2(cy - uy, cx - ux) - math.atan2(ay - uy, ax - ux)
    turn = turn % math.tau if sweep else -turn % math.tau
    large = 1 if turn > math.pi else 0
    return f"M{ax:.6f} {ay:.6f}A{radius:.6f} {radius:.6f} 0 {large} {sweep} {cx:.6f} {cy:.6f}"


def outline(tree: dc.Sexp) -> str:
    """The board edge as an SVG path, arcs only (another shape is an error, not a gap)."""
    parts: list[str] = []
    for item in tree:
        if not isinstance(item, list) or not item or not str(item[0]).startswith("gr_"):
            continue
        if not dc._children(item, "layer") or dc._atom(item, "layer") != "Edge.Cuts":
            continue
        if item[0] != "gr_arc":
            raise LayoutError(f"the board outline has a {item[0]}, only arcs are known")
        points = [_numbers(item, k) for k in ("start", "mid", "end")]
        a, b, c = ((p[0] - CENTRE_MM[0], p[1] - CENTRE_MM[1]) for p in points)
        parts.append(_arc_path(a, b, c))
    if not parts:
        raise LayoutError("the board has no outline")
    return "".join(parts)


def layout(text: str, count: int) -> dict[str, object]:
    tree = dc.parse_sexp(text)[0]
    if not isinstance(tree, list):
        raise LayoutError("not a board file")
    leds: list[Led] = []
    connector: list[Segment] = []
    for footprint in dc._children(tree, "footprint"):
        ref = _reference(footprint)
        if ref == CONNECTOR:
            connector = _fab_lines(footprint)
        elif str(footprint[1]).startswith("LED_SMD:"):
            leds.append(_led(footprint, ref))
    if len(leds) != count:
        raise LayoutError(f"{len(leds)} LEDs on the board, the firmware has {count}")
    if not connector:
        raise LayoutError(f"{CONNECTOR} has no F.Fab outline")
    return {
        "board_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "leds": [
            {
                "i": i,
                "ref": led.ref,
                "x": led.at[0],
                "y": led.at[1],
                "rot": led.rot,
                "body": led.body,
                "pad1": led.pad1,
            }
            for i, led in enumerate(chain(leds))
        ],
        "outline": outline(tree),
        "connector": connector,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=36, help="LEDs that the firmware drives")
    args = parser.parse_args(argv)
    try:
        # newline="": the hash must be the hash of the bytes in the file
        with args.board.open(encoding="utf-8", newline="") as board:
            data = layout(board.read(), args.count)
    except LayoutError as error:
        print(f"sim_led_layout: {args.board}: {error}", file=sys.stderr)
        return 1
    args.output.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
