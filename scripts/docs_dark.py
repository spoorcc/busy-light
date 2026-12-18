# SPDX-License-Identifier: Apache-2.0
"""Colours of the stored schematic sheets for the documentation site, light and dark (SYS-054).

The sheets are exports of KiCad: ink of a few fixed colours on white. Each pixel is sorted by hue
into the
kind of ink it belongs to (wire, part outline, text, note, heading, part body), and the kind is
drawn in the
colour that the site uses for the same job: the wires in the teal of the live circuits, the parts
in their
grey, the text in the text colour of the theme. The strength of the ink (the antialiasing) is kept.
Placement and text are not changed. This is a re-colouring of the export, not a KiCad colour theme.
"""

from __future__ import annotations

import colorsys
from pathlib import Path
from typing import NamedTuple, TypeGuard

from PIL import Image

RGB = tuple[int, int, int]
MAX_COLOURS = 1 << 20
NEUTRAL = 12  # a pixel with a smaller spread between its channels is black text
BODY_FILL = 194  # blue channel of the pale yellow of the KiCad part bodies


class Palette(NamedTuple):
    paper: RGB  # the background of the live circuits (lab.js, COLOURS)
    text: RGB  # black text of KiCad: net names
    label: RGB  # teal text of KiCad: references, values, power names
    wire: RGB  # green lines
    part: RGB  # red outlines and pin numbers
    note: RGB  # purple notes
    heading: RGB  # blue headings and the sheet border
    body: RGB  # the pale yellow of the part bodies


def _hex(value: str) -> RGB:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


# Site colours: custom.css and conf.py (text, muted, banner text, surface), lab.js (paper, wire,
# part)
DARK = Palette(
    paper=_hex("#171A1F"),
    text=_hex("#F4F3EE"),
    label=_hex("#F4F3EE"),
    wire=_hex("#5FBDB8"),
    part=_hex("#9AA0A8"),
    note=_hex("#B4B7BC"),
    heading=_hex("#F6D48B"),
    body=_hex("#1F242A"),
)
LIGHT = Palette(
    paper=_hex("#FFFFFF"),
    text=_hex("#1B1E23"),
    label=_hex("#1B1E23"),
    wire=_hex("#1F7A76"),
    part=_hex("#6B7078"),
    note=_hex("#55585E"),
    heading=_hex("#8A5A00"),
    body=_hex("#EFEDE7"),
)


def _is_rgb(value: object) -> TypeGuard[RGB]:
    return isinstance(value, tuple) and len(value) == len(DARK.paper)  # an RGB triple


def _mix(paper: RGB, ink: RGB, amount: float) -> RGB:
    amount = max(0.0, min(1.0, amount))
    r, g, b = (round(p + (i - p) * amount) for p, i in zip(paper, ink, strict=True))
    return r, g, b


def kind_of(hue: float) -> str:
    """The ink of KiCad that has this hue (0 to 1): red parts, green wires, teal labels, blue
    headings, purple notes."""
    if hue < 0.06 or hue >= 0.90:  # noqa: PLR2004
        return "part"
    if 0.25 <= hue < 0.42:  # noqa: PLR2004
        return "wire"
    if 0.42 <= hue < 0.56:  # noqa: PLR2004
        return "label"
    if 0.56 <= hue < 0.75:  # noqa: PLR2004
        return "heading"
    return "note"


def recolour_pixel(rgb: RGB, palette: Palette) -> RGB:
    low, high = min(rgb), max(rgb)
    hue = colorsys.rgb_to_hls(*(c / 255 for c in rgb))[0]
    if high - low < NEUTRAL:
        return _mix(palette.paper, palette.text, (255 - sum(rgb) / 3) / 255)
    if 0.10 <= hue <= 0.22 and high >= 240 and low >= 150:  # noqa: PLR2004  (the pale yellow of a body)
        return _mix(palette.paper, palette.body, (255 - low) / (255 - BODY_FILL))
    ink: RGB = getattr(palette, kind_of(hue))
    return _mix(
        palette.paper, ink, (255 - low) / 255
    )  # the ink coverage: its smallest channel is 0


def recolour(source: Path, target: Path, palette: Palette) -> None:
    image = Image.open(source).convert("RGB")
    colours = image.getcolors(MAX_COLOURS)
    if colours is None:
        raise ValueError(f"{source}: more than {MAX_COLOURS} colours")
    table = {rgb: recolour_pixel(rgb, palette) for _count, rgb in colours if _is_rgb(rgb)}
    raw = image.tobytes()
    pixels = zip(raw[0::3], raw[1::3], raw[2::3], strict=True)
    out = Image.frombytes("RGB", image.size, bytes(v for p in pixels for v in table[p]))
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target, optimize=True)
