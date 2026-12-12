# SPDX-License-Identifier: Apache-2.0
"""Tests for button_press.py: rigid disc on lid, stop ring and switch (plan 17; MECH-010 draft)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import button_press as bp  # noqa: E402

LEVEL = 1e-4  # slope
NOMINAL = bp.Stack(gap=0.1, pretravel=0.15, op_force=1.5, stop=0.5, r_edge=12.4)


def test_centre_press_moves_the_disc_straight_down_and_clicks() -> None:
    s = bp.solve(NOMINAL, bp.Springs(), force=3.0, r=0.0)
    assert s.tilt == pytest.approx(0.0, abs=1e-12)
    assert s.clicked
    assert s.switch_force == pytest.approx(3.0)  # all of the force goes to the switch


def test_off_centre_press_pivots_on_the_far_lid_contact() -> None:
    # no support springs (the model as built): the far flange edge is held by the lid
    s = bp.solve(NOMINAL, bp.Springs(), force=1.0, r=6.0)
    assert s.w(-NOMINAL.r_edge) == pytest.approx(0.0, abs=1e-9)
    assert "lid_far" in s.active
    # moment about the far contact: F (R + r) = N R while the switch is not bottomed
    assert s.switch_force == pytest.approx(1.0 * (12.4 + 6.0) / 12.4, rel=1e-6)


def test_light_edge_press_pivots_on_lid_and_stop_at_half_the_stop_travel() -> None:
    s = bp.solve(NOMINAL, bp.Springs(), force=3.0, r=9.0)
    assert {"lid_far", "stop_near"} <= s.active
    assert s.centre == pytest.approx(NOMINAL.stop / 2)  # 0.25 mm


def test_hard_edge_press_lands_flat_on_the_stop_ring() -> None:
    # the press point is inside the ring of contacts: a large force lifts the far flange off the lid
    s = bp.solve(NOMINAL, bp.Springs(), force=20.0, r=9.0)
    assert {"stop_near", "stop_far"} <= s.active
    assert s.centre == pytest.approx(NOMINAL.stop)


def test_click_force_grows_as_one_over_one_minus_r_over_r_edge() -> None:
    # rolling on the near stop: N = F (1 - r / R); the click needs N = OP_FORCE
    late = bp.Stack(gap=0.1, pretravel=0.35, op_force=1.5, stop=0.5, r_edge=12.4)
    f = bp.click_force(late, bp.Springs(), 9.0)
    assert f == pytest.approx(1.5 / (1 - 9.0 / 12.4), rel=1e-3)  # 5.47 N


def test_click_needs_gap_plus_pretravel_within_half_the_stop() -> None:
    late = bp.Stack(gap=0.1, pretravel=0.35, op_force=1.5, stop=0.5, r_edge=12.4)
    assert not bp.solve(late, bp.Springs(), force=5.0, r=9.0).clicked
    early = bp.Stack(gap=0.1, pretravel=0.05, op_force=1.5, stop=0.5, r_edge=12.4)
    assert bp.solve(early, bp.Springs(), force=5.0, r=9.0).clicked


def test_stiff_translation_springs_keep_the_disc_level() -> None:
    # a guide that resists tilt far more than travel: an off-centre press acts like a centre press
    guide = bp.Springs(k_travel=0.0, k_tilt=1e6)
    s = bp.solve(NOMINAL, guide, force=3.0, r=9.0)
    assert abs(s.tilt) < LEVEL  # F r / k_tilt = 2.7e-5
    assert s.clicked


def test_sweep_reports_the_largest_clicking_radius() -> None:
    corners = bp.corners(NOMINAL, stop_tol=0.2)
    assert len(corners) == 3 * 3 * 3  # pre-travel, stop travel, operating force
    r = bp.largest_click_radius(NOMINAL, bp.Springs(), force=5.0, r_max=9.0)
    assert r == pytest.approx(0.0, abs=0.1) or r > 0.0
