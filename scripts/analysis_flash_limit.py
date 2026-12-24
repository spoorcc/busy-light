#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Numbers for the flash limit analysis (SYS-057, plan 30 Q-D).

Compares two rules for "a change of light that counts" on simple LED sequences at the 20 ms tick:
  annex   a step of at least 10 % of full scale (annex section 10, revision 5)
  ratio   the brighter state is at least 9/8 of the darker one and the step is above a small floor
          (ITU-R BT.1702-3: Michelson contrast 1/17, and 20 cd/m2 in the dark)
It is a model on the PC. It measures nothing.

Usage: analysis_flash_limit.py
"""

from __future__ import annotations

import math
import sys
from collections.abc import Callable, Iterator

TICK_MS = 20
WINDOW_MS = 1000
STEP_CD_M2 = 20.0  # BT.1702-3 guideline 1, darker state below 160 cd/m2
AREA_SR = 0.006  # WCAG 2.2, general flash and red flash thresholds
ANNEX_STEP = 0.10  # of full scale, annex section 10 revision 5
KNEE = 0.04045  # sRGB
RADIUS_MM = 26.0  # of the LED ring, from the board file
Rule = Callable[[float, float], bool]


def linear(code: int) -> float:
    """Relative luminance 0 to 1 of an 8-bit sRGB code (WCAG 2.2)."""
    c = code / 255
    return c / 12.92 if c <= KNEE else ((c + 0.055) / 1.055) ** 2.4


def annex(low: float, high: float) -> bool:
    return high - low >= ANNEX_STEP


def ratio(low: float, high: float, floor: float = 0.001) -> bool:
    return high - low >= floor and 8 * high >= 9 * low


def changes(values: list[float], rule: Rule) -> list[int]:
    """Ticks of the changes that count: the swing detector of annex section 10."""
    found: list[int] = []
    ref, direction = values[0], 0
    for tick, v in enumerate(values):
        up = v > ref
        if (direction > 0 and up) or (direction < 0 and v < ref):
            ref = v
        elif v != ref and rule(min(v, ref), max(v, ref)):
            direction, ref = (1 if up else -1), v
            found.append(tick)
    return found


def worst(values: list[float], rule: Rule) -> int:
    """The most changes in any window of one second."""
    found = changes(values, rule)
    span = WINDOW_MS // TICK_MS
    return max((sum(t <= u < t + span for u in found) for t in found), default=0)


def blink(period_ms: int, low: float, high: float, seconds: int = 10) -> list[float]:
    ticks = range(0, seconds * 1000, TICK_MS)
    return [high if t % period_ms < period_ms / 2 else low for t in ticks]


def lit_area_m2(width_mm: float) -> float:
    return 2 * math.pi * RADIUS_MM * width_mm * 1e-6


def report() -> Iterator[str]:
    yield "Luminance of the lit band (white, all 32 ring LEDs, no loss in the diffuser)"
    for width in (6.0, 8.0, 12.0):
        for name, candela in (("1.6 cd", 1.6), ("21.8 cd", 21.8)):
            level = candela / lit_area_m2(width)
            step = 100 * STEP_CD_M2 / level
            yield f"  band {width:4.0f} mm, {name:7}: {level:6.0f} cd/m2; 20 cd/m2 is {step:.2f} %"
    yield "Distance at which the lit band covers 0.006 sr"
    for width in (6.0, 8.0, 12.0):
        yield f"  band {width:4.0f} mm: {math.sqrt(lit_area_m2(width) / AREA_SR):.2f} m"
    yield "Changes in one second (limit 6)               annex  ratio"
    grey, white, dim = linear(0x33), 1.0, linear(0xF0)
    cases = [
        ("white, period 360 ms", blink(360, 0, white)),
        ("white, period 334 ms", blink(334, 0, white)),
        ("white, period 300 ms", blink(300, 0, white)),
        ("white, period 100 ms", blink(100, 0, white)),
        ("#333333, period 100 ms", blink(100, 0, grey)),
        ("#333333 and #202020, 100 ms", blink(100, linear(0x20), grey)),
        ("#ffffff and #f0f0f0, 100 ms", blink(100, dim, white)),
        ("#ffffff and #f8f8f8, 100 ms", blink(100, linear(0xF8), white)),
    ]
    for name, values in cases:
        yield f"  {name:42} {worst(values, annex):4d} {worst(values, ratio):6d}"


def main() -> int:
    print("\n".join(report()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
