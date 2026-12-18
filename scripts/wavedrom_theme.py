#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Apply the project theme to a WaveDrom SVG, in place.

wavedrom-cli has no theme option, and its built-in skin uses Helvetica, black hairlines and blue
labels.
This script swaps the embedded stylesheet for one in the colours and font of the other diagrams
(Mermaid init line, PlantUML skinparams) and adds a margin so thick strokes are not clipped.
The wave geometry stays exactly as WaveDrom made it. Run by scripts/build_diagrams.sh.
Usage: wavedrom_theme.py FILE.svg
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

_ARGS = 2
_MARGIN = 10

INK = "#1B1E23"
MUTED = "#55585E"
LINE = "#308C89"
GRID = "#D9D6CC"
FONT = "'Noto Sans', sans-serif"

STYLE = (
    f"text{{font-family:{FONT};font-size:15px;font-style:normal;font-weight:normal;fill:{INK};fill-opacity:1}}"
    f".info{{fill:{INK}}}"
    f".muted{{fill:{MUTED}}}"
    # wave lines and the break marks
    f".s1,.s4{{fill:none;stroke:{LINE};stroke-width:3;stroke-linecap:round;stroke-linejoin:round}}"
    f".s2{{fill:none;stroke:{LINE};stroke-width:1.5;stroke-linecap:round}}"
    f".s3{{fill:none;stroke:{LINE};stroke-width:3;stroke-linecap:round;stroke-dasharray:1,6}}"
    ".s5,.s7{fill:#fff;stroke:none}"
    f".s6{{fill:{INK};stroke:none}}"
)

_STYLE_BLOCK = re.compile(r"<style type=\"text/css\">.*?</style>", re.S)
_GRID = re.compile(r"stroke:#888;stroke-width:0\.5;stroke-dasharray:1,3")
_ROOT = re.compile(
    r'(<svg [^>]*?)height="(\d+)"([^>]*?)width="(\d+)"([^>]*?)viewBox="0 0 (\d+) (\d+)"'
)
_BACKGROUND = re.compile(r'<rect width="(\d+)" height="(\d+)" style="stroke:none;fill:white"/>')


def theme(svg: str) -> str:
    """Return the SVG text with the project stylesheet, grid colour and margin applied."""
    svg = _STYLE_BLOCK.sub(f'<style type="text/css">{STYLE}</style>', svg, count=1)
    svg = _GRID.sub(f"stroke:{GRID};stroke-width:1;stroke-dasharray:2,5", svg)
    pad = 2 * _MARGIN

    def root(m: re.Match[str]) -> str:
        height, width = int(m.group(2)) + pad, int(m.group(4)) + pad
        return (
            f'{m.group(1)}height="{height}"{m.group(3)}width="{width}"{m.group(5)}'
            f'viewBox="{-_MARGIN} {-_MARGIN} {width} {height}"'
        )

    svg = _ROOT.sub(root, svg, count=1)
    return _BACKGROUND.sub(
        lambda m: (
            f'<rect x="{-_MARGIN}" y="{-_MARGIN}" width="{int(m.group(1)) + pad}" '
            f'height="{int(m.group(2)) + pad}" style="stroke:none;fill:white"/>'
        ),
        svg,
        count=1,
    )


def main(argv: list[str]) -> int:
    if len(argv) != _ARGS:
        print("usage: wavedrom_theme.py FILE.svg", file=sys.stderr)
        return 2
    path = Path(argv[1])
    path.write_text(theme(path.read_text(encoding="utf-8")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
