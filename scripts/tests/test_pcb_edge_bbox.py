# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/pcb_edge_bbox.py (plan 08 section S item 5): the Edge.Cuts box of a board text.

Stdlib only, no pcbnew: the board text is synthetic."""

from __future__ import annotations

import math
from pathlib import Path

import pcb_edge_bbox as eb
import pytest

ROOT = Path(__file__).resolve().parents[2]


def line(x0: float, y0: float, x1: float, y1: float, layer: str = "Edge.Cuts") -> str:
    return (
        f"(gr_line (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.1) (type default)) "
        f'(layer "{layer}") (uuid "a"))\n'
    )


def arc(
    start: tuple[float, float],
    mid: tuple[float, float],
    end: tuple[float, float],
    layer: str = "Edge.Cuts",
) -> str:
    return (
        f"(gr_arc (start {start[0]} {start[1]}) (mid {mid[0]} {mid[1]}) (end {end[0]} {end[1]}) "
        f'(stroke (width 0.1) (type default)) (layer "{layer}") (uuid "b"))\n'
    )


def circle(cx: float, cy: float, r: float, layer: str = "Edge.Cuts") -> str:
    return (
        f"(gr_circle (center {cx} {cy}) (end {cx + r} {cy}) "
        f'(stroke (width 0.1) (type default)) (fill none) (layer "{layer}") (uuid "c"))\n'
    )


def board(*items: str) -> str:
    return '(kicad_pcb (version 20240108) (generator "pcbnew")\n' + "".join(items) + ")\n"


def on_circle(cx: float, cy: float, r: float, deg: float) -> tuple[float, float]:
    """A point at the KiCad screen angle `deg` (y down, counter-clockwise on the screen)."""
    a = math.radians(deg)
    return cx + r * math.cos(a), cy - r * math.sin(a)


def test_a_circle_of_r_29_25_gives_58_5_by_58_5() -> None:
    x0, y0, x1, y1 = eb.bbox(board(circle(40.0, 40.0, 29.25)))
    assert (x0, y0, x1, y1) == pytest.approx((10.75, 10.75, 69.25, 69.25))
    assert (x1 - x0, y1 - y0) == pytest.approx((58.5, 58.5))


def test_an_arc_whose_extreme_lies_between_its_ends_gives_the_true_extreme() -> None:
    c, r = (40.0, 40.0), 29.25
    # from 45 to 135 degrees through 90: the top of the circle (y = 10.75) is between the ends
    box = eb.bbox(board(arc(on_circle(*c, r, 45), on_circle(*c, r, 90), on_circle(*c, r, 135))))
    x0, y0, x1, y1 = box
    assert y0 == pytest.approx(40.0 - r)  # the extreme, not the ends (about y 19.3)
    assert x0 == pytest.approx(40.0 - r * math.cos(math.radians(45)))
    assert x1 == pytest.approx(40.0 + r * math.cos(math.radians(45)))
    assert y1 == pytest.approx(40.0 - r * math.sin(math.radians(45)))


def test_an_arc_without_an_extreme_between_its_ends_is_the_box_of_its_ends() -> None:
    c, r = (40.0, 40.0), 29.25
    box = eb.bbox(board(arc(on_circle(*c, r, 10), on_circle(*c, r, 20), on_circle(*c, r, 30))))
    s, e = on_circle(*c, r, 10), on_circle(*c, r, 30)
    assert box == pytest.approx(
        (min(s[0], e[0]), min(s[1], e[1]), max(s[0], e[0]), max(s[1], e[1]))
    )


def test_an_arc_given_clockwise_or_counter_clockwise_gives_the_same_box() -> None:
    c, r = (40.0, 40.0), 29.25
    a = eb.bbox(board(arc(on_circle(*c, r, 150), on_circle(*c, r, 180), on_circle(*c, r, 210))))
    b = eb.bbox(board(arc(on_circle(*c, r, 210), on_circle(*c, r, 180), on_circle(*c, r, 150))))
    assert a == pytest.approx(b)
    assert a[0] == pytest.approx(40.0 - r)  # the left extreme at 180 degrees


def test_an_arc_that_wraps_through_zero_degrees_gives_the_right_extreme() -> None:
    c, r = (40.0, 40.0), 29.25
    box = eb.bbox(board(arc(on_circle(*c, r, 330), on_circle(*c, r, 0), on_circle(*c, r, 30))))
    assert box[2] == pytest.approx(40.0 + r)


def test_a_three_quarter_arc_with_the_notch_gap_gives_the_whole_circle_extremes() -> None:
    """The r58 outline: two arcs that meet at the notch (split at 85 and 95 degrees here)."""
    c, r = (40.0, 40.0), 29.25
    a1 = arc(on_circle(*c, r, 95), on_circle(*c, r, 270), on_circle(*c, r, 85))
    a2 = arc(on_circle(*c, r, 85), on_circle(*c, r - 1.5, 90), on_circle(*c, r, 95))
    x0, y0, x1, y1 = eb.bbox(board(a1, a2))
    assert (x0, x1, y1) == pytest.approx((10.75, 69.25, 69.25))
    assert y0 == pytest.approx(40.0 - r * math.sin(math.radians(85)))  # the notch is the top


def test_lines_and_arcs_together() -> None:
    c, r = (40.0, 40.0), 29.25
    text = board(
        line(0.0, 5.0, 100.0, 5.0),
        line(100.0, 5.0, 100.0, 90.0),
        arc(on_circle(*c, r, 45), on_circle(*c, r, 90), on_circle(*c, r, 135)),
    )
    assert eb.bbox(text) == pytest.approx((0.0, 5.0, 100.0, 90.0))


def test_only_edge_cuts_count() -> None:
    text = board(
        line(0.0, 0.0, 10.0, 10.0),
        line(-50.0, -50.0, 500.0, 500.0, layer="F.Silkscreen"),
        circle(0.0, 0.0, 500.0, layer="F.Fab"),
        arc((0, 0), (1, 1), (2, 0), layer="B.Cu"),
    )
    assert eb.bbox(text) == pytest.approx((0.0, 0.0, 10.0, 10.0))


def test_a_board_without_edge_cuts_is_refused() -> None:
    with pytest.raises(ValueError, match="Edge.Cuts"):
        eb.bbox(board(line(0.0, 0.0, 1.0, 1.0, layer="F.Fab")))


def test_a_rectangle_gives_its_corners() -> None:
    text = board(
        "(gr_rect (start 5 6) (end 25 16) (stroke (width 0.1) (type default)) (fill none) "
        '(layer "Edge.Cuts") (uuid "d"))\n'
    )
    assert eb.bbox(text) == pytest.approx((5.0, 6.0, 25.0, 16.0))


def test_collinear_arc_points_are_refused() -> None:
    with pytest.raises(ValueError, match="line"):
        eb.bbox(board(arc((0, 0), (1, 1), (2, 2))))


def test_the_command_line_prints_width_and_height(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = tmp_path / "b.kicad_pcb"
    f.write_text(board(circle(40.0, 40.0, 29.25), line(0.0, 0.0, 100.0, 0.0)), encoding="utf-8")
    assert eb.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "100.00 x 69.25 mm" in out


def test_fab_p1_prints_the_panel_edge_bounding_box_through_the_helper() -> None:
    text = (ROOT / "scripts" / "fab_p1.sh").read_text(encoding="utf-8")
    assert 'python3 scripts/pcb_edge_bbox.py "$work/panel/panel.kicad_pcb"' in text
    assert "panel Edge.Cuts" in text
