# SPDX-License-Identifier: Apache-2.0
"""Tests for tvs_compare.py: the datasheet points and the verdicts of the analysis of 2026-12-20."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import tvs_compare as t  # noqa: E402


def test_clamp_line_by_hand():
    pts = t.TVS1["PESD5V0S1BA (stored, C19224)"][0]
    assert t.clamp(pts, 1.0) == 10.0
    assert t.clamp(pts, 12.0) == 14.0
    assert t.clamp(pts, 6.5) == pytest.approx(10.0 + 4.0 * 5.5 / 11.0)


def test_single_point_is_an_upper_bound():
    assert t.clamp([(20.0, 14.0), (25.0, 16.0)], 5.0) == 14.0


def test_the_stored_tvs1_is_at_its_current_rating_in_the_s1_surge():
    pts, ipp, _ = t.TVS1["PESD5V0S1BA (stored, C19224)"]
    i, v = t.operating_point(pts, t.S1_PEAK)
    assert i / ipp > 0.9
    assert v < t.S1_PEAK


def test_h5vhd3bc_keeps_the_clamp_and_has_room():
    pts, ipp, _ = t.TVS1["H5VHD3BC (C20615804)"]
    i, v = t.operating_point(pts, t.S1_PEAK)
    assert v <= 14.0
    assert i / ipp < 0.5


def test_h5vld3b_exceeds_its_rated_current_in_the_s1_surge():
    pts, ipp, _ = t.TVS1["H5VLD3B (C20615805)"]
    i, _ = t.operating_point(pts, t.S1_PEAK)
    assert i > ipp


def test_tvs2_candidates_stay_inside_their_current_rating():
    for name, (pts, ipp, _) in t.TVS2.items():
        i, _ = t.operating_point(pts, t.S1_PEAK)
        assert i < ipp, name
