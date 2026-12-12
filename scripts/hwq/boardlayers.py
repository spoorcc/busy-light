# SPDX-License-Identifier: Apache-2.0
"""Copper layer count of a KiCad board file (plan 22 S3 item 8).

The waiver profile of the strict DRC is `stitched-<n>l`.

Usage: python3 -I scripts/hwq/boardlayers.py <board.kicad_pcb>
Prints 2 or 4; exit 2 for any other count or an unreadable file. The count is read from the
`(layers ...)` block of the board text (the entries `(<n> "<name>.Cu" signal|power|mixed|jumper)`);
no pcbnew, so it runs on the host and in CI.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

COPPER_ENTRY = re.compile(r'^\s*\(\d+ "(?:F|B|In\d+)\.Cu" (?:signal|power|mixed|jumper)', re.M)
SUPPORTED = (2, 4)


def copper_layers(text: str) -> int:
    """Number of copper layers in the text of a board file."""
    return len(COPPER_ENTRY.findall(text))


def profile_name(layers: int) -> str:
    """The waiver profile name of the strict DRC for a board of `layers` copper layers."""
    return f"stitched-{layers}l"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        n = copper_layers(Path(argv[0]).read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"boardlayers: cannot read {argv[0]}: {exc}", file=sys.stderr)
        return 2
    if n not in SUPPORTED:
        print(f"boardlayers: {argv[0]} has {n} copper layers (2 or 4 expected)", file=sys.stderr)
        return 2
    print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
