# SPDX-License-Identifier: Apache-2.0
"""Tests of the supply options analysis (plan 34)."""

from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_supply_options as b

spice = pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice missing")


@spice
def test_peak_agrees_with_the_closed_form() -> None:
    ind, res, cap = 1e-6, 0.05, 4.7e-6
    zeta = res / 2 * math.sqrt(cap / ind)
    want = b.V_SOURCE * (1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)))
    assert b.peak(ind, res, cap, None) == pytest.approx(want, rel=0.01)


@spice
def test_damping_lowers_the_peak() -> None:
    args = (1e-6, 0.05, 2.5e-6)
    assert b.peak(*args, (0.68, 10e-6)) < b.peak(*args, None) - 1.0


@spice
def test_the_resistor_of_u1_holds_back_the_peak_of_a_loose_plug() -> None:
    args = (1e-6, 0.05, 12e-6, 0.05)
    direct, behind = b.recontact(*args, 1.0), b.recontact(*args, 470.0)
    assert direct[2] == pytest.approx(direct[1], rel=0.01)
    assert direct[1] > 6.0
    assert behind[2] < 5.7


def test_a_broken_netlist_is_an_error() -> None:
    with pytest.raises((RuntimeError, FileNotFoundError)):
        b.measure("* nothing\n.end\n", ("vmax",))


def test_zener_curve_goes_through_the_datasheet_points() -> None:
    assert b.zener_current(4.8, 4.8, 60.0) == pytest.approx(5e-3)
    assert b.zener_current(4.8 - 60 * 4e-3, 4.8, 60.0) == pytest.approx(1e-3)


def test_u1_supply_balances_the_currents() -> None:
    v = b.u1_supply(5.0, 4.8, 200.0)
    assert (5.0 - v) / 470 == pytest.approx(b.zener_current(v, 4.8, 200.0) + b.I_U1, rel=1e-6)


def test_u1_supply_without_zener_current_is_the_input_less_the_load_drop() -> None:
    assert b.u1_supply(3.0, 5.4, 60.0) == pytest.approx(3.0 - 470 * b.I_U1, abs=0.01)
