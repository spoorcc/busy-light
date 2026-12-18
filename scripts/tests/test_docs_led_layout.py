# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (SYS-054): the LED positions of the pictures come from the board file."""

import math
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docs_led_layout as layout  # noqa: E402

LEDS = layout.led_positions()


def test_the_board_has_32_ring_leds_and_4_centre_leds() -> None:
    assert len(LEDS) == layout.RING_LEDS + layout.CENTRE_LEDS == 36


def test_the_ring_leds_lie_on_one_circle() -> None:
    radii = [math.hypot(x, y) for x, y in LEDS[:32]]
    assert max(radii) - min(radii) < 0.05
    assert layout.ring_radius_mm(LEDS) == pytest.approx(26.0, abs=0.1)


def _step(a: float, b: float) -> float:
    difference = abs(a - b) % 360
    return min(difference, 360 - difference)


def test_the_ring_is_two_arcs_of_16_with_the_same_pitch_and_two_equal_gaps() -> None:
    angles = [layout.angle_deg(p) for p in LEDS[:32]]
    steps = [_step(angles[i], angles[(i + 1) % 32]) for i in range(32)]
    pitch = steps[0]
    inside = [
        s for i, s in enumerate(steps) if i not in (15, 31)
    ]  # D16 to D17 and D32 to D1 cross a gap
    assert all(s == pytest.approx(pitch, abs=0.2) for s in inside)
    assert steps[15] == pytest.approx(steps[31], abs=0.2)
    assert steps[15] > 4 * pitch


def test_the_gaps_are_at_the_connector_and_the_radio_module() -> None:
    angles = sorted(layout.angle_deg(p) for p in LEDS[:32])
    gaps = sorted(
        ((b - a) % 360, (a + b) / 2)
        for a, b in zip(angles, angles[1:] + [angles[0] + 360], strict=True)
    )
    biggest = gaps[-2:]
    centres = sorted(round(c % 360) for _, c in biggest)
    assert centres == [90, 270]


def test_the_connector_sits_in_the_right_gap() -> None:
    x, y, half_x, half_y = layout.connector_box_mm()
    assert x > 20 and abs(y) < 1 and half_x > 0 and half_y > 0


def test_the_centre_leds_are_under_the_button() -> None:
    for x, y in LEDS[32:]:
        assert math.hypot(x, y) < layout.BUTTON_RADIUS_MM


def test_the_setup_page_prototype_uses_the_angles_of_the_board() -> None:
    """The prototype copies the angles of D1 to D32; a changed board must change the prototype."""
    source = (
        Path(__file__).resolve().parents[2] / "docs" / "site" / "_prototype" / "setup" / "setup.js"
    ).read_text()
    match = re.search(r"var ANGLES = \[([^\]]+)\];", source)
    assert match, "setup.js has no ANGLES list"
    angles = [float(value) for value in match.group(1).split(",")]
    expected = [layout.angle_deg(p) for p in LEDS[:32]]
    assert len(angles) == 32
    for got, want in zip(angles, expected, strict=True):
        assert _step(got, want) < 0.06
