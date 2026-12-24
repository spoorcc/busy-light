# SPDX-License-Identifier: Apache-2.0
"""Tests for input_protection.py: hand-calculated values, datasheet table points, limiting cases."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import input_protection as h  # noqa: E402


def test_branch_power_by_hand():
    r, z = h.branch_w(20.0)
    assert r == pytest.approx(14.9**2 / 470)
    assert z == pytest.approx(14.9 / 470 * 5.1)
    assert h.branch_w(5.0) == (0.0, 0.0)


def test_supply_branch_is_overloaded_from_12_v():
    assert h.branch_w(9.0)[0] < h.R_SU1_W < h.branch_w(12.0)[0]


def test_tvs1_is_quiet_at_the_normal_supply_and_not_at_12_v():
    assert h.tvs1_w(5.5) == (0.0, 0.0)
    assert h.tvs1_w(12.0) == pytest.approx((16.5, 36.0))


def test_no_fuse_carries_the_limit_and_opens_at_3_a():
    rated = h.fuse_rating_for(h.HW020_MAX_A)
    assert rated == pytest.approx(2.457, abs=0.001)
    assert h.fuse_verdict(2.5, h.SOURCE_A) == "holds for more than 1 h"
    assert h.fuse_verdict(2.0, h.SOURCE_A) == "no promise"
    assert h.fuse_verdict(1.5, h.SOURCE_A) == "opens in 5 s"


@pytest.mark.parametrize(
    ("r_kohm", "low", "high"), [(33, 2.773, 3.127), (56, 1.620, 1.860), (80.6, 1.110, 1.300)]
)
def test_tps25200_equation_is_near_the_datasheet_table(r_kohm, low, high):
    lo, hi = h.limit_tps25200(r_kohm, 0.0)
    assert lo == pytest.approx(low, abs=0.015)
    assert hi == pytest.approx(high, abs=0.015)


def test_tps25947_equation_is_near_the_datasheet_table():
    lo, hi = h.limit_tps25947(1650, 0.0)
    assert lo == pytest.approx(1.800, abs=0.03)
    assert hi == pytest.approx(2.200, abs=0.03)


def test_no_candidate_fits_the_bracket_of_hw_020():
    """E96 and E192 values near the middle: each range leaves [1.45, 1.72] A by some mA."""
    for r in (60.4, 61.2, 61.9):
        lo, hi = h.limit_tps25200(r)
        assert lo < h.HW020_MIN_A or hi > h.HW020_MAX_A
    for r in range(1900, 2400, 5):
        lo, hi = h.limit_tps25947(r)
        assert lo < h.HW020_MIN_A or hi > h.HW020_MAX_A


def test_the_recommended_resistor_keeps_the_led_budget():
    lo, hi = h.limit_tps25947(2100)
    assert lo > h.BUDGET_A
    assert hi < 1.8


def test_ring_limits():
    assert h.ring_peak(5.0, 1.0, 2.0, 1e-9) == pytest.approx(10.0)
    assert h.ring_peak(5.0, 1.0, 1.0, 5.0) == pytest.approx(5.0)
    assert h.ring_peak(5.0, 1.0, 2.0, 0.1) > h.ring_peak(5.0, 1.0, 2.0, 0.3)
