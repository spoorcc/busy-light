# SPDX-License-Identifier: Apache-2.0
"""Tests for ampacity.py (plan 13 S1; HW-020 criterion on tracks and connector at the bracket
maximum).

Hand calculation (IPC-2221, external layer, 35 um copper, 10 K rise): a 0.6 mm track is 23.622 mil
wide and 1.378 mil thick,
so A = 32.55 mil^2; A^0.725 = 12.49; I = 0.048 x 10^0.44 x 12.49 = 0.048 x 2.7542 x 12.49 = 1.651 A.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import ampacity as a  # noqa: E402

BOARD_SNIPPET = """
(kicad_pcb
\t(segment
\t\t(start 1 1)
\t\t(end 5 1)
\t\t(width 0.6)
\t\t(layer "F.Cu")
\t\t(net "VBUS")
\t\t(uuid "a")
\t)
\t(segment
\t\t(start 5 1)
\t\t(end 5 4)
\t\t(width 0.25)
\t\t(layer "B.Cu")
\t\t(net "VBUS")
\t\t(uuid "b")
\t)
\t(segment
\t\t(start 0 0)
\t\t(end 3 0)
\t\t(width 0.3)
\t\t(layer "In2.Cu")
\t\t(net "+3V3")
\t\t(uuid "c")
\t)
\t(via
\t\t(at 5 4)
\t\t(size 0.6)
\t\t(drill 0.3)
\t\t(layers "F.Cu" "B.Cu")
\t\t(net "VBUS")
\t\t(uuid "d")
\t)
)
"""


def test_current_of_a_0p6_mm_outer_track_matches_the_hand_calculation():
    assert a.current_a(0.6) == pytest.approx(1.651, abs=0.005)


def test_width_for_1p72_a_is_about_0p634_mm_and_0p56_mm_for_the_old_1p577_a():
    assert a.width_mm(1.72) == pytest.approx(0.634, abs=0.003)
    assert a.width_mm(1.577) == pytest.approx(
        0.56, abs=0.005
    )  # the figure in pcb_rules.py for the HW-010 top step


def test_width_and_current_are_inverse():
    for i in (0.3, 1.0, 1.72, 3.0):
        assert a.current_a(a.width_mm(i)) == pytest.approx(i, rel=1e-9)


def test_rise_of_a_0p6_mm_track_at_1p72_a_is_about_11_k():
    assert a.rise_k(1.72, 0.6) == pytest.approx(10.97, abs=0.1)
    assert a.rise_k(a.current_a(0.6), 0.6) == pytest.approx(10.0, abs=1e-6)


def test_internal_layer_carries_half_the_current_of_an_external_layer_of_the_same_copper():
    assert a.current_a(0.6, copper_um=35.0, internal=True) == pytest.approx(
        0.5 * a.current_a(0.6, copper_um=35.0)
    )


def test_thinner_copper_and_lower_rise_lower_the_current():
    assert a.current_a(0.6, copper_um=17.5) < a.current_a(0.6)
    assert a.current_a(0.6, rise_k=5.0) < a.current_a(0.6)


def test_parse_tracks_reads_width_layer_and_net_and_ignores_vias():
    tracks = a.parse_tracks(BOARD_SNIPPET)
    assert [(t["net"], t["layer"], t["width_mm"]) for t in tracks] == [
        ("VBUS", "F.Cu", 0.6),
        ("VBUS", "B.Cu", 0.25),
        ("+3V3", "In2.Cu", 0.3),
    ]
    assert tracks[0]["length_mm"] == pytest.approx(4.0)
    assert tracks[1]["length_mm"] == pytest.approx(3.0)


def test_check_net_reports_the_narrow_segments_of_a_net_at_a_current():
    res = a.check_net(a.parse_tracks(BOARD_SNIPPET), "VBUS", 1.72)
    assert res["segments"] == 2
    assert res["min_width_mm"] == 0.25
    assert res["required_width_mm"] == pytest.approx(0.634, abs=0.003)
    assert res["narrow_count"] == 2  # 0.6 mm is below 0.634 mm and 0.25 mm is below it too
    assert res["narrow_length_mm"] == pytest.approx(7.0)
    assert res["ok"] is False
    assert res["by_width"] == {
        "0.25": {"segments": 1, "length_mm": 3.0},
        "0.6": {"segments": 1, "length_mm": 4.0},
    }
    assert (
        a.check_net(a.parse_tracks(BOARD_SNIPPET), "VBUS", 1.0)["narrow_count"] == 1
    )  # 1.0 A needs about 0.31 mm


def test_a_net_with_no_tracks_is_reported_not_passed():
    res = a.check_net(a.parse_tracks(BOARD_SNIPPET), "NOPE", 1.0)
    assert res["segments"] == 0 and res["ok"] is None


def test_internal_layer_segments_need_a_wider_track_for_the_same_current():
    res = a.check_net(a.parse_tracks(BOARD_SNIPPET), "+3V3", 0.3)
    assert res["required_width_mm"] > a.width_mm(
        0.3
    )  # In2.Cu: half the current per area and 15.2 um copper


def test_connector_margin_uses_the_evidence_rating():
    assert a.connector_margin(1.72, 5.0) == pytest.approx(5.0 / 1.72)
    assert a.connector_margin(1.72, 1.0) < 1.0


def test_stored_connector_rating_is_read_from_the_evidence_file():
    assert a.connector_rating_a() == 5.0
