# SPDX-License-Identifier: Apache-2.0
"""Numbers of the quality rules (plan 12).

`docs/standards/hw-quality-rules.md` lists the same numbers; a test keeps them equal. Every number
is a project choice (no fabricator or standard demands it). Change a number here and in the
standard together.
"""

from __future__ import annotations

from dataclasses import dataclass, field


def _floors() -> dict[str, float]:
    return {
        "min_clearance": 0.15,
        "min_track_width": 0.15,
        "min_via_diameter": 0.6,
        "min_via_annular_width": 0.15,
        "min_hole_to_hole": 0.45,
        "min_hole_clearance": 0.25,
        "min_copper_edge_clearance": 0.3,
        "min_silk_clearance": 0.15,
        "min_text_height": 1.0,
        "min_text_thickness": 0.15,
        "min_through_hole_diameter": 0.3,
    }


@dataclass(frozen=True)
class Thresholds:
    function_min_len: int = 20
    function_max_len: int = 80
    min_font_mm: float = 1.27
    max_parts_per_block: int = 40
    title_band_mm: float = 6.0
    text_overlap_shrink_mm: float = 0.1
    body_overlap_shrink_mm: float = 0.1
    wire_body_shrink_mm: float = 0.3
    char_width_factor: float = 0.85
    neck_max_mm: float = 0.6
    angle_tol_deg: float = 0.5
    jog_max_mm: float = 0.3
    acute_min_deg: float = 90.0
    collinear_min_deg: float = 179.9
    detour_ratio: float = 1.5
    detour_min_dist_mm: float = 3.0
    skew_max_mm: float = 0.5
    protection_max_mm: float = 10.0
    node_tol_mm: float = 0.05
    preferred_track_mm: float = 0.2
    preferred_neck_max_mm: float = 1.0
    pair_gap_max_mm: float = 0.25
    pair_coupled_min: float = 0.8
    decoupling_max_mm: float = 4.0
    small_cap_max_nf: float = 100.0
    pad_detour_min_mm: float = 1.0
    floors: dict[str, float] = field(default_factory=_floors)


DEFAULT = Thresholds()
