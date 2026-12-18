#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Animated status pictures of the LED ring for the how-to pages (plan 28, SYS-054).

Every picture is rendered from the LOOKS table below; nothing is drawn by hand. The colours and
the patterns are proposals. The Jenkins colours follow the meaning of Jenkins build states (blue
success, red failure, yellow unstable, grey aborted; the running state turns, as the Jenkins running
icon does). The Teams colours follow the suggested colours of docs/site/how-to/teams-status.md.
Ring layout: the positions of D1 to D36 are read from the stored board file (docs_led_layout.py):
two arcs of 16 LEDs with a gap at each side, and 4 LEDs under the centre button (SYS-001, ADR-0027).
The LED dots are drawn larger than the parts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import docs_led_layout as layout
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "site" / "_art" / "status"

BACKGROUND = (247, 246, 242)  # the light page colour of docs/site/conf.py
OFF = (216, 213, 204)  # an unlit LED
SIZE = 240
RING_LEDS = 32  # SYS-001
CENTRE_LEDS = 4  # SYS-001
PULSE_FRAMES = 24
FRAME_MS = 50
# Jenkins running icon: one turn of the outer icon every 1.7 s at constant speed (the page's own
# stylesheet, `animation: 1.7s linear infinite` on the outer status icon). One frame per LED,
# 1700 ms / 32 = 53 ms.
ROTATE_FRAMES = 32
ROTATE_MS = 53
ARC = 8  # LEDs lit in the moving arc
GLOW = 0.25  # strength of the halo around a lit LED
FLOOR = 0.2  # lowest brightness of a pulse, so the pattern never goes fully dark


@dataclass(frozen=True)
class Look:
    name: str
    colour: str  # hex, a proposal
    pattern: str  # "steady", "pulse" or "rotate"


LOOKS = (
    Look("jenkins-success", "#1F78D1", "steady"),
    Look("jenkins-failure", "#D32F2F", "steady"),
    Look("jenkins-unstable", "#F2C12E", "steady"),
    Look("jenkins-aborted", "#9E9E9E", "steady"),
    Look("jenkins-building", "#1F78D1", "rotate"),
    Look("teams-available", "#6BB700", "steady"),
    Look("teams-busy", "#C50F1F", "steady"),
    Look("teams-away", "#FFAA44", "steady"),
    Look("teams-offline", "#8A8886", "steady"),
)


def hex_to_rgb(colour: str) -> tuple[int, int, int]:
    value = colour.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def mix(a: tuple[int, int, int], b: tuple[int, int, int], share: float) -> tuple[int, int, int]:
    """The colour a share of the way from a to b."""
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b, strict=True))  # type: ignore[return-value]


def brightness(pattern: str, index: int) -> float:
    """Brightness of every LED in the frame with this index, from 0 to 1 (steady and pulse)."""
    if pattern == "steady":
        return 1.0
    if pattern == "pulse":
        phase = index / PULSE_FRAMES
        return FLOOR + (1 - FLOOR) * 0.5 * (1 - math.cos(2 * math.pi * phase))
    raise ValueError(f"unknown pattern: {pattern}")


def led_level(pattern: str, index: int, led: int) -> float:
    """Brightness of one LED of the ring in the frame with this index (rotate: a moving arc)."""
    if pattern == "rotate":
        head = index % RING_LEDS
        behind = (head - led) % RING_LEDS
        if behind >= ARC:
            return 0.0
        return 1.0 - 0.8 * behind / ARC  # the arc fades towards its tail
    return brightness(pattern, index)


def frame_count(pattern: str) -> int:
    return {"steady": 1, "pulse": PULSE_FRAMES, "rotate": ROTATE_FRAMES}[pattern]


def frame_ms(pattern: str) -> int:
    return ROTATE_MS if pattern == "rotate" else FRAME_MS


PX_PER_MM = 4.0  # the ring (radius 26 mm) fills most of the picture
RING_DOT = 5.0
CENTRE_DOT = 4.5


def _positions() -> list[tuple[float, float, float]]:
    """(x, y, radius) of every LED, D1 to D36 at the positions of the board: the ring first, then
    the centre."""
    centre = SIZE / 2
    leds = layout.led_positions()
    return [
        (centre + x * PX_PER_MM, centre + y * PX_PER_MM, RING_DOT if i < RING_LEDS else CENTRE_DOT)
        for i, (x, y) in enumerate(leds)
    ]


POSITIONS = _positions()


def frame(look: Look, index: int) -> Image.Image:
    """One picture of the ring for the look at the given frame index."""
    image = Image.new("RGB", (SIZE, SIZE), BACKGROUND)
    draw = ImageDraw.Draw(image)
    lit = hex_to_rgb(look.colour)
    levels = []
    for led in range(len(POSITIONS)):
        if led < RING_LEDS:
            levels.append(led_level(look.pattern, index, led))
        else:  # the centre LEDs take part only in steady and pulse
            pattern = "steady" if look.pattern == "rotate" else look.pattern
            levels.append(led_level(pattern, index, led))
    for (x, y, radius), level in zip(POSITIONS, levels, strict=True):
        halo = mix(BACKGROUND, lit, GLOW * level)
        draw.ellipse((x - radius - 6, y - radius - 6, x + radius + 6, y + radius + 6), fill=halo)
    for (x, y, radius), level in zip(POSITIONS, levels, strict=True):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=mix(OFF, lit, level))
    return image


def render(look: Look) -> list[Image.Image]:
    return [frame(look, i) for i in range(frame_count(look.pattern))]


def generate(out: Path = OUT) -> list[Path]:
    """Write one GIF per look into `out`. Returns the paths written."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for look in LOOKS:
        frames = render(look)
        path = out / f"{look.name}.gif"
        frames[0].save(
            path,
            save_all=True,
            append_images=frames[1:],
            duration=frame_ms(look.pattern),
            loop=0,
        )
        written.append(path)
    return written


if __name__ == "__main__":
    for path in generate():
        print(path)
