# SPDX-License-Identifier: Apache-2.0
"""Bounding box of the Edge.Cuts of a KiCad board file (plan 08 section S item 5).

Usage: pcb_edge_bbox.py <board.kicad_pcb>

Prints the box and its size in mm. Standard library only: no pcbnew, so the order script can show
the size of a panel and the tests run on synthetic board text.

The box covers the Edge.Cuts shapes `gr_line`, `gr_arc` (start, mid, end: the extremes of the
circle that lie on the arc count, not only the ends), `gr_circle`, `gr_rect` and `gr_poly`. Any
other shape on Edge.Cuts raises ValueError (a box that leaves a shape out would be wrong). The
line width of the cut is not added.
"""

from __future__ import annotations

import math
import re
import sys
from collections.abc import Sequence
from pathlib import Path

Node = str | list["Node"]
Box = tuple[float, float, float, float]
Point = tuple[float, float]

_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
TWO_PI = 2.0 * math.pi


def parse(text: str) -> list[Node]:
    """The S-expression of a KiCad file as nested lists; strings keep no quotes."""
    stack: list[list[Node]] = [[]]
    for tok in _TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            if len(stack) < 2:  # noqa: PLR2004
                raise ValueError("unbalanced parentheses in the board text")
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(tok[1:-1] if tok.startswith('"') else tok)
    if len(stack) != 1:
        raise ValueError("unbalanced parentheses in the board text")
    return stack[0]


def _children(node: Node, head: str) -> list[list[Node]]:
    if isinstance(node, str):
        return []
    return [c for c in node if isinstance(c, list) and c and c[0] == head]


def _point(node: Node, head: str) -> Point:
    found = _children(node, head)
    if not found:
        raise ValueError(f"missing ({head} x y)")
    return float(str(found[0][1])), float(str(found[0][2]))


def _layer(node: Node) -> str:
    found = _children(node, "layer")
    return str(found[0][1]) if found else ""


def circle_from_points(a: Point, b: Point, c: Point) -> tuple[float, float, float]:
    """Centre x, centre y and radius of the circle through three points."""
    d = 2.0 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) < 1e-12:  # noqa: PLR2004
        raise ValueError("the three points of an arc are on one line")
    a2, b2, c2 = (p[0] ** 2 + p[1] ** 2 for p in (a, b, c))
    ux = (a2 * (b[1] - c[1]) + b2 * (c[1] - a[1]) + c2 * (a[1] - b[1])) / d
    uy = (a2 * (c[0] - b[0]) + b2 * (a[0] - c[0]) + c2 * (b[0] - a[0])) / d
    return ux, uy, math.hypot(a[0] - ux, a[1] - uy)


def arc_box(start: Point, mid: Point, end: Point) -> Box:
    """Bounding box of the arc from `start` through `mid` to `end` (either direction)."""
    cx, cy, r = circle_from_points(start, mid, end)

    def angle(p: Point) -> float:
        return math.atan2(p[1] - cy, p[0] - cx) % TWO_PI

    a_s, a_m, a_e = angle(start), angle(mid), angle(end)
    ccw = (a_m - a_s) % TWO_PI < (a_e - a_s) % TWO_PI
    sweep = (a_e - a_s) % TWO_PI if ccw else (a_s - a_e) % TWO_PI
    xs = [start[0], end[0]]
    ys = [start[1], end[1]]
    for k, (ex, ey) in enumerate(((r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r))):
        theta = k * math.pi / 2.0
        off = (theta - a_s) % TWO_PI if ccw else (a_s - theta) % TWO_PI
        if off <= sweep:
            xs.append(cx + ex)
            ys.append(cy + ey)
    return min(xs), min(ys), max(xs), max(ys)


def _shape_points(node: list[Node]) -> list[Box]:
    head = str(node[0])
    if head == "gr_line":
        a, b = _point(node, "start"), _point(node, "end")
        return [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))]
    if head == "gr_rect":
        a, b = _point(node, "start"), _point(node, "end")
        return [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))]
    if head == "gr_arc":
        return [arc_box(_point(node, "start"), _point(node, "mid"), _point(node, "end"))]
    if head == "gr_circle":
        c, e = _point(node, "center"), _point(node, "end")
        r = math.hypot(e[0] - c[0], e[1] - c[1])
        return [(c[0] - r, c[1] - r, c[0] + r, c[1] + r)]
    if head == "gr_poly":
        pts = [
            (float(str(p[1])), float(str(p[2])))
            for pts_node in _children(node, "pts")
            for p in _children(pts_node, "xy")
        ]
        if not pts:
            raise ValueError("a gr_poly on Edge.Cuts without points")
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return [(min(xs), min(ys), max(xs), max(ys))]
    raise ValueError(f"a {head} shape on Edge.Cuts is not supported by pcb_edge_bbox")


def bbox(text: str) -> Box:
    """(x0, y0, x1, y1) in mm of the Edge.Cuts shapes of the board text."""
    tree = parse(text)
    root = tree[0] if tree and isinstance(tree[0], list) else []
    boxes: list[Box] = []
    for child in root:
        if not isinstance(child, list) or not child or not str(child[0]).startswith("gr_"):
            continue
        if _layer(child) == "Edge.Cuts":
            boxes += _shape_points(child)
    if not boxes:
        raise ValueError("no shape on the Edge.Cuts layer")
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    x0, y0, x1, y1 = bbox(Path(argv[0]).read_text(encoding="utf-8"))
    print(
        f"Edge.Cuts bounding box ({x0:.2f}, {y0:.2f}) to ({x1:.2f}, {y1:.2f}) mm: "
        f"{x1 - x0:.2f} x {y1 - y0:.2f} mm"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
