"""Tests for bulk_cap_bounds.py (HW-014, HW-020; plan 13 S1): the bound arithmetic only, not the
assumptions."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import bulk_cap_bounds as b  # noqa: E402

PROPOSED_UPPER_BOUND = 100e-6  # F, the bracket of the analysis
R_ILIM1_K = 61.9  # kohm, HW-020


def test_lowest_limit_is_the_minimum_of_the_chosen_resistor():
    assert b.R_ILIM1 == R_ILIM1_K
    # 61.9 x 1.015 = 62.83 kohm: 97399 / 62.83^1.015 - 30 = 1427 mA
    assert b.i_limit_min() * 1000 == pytest.approx(1427, abs=1)


def test_deglitch_bound_c_max_by_hand():
    # (2.5 ms x (1.427 - 0.10) A - 10 uF x 3.3 V) / 5.5 V = (3317 - 33) uC / 5.5 V = 597 uF
    assert b.c_max() == pytest.approx(597e-6, rel=0.005)


def test_deglitch_bound_no_longer_binds_the_100_uf_bracket():
    assert b.c_max() > PROPOSED_UPPER_BOUND
    assert (
        b.c_max(c_3v3=22e-6) > PROPOSED_UPPER_BOUND
    )  # RV-013 finding 8 broke the bracket at the old 504 mA limit


def test_time_in_limit_is_the_inverse_of_c_max():
    assert b.time_in_limit(b.c_max()) == pytest.approx(b.T_DEGLITCH_MIN * b.DEGLITCH_MARGIN)


def test_more_3v3_capacitance_or_start_load_lowers_the_maximum():
    assert b.c_max(c_3v3=22e-6) < b.c_max()
    assert b.c_max(i_start=0.2) < b.c_max(i_start=0.1)


def test_no_budget_raises():
    with pytest.raises(ValueError):
        b.c_max(i_start=1.5)  # at or above the minimum limit
    with pytest.raises(ValueError):
        b.c_max(c_3v3=2e-3)  # the 3V3 charge alone uses the time


def test_soft_start_slew_rate_by_hand():
    # 10 to 90 % of 5.0 V is 4.0 V in 1.025 ms: 3902.4 V/s
    assert b.dv_dt() == pytest.approx(3902.4, rel=1e-3)


def test_inrush_on_the_source_side_by_hand():
    # (100 uF + 10 uF) x 3902.4 V/s + 0.10 A = 0.429 + 0.100 = 0.529 A
    assert b.inrush_a(100e-6) == pytest.approx(0.529, abs=1e-3)
    assert b.inrush_a(20e-6) == pytest.approx(30e-6 * 3902.4 + 0.1, rel=1e-4)


def test_source_side_bound_is_a_little_below_the_bracket_at_the_assumed_slew_rate():
    # 0.4 A / 3902.4 V/s - 10 uF = 92.5 uF: the populated 20 uF have margin, a full 100 uF have not
    assert b.c_max_source() == pytest.approx(92.5e-6, rel=0.005)
    assert b.c_max_source() > 4 * 20e-6
    assert b.inrush_a(b.c_max_source()) == pytest.approx(b.I_SOURCE_DEFAULT, abs=1e-6)


def test_a_steeper_slew_rate_lowers_the_source_side_bound_below_100_uf():
    # the full 5 V in 1.1 ms (4545 V/s): 88 uF - 10 uF = 78 uF
    steep = b.c_max_source(dvdt=5.0 / 1.1e-3)
    assert steep == pytest.approx(78e-6, rel=0.01)
    assert steep < PROPOSED_UPPER_BOUND


def test_source_side_bound_raises_without_headroom():
    with pytest.raises(ValueError):
        b.c_max_source(i_source=0.1)  # the start load alone uses the source
