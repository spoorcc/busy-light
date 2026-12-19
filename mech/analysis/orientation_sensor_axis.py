#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan 30 section 4.6 (gate G2, D111): the orientation sensor's axis on the ring.

The sensor X axis is parallel to the direction from the ring centre to the LED at chain
position 1 ("up"). The footprint X axis is taken as the sensor X axis at rotation 0
(assumption, recorded in the report). The footprint rotation is the angle of that direction
on the board (KiCad convention: y down, positive counter-clockwise as shown). Pin 1 is on
the corner of the package nearest the module (the chosen mapping, owner approval 2026-12-18).

Usage: python3 orientation_sensor_axis.py  (prints the angle; the test checks the plan)
"""

from __future__ import annotations

import math

RING_CENTRE = (40.0, 40.0)  # mm, centre of the round board (edge bounding box of the stored board)
LED1 = (63.66, 29.22)  # mm, D1 of the stored board, chain position 1


def sensor_rotation_deg() -> float:
    dx = LED1[0] - RING_CENTRE[0]
    dy = LED1[1] - RING_CENTRE[1]
    return round(math.degrees(math.atan2(dy, dx)), 1)


if __name__ == "__main__":
    print(f"U17 rotation {sensor_rotation_deg()} deg")
