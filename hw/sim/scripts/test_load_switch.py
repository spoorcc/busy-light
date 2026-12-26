# SPDX-License-Identifier: Apache-2.0
"""Tests for load_switch.py (plan 34 step 1; HW-020, HW-021): the arithmetic and the requirement
limits. The datasheet figures and the assumptions are not checked."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import load_switch as ls  # noqa: E402

# SLVSCJ0F, section 5.5: kohm, minimum, typical, maximum in mA
TABLE = (
    (33.0, 2773, 2952, 3127),
    (40.2, 2270, 2423, 2570),
    (56.0, 1620, 1740, 1860),
    (80.6, 1110, 1206, 1300),
    (150.0, 590, 647, 710),
)


@pytest.mark.parametrize(("r", "low", "typ", "high"), TABLE)
def test_the_equations_are_not_better_than_the_table(r, low, typ, high):
    # a window from the equations must not be smaller than the guaranteed one, less 0.5 %
    assert ls.ios_min(r) <= low * 1.005
    assert ls.ios_max(r) >= high * 0.995
    assert ls.ios_nom(r) == pytest.approx(typ, rel=0.01)


def test_window_is_inside_the_requirement_and_above_the_firmware_limit():
    lo, hi = ls.window_ma(ls.R_ILIM1_K, ls.RT_CLASS)
    assert ls.BRACKET_MA[0] <= lo < hi <= ls.BRACKET_MA[1]
    assert lo > ls.I_LOAD_A * 1000


def test_leakage_raises_only_the_highest_limit():
    dry = ls.window_ma(ls.R_ILIM1_K, ls.RT_CLASS)
    wet = ls.window_ma(ls.R_ILIM1_K, ls.RT_CLASS, 0.35e-6)
    assert wet[0] == dry[0] and wet[1] > dry[1]


def test_the_permitted_leakage_puts_the_limit_on_the_edge():
    leak = ls.leak_allowed_a(ls.R_ILIM1_K, ls.RT_CLASS)
    assert ls.window_ma(ls.R_ILIM1_K, ls.RT_CLASS, leak)[1] == pytest.approx(ls.BRACKET_MA[1])
    assert ls.leak_allowed_a(56.0, ls.RT_CLASS) == 0.0


def test_the_band_for_the_measured_resistor_holds_the_new_part():
    low, high = ls.resistor_band_k()
    # a new part: 0.1 % tolerance and 0.5 % for the soldering
    assert low < ls.R_ILIM1_K * 0.994 and high > ls.R_ILIM1_K * 1.006


def test_supply_of_u1_by_hand():
    # 4.75 - 1.35 x (0.0111 + 0.099) = 4.6014; less (100 + 4.7) uA x 222.2 ohm = 23 mV
    assert ls.vdd_u1(4.75) == pytest.approx(4.578, abs=0.001)
    assert ls.vdd_u1(4.75) >= ls.U1_VDD_MIN


def test_permitted_current_of_u1_gives_exactly_its_minimum():
    i = ls.i_u1_allowed(4.75)
    assert ls.vdd_u1(4.75, i_u1=i) == pytest.approx(ls.U1_VDD_MIN)
    assert i > 4 * ls.I_U1_TYP_A


def test_at_the_lowest_usb_voltage_u1_is_below_its_minimum():
    # open point M4 of ADR-0016; reported, not hidden
    assert ls.vdd_u1(4.5) < ls.U1_VDD_MIN


def test_the_threshold_of_u5_by_hand():
    low, nominal, high = ls.threshold_v()
    assert nominal == pytest.approx(0.405 * 10.1)
    assert low < nominal < high
    # a full load does not close the supply-valid level at 4.5 V at the connector
    assert high / (1 + ls.U5_HYS) < ls.vdd_u1(4.5)


def test_levels_at_the_processor():
    assert ls.level_high(100e3, 0.0) == 1.0
    assert ls.cc_low() < ls.VIL
    # a pull-up of 1 Mohm would not be enough at 1 uA
    assert ls.level_high(1e6, 1e-6) < ls.VIH


def test_enable_pin_turns_on_and_stays_inside_its_limit():
    v, i = ls.enable_pin()
    assert v > ls.V_EN_ON
    assert i == pytest.approx(13.0 / 297e3)


def test_a_smaller_hole_carries_less():
    assert ls.via_current_a(0.2) < ls.via_current_a(0.3)
    assert ls.vias_needed(ls.via_current_a() * 2) == 3


def test_every_check_passes_and_main_says_so(capsys):
    assert all(c.ok for c in ls.checks())
    assert ls.main() == 0
    assert "FAIL" not in capsys.readouterr().out


def test_main_fails_with_a_wrong_resistor(monkeypatch, capsys):
    monkeypatch.setattr(ls, "R_ILIM1_K", 56.0)
    assert ls.main() == 1
    assert "FAIL" in capsys.readouterr().out
