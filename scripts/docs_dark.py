# SPDX-License-Identifier: Apache-2.0
"""Dark variant of the stored schematic sheets for the dark theme of the documentation site (SYS-054).

The sheets are exports of KiCad on white. This script turns the lightness of every pixel round and keeps hue
and saturation: the paper becomes the colour of a dark card, black text becomes light, and the yellow part
bodies become dark. Placement, lines and text are not changed. It is a re-colouring of the export, not a
KiCad export with a dark colour theme.
"""

from __future__ import annotations

import colorsys
from pathlib import Path

from PIL import Image

PAPER = (0x17, 0x1A, 0x1F)  # the dark background of the live circuits (lab.js, COLOURS.dark.background)
TEAL = (0x5F, 0xBD, 0xB8)  # the positive colour of the live circuits: wires
MAX_COLOURS = 1 << 20
GREY = 0.02  # below this saturation a pixel has no hue of its own
YELLOW = (0.10, 0.22)  # hue range (0 to 1) of the part body fill
BODY_LIGHT = 0.6  # the body fill is light; dark yellow-ish pixels are ink or antialiasing
BODY_SAT = 0.18
BLUE = (0.55, 0.75)
GREEN = (0.25, 0.42)  # KiCad wires
BLUE_LIGHT = 0.78
BLUE_SAT = 0.75


def dark_pixel(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    hue, light, sat = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    paper_hue, paper_light, _ = colorsys.rgb_to_hls(*(c / 255 for c in PAPER))
    # white (1.0) lands on the paper, black (0.0) on 0.92: lightness is turned round inside that range
    new_light = paper_light + (1 - light) * (0.92 - paper_light)
    if sat < GREY:  # grey: the paper tint towards the ink colour
        mix = 1 - light
        return tuple(round(p + (255 * 0.92 - p) * mix) for p in PAPER)  # type: ignore[return-value]
    if YELLOW[0] <= hue <= YELLOW[1] and light > BODY_LIGHT:
        # the light yellow of the part bodies: a faint slate fill a little lighter than the paper
        hue, sat = paper_hue, BODY_SAT
    elif GREEN[0] <= hue <= GREEN[1]:
        # wires take the teal of the live circuits, so a schematic and a circuit on one page look alike
        hue, new_light, sat = colorsys.rgb_to_hls(*(c / 255 for c in TEAL))
    elif BLUE[0] <= hue <= BLUE[1]:
        # dark blue text and borders would stay dark blue on a dark page: lighter and softer
        new_light, sat = max(new_light, BLUE_LIGHT), min(sat, BLUE_SAT)
    r, g, b = colorsys.hls_to_rgb(hue, new_light, sat)
    return round(r * 255), round(g * 255), round(b * 255)


def darken(source: Path, target: Path) -> None:
    image = Image.open(source).convert("RGB")
    colours = image.getcolors(MAX_COLOURS)
    if colours is None:
        raise ValueError(f"{source}: more than {MAX_COLOURS} colours")
    table = {rgb: dark_pixel(rgb) for _count, rgb in colours}
    raw = image.tobytes()
    pixels = zip(raw[0::3], raw[1::3], raw[2::3], strict=True)
    out = Image.frombytes("RGB", image.size, bytes(v for p in pixels for v in table[p]))
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target, optimize=True)
