# SPDX-License-Identifier: Apache-2.0
"""Tests for detour_excess.py (plan 23, C): the excess of a net that RQ-05 flags."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import detour_excess as d  # noqa: E402

BOARD = """(kicad_pcb (version 20260206) (generator "t")
(layers (0 "F.Cu" signal) (31 "B.Cu" signal))
(footprint "X" (layer "F.Cu") (at 0 0) (property "Reference" "R1")
  (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu") (net "SIG")))
(footprint "X" (layer "F.Cu") (at 10 0) (property "Reference" "R2")
  (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu") (net "SIG")))
(segment (start 0 0) (end 0 5) (width 0.15) (layer "F.Cu") (net "SIG") (uuid "00000000-0000-0000-0000-000000000001"))
(segment (start 0 5) (end 10 5) (width 0.15) (layer "F.Cu") (net "SIG") (uuid "00000000-0000-0000-0000-000000000002"))
(segment (start 10 5) (end 10 0) (width 0.15) (layer "F.Cu") (net "SIG") (uuid "00000000-0000-0000-0000-000000000003"))
)
"""


def test_the_excess_is_routed_length_minus_pad_distance(tmp_path):
    f = tmp_path / "b.kicad_pcb"
    f.write_text(BOARD, encoding="utf-8")
    items = d.flagged(f)
    assert len(items) == 1 and items[0]["net"] == "SIG"
    assert (
        items[0]["pad_distance_mm"] == 10.0
        and items[0]["routed_mm"] == 20.0
        and items[0]["excess_mm"] == 10.0
    )
