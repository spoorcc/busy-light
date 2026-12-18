#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Where the LEDs sit on the board, for the pictures of the documentation site (plan 28, SYS-054).

The positions are read from the footprints D1 to D36 of the stored board file, so a picture of the
ring follows the board: two arcs of 16 LEDs (D1 to D16 and D17 to D32) with a gap at the connector
J1
and a gap at the radio module, and 4 LEDs (D33 to D36) under the centre button (SYS-001, ADR-0027).
Coordinates are millimetres from the board centre, x to the right and y down, seen from above.
"""

from __future__ import annotations

import math
from pathlib import Path

import docs_art as art

RING_LEDS = 32  # SYS-001
CENTRE_LEDS = 4  # SYS-001
HOUSING_RADIUS_MM = 32.75  # housing of about 65.5 mm (ADR-0027)
BUTTON_RADIUS_MM = 11.0  # the smaller disc over the centre LEDs (ADR-0027)


def led_positions(board: Path = art.BOARD) -> list[tuple[float, float]]:
    """D1 to D36 as (x, y) in mm from the board centre."""
    found = art.positions(board)
    cx, cy = art.CENTRE_MM
    return [
        (found[f"D{i}"][0] - cx, found[f"D{i}"][1] - cy)
        for i in range(1, RING_LEDS + CENTRE_LEDS + 1)
    ]


def ring_radius_mm(leds: list[tuple[float, float]]) -> float:
    """The mean distance of the ring LEDs from the centre."""
    ring = leds[:RING_LEDS]
    return sum(math.hypot(x, y) for x, y in ring) / len(ring)


def connector_box_mm() -> tuple[float, float, float, float]:
    """The outline of the connector J1 as centre x, centre y, half width, half height in mm."""
    x, y, half_x, half_y = art.LARGE["J1"]
    px = art.PX_PER_MM
    return ((x - art.CENTRE_PX[0]) / px, (y - art.CENTRE_PX[1]) / px, half_x / px, half_y / px)


def angle_deg(position: tuple[float, float]) -> float:
    """Clockwise from the top, 0 to 360."""
    return math.degrees(math.atan2(position[0], -position[1])) % 360
