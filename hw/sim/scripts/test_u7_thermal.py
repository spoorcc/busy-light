# SPDX-License-Identifier: Apache-2.0
"""Tests for u7_thermal.py (plan 13 S1; HW-020 criteria 5, 6 and 7).

The tests check the arithmetic against hand calculations and the shape of the model. They do not
check the datasheet figures.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import u7_thermal as t  # noqa: E402


def test_ron_follows_the_two_datasheet_rows_and_is_clamped_below_25_degc():
    assert t.ron_ohm(25.0) == pytest.approx(0.095)
    assert t.ron_ohm(125.0) == pytest.approx(0.135)
    assert t.ron_ohm(75.0) == pytest.approx(0.115)  # straight line between the two rows
    assert t.ron_ohm(-40.0) == pytest.approx(0.095)  # not extrapolated down


def test_junction_temperature_matches_a_hand_calculation():
    # 1.72 A, 35 degC, RON 135 mohm: P = 1.72^2 x 0.135 = 0.3994 W; rise 182.6 x 0.3994 = 72.9
    # K; F17 states about 108 degC.
    tj = t.junction_c(1.72, 35.0, ron=lambda _tj: 0.135)
    assert tj == pytest.approx(35.0 + 182.6 * 1.72**2 * 0.135, abs=1e-6)
    assert tj == pytest.approx(108.0, abs=1.0)


def test_with_85_mohm_the_rise_is_about_46_k_as_in_f17():
    tj = t.junction_c(1.72, 35.0, ron=lambda _tj: 0.085)
    assert tj - 35.0 == pytest.approx(46.0, abs=1.0)


def test_self_heating_with_a_temperature_dependent_ron_converges_above_the_fixed_point():
    fixed_25 = 35.0 + t.RTH_JA_C_PER_W * 1.72**2 * 0.095
    assert t.junction_c(1.72, 35.0) > fixed_25


def test_junction_temperature_rises_with_current_and_with_ambient():
    assert t.junction_c(1.72, 35.0) > t.junction_c(1.35, 35.0)
    assert t.junction_c(1.35, 70.0) > t.junction_c(1.35, 35.0)


def test_pass_means_ten_kelvin_below_the_shutdown_threshold():
    assert t.TSD_C - t.MARGIN_K == 125.0
    assert t.passes(125.0) and not t.passes(125.1)


def test_highest_ambient_that_passes_is_consistent_with_the_pass_rule():
    ta = t.max_ambient_c(1.72)
    assert t.passes(t.junction_c(1.72, ta))
    assert not t.passes(t.junction_c(1.72, ta + 0.5))


def test_the_limit_maximum_fails_at_70_degc_and_the_firmware_maximum_does_not():
    # reported to the owner (12-OB-4): at the bracket maximum and 70 degC ambient U7 is above
    # its shutdown threshold
    assert not t.passes(t.junction_c(1.72, 70.0))
    assert t.junction_c(1.72, 70.0) > t.TSD_C
    assert t.passes(t.junction_c(1.35, 70.0))
    assert t.max_ambient_c(1.72) < 70.0 < t.max_ambient_c(1.35)


def test_excursion_over_the_recommended_row_is_zero_inside_it_and_positive_above_it():
    assert t.current_over_row_a(1.5) == 0.0
    assert t.current_over_row_a(1.72) == pytest.approx(0.22)
    assert t.tj_over_row_k(t.junction_c(1.72, 55.0)) > 0.0
    assert (
        t.tj_over_row_k(t.junction_c(1.72, 35.0)) == 0.0
    )  # 103.2 degC with the rising RON: just inside the 105 degC row
    assert t.tj_over_row_k(100.0) == 0.0


def test_voltage_drop_of_the_switch():
    assert t.drop_mv(1.72, 0.135) == pytest.approx(232.2, abs=0.1)
    assert t.drop_mv(1.35, 0.095) == pytest.approx(128.25, abs=0.1)


def test_table_covers_the_required_ambient_range_and_both_limit_ends():
    rows = t.table()
    ambients = sorted({r["ambient_c"] for r in rows})
    assert ambients[0] == -40.0 and ambients[-1] == 70.0
    currents = {r["current_a"] for r in rows}
    assert {1.35, 1.72} <= currents
    assert all("tj_c" in r and "passes" in r for r in rows)
