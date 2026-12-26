# SPDX-License-Identifier: Apache-2.0
"""Tests for u7_thermal.py (HW-020 criteria 5, 6 and 7; ADR-0043).

The tests check the arithmetic against hand calculations and the shape of the model. They do not
check the datasheet figures.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import u7_thermal as t  # noqa: E402


def test_ron_goes_through_the_datasheet_rows_and_is_clamped_below_25_degc():
    assert t.ron_ohm(25.0) == pytest.approx(0.070)
    assert t.ron_ohm(55.0) == pytest.approx(0.080)
    assert t.ron_ohm(85.0) == pytest.approx(0.090)
    assert t.ron_ohm(125.0) == pytest.approx(0.099)
    assert t.ron_ohm(-40.0) == pytest.approx(0.070)


def test_junction_temperature_matches_a_hand_calculation():
    # 1.76 A, 70 degC, 99 mohm: P = 0.3067 W; rise 66.5 x 0.3067 = 20.4 K
    assert t.junction_c(1.76, 70.0, ron=lambda _tj: 0.099) == pytest.approx(90.4, abs=0.05)


def test_junction_temperature_rises_with_current_and_with_ambient():
    assert t.junction_c(1.76, 35.0) > t.junction_c(1.35, 35.0)
    assert t.junction_c(1.35, 70.0) > t.junction_c(1.35, 35.0)


def test_pass_means_ten_kelvin_below_the_thermal_stop():
    assert t.passes(125.0) and not t.passes(125.1)


def test_highest_ambient_is_consistent_with_the_pass_rule():
    ta = t.max_ambient_c(1.76)
    assert t.passes(t.junction_c(1.76, ta)) and not t.passes(t.junction_c(1.76, ta + 0.5))


def test_the_whole_table_passes_up_to_the_highest_limit():
    # the old part failed at its highest limit and 70 degC (12-OB-4)
    rows = t.table()
    assert {r["ambient_c"] for r in rows} >= {-40.0, 70.0}
    assert {r["current_a"] for r in rows} >= {1.35, 1.76}
    assert all(r["passes"] for r in rows)


def test_clamp_state_by_hand():
    # 6.0 V in, 5.25 V out, 1.35 A: P = 1.0125 W; rise 67.3 K
    assert t.clamp_junction_c(6.0, 1.35, 25.0) == pytest.approx(92.3, abs=0.1)
    # below the clamp voltage the switch is on
    assert t.clamp_junction_c(5.0, 1.35, 25.0) == t.junction_c(1.35, 25.0)


def test_the_clamp_passes_for_each_usb_voltage_at_70_degc():
    assert t.max_input_v(1.35, 70.0) > 5.5
    assert t.passes(t.clamp_junction_c(5.5, 1.76, 70.0))
    assert t.passes(t.clamp_junction_c(t.max_input_v(1.35, 70.0) - 0.01, 1.35, 70.0))


def test_a_supply_that_is_too_high_does_not_pass():
    assert not t.passes(t.clamp_junction_c(6.5, 1.35, 70.0))


def test_voltage_drop_of_the_switch():
    assert t.drop_mv(1.35, 0.099) == pytest.approx(133.65, abs=0.01)
