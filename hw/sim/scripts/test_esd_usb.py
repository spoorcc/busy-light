# SPDX-License-Identifier: Apache-2.0
"""Tests for esd_usb.py (HW-003: ESD protection on the data lines). The ngspice cases are skipped when ngspice is missing."""

import shutil

import esd_usb as esd
import pytest

needs_ngspice = pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")


def test_the_gun_current_meets_the_table_of_iec_61000_4_2_at_4_kv():
    peak = max(esd.gun_a(k * 1e-11, 4.0) for k in range(1, 1000))
    assert peak == pytest.approx(15.0, rel=0.15)
    assert esd.gun_a(30e-9, 4.0) == pytest.approx(8.0, rel=0.30)
    assert esd.gun_a(60e-9, 4.0) == pytest.approx(4.0, rel=0.30)


def test_the_gun_current_scales_with_the_charge_voltage():
    assert esd.gun_a(30e-9, 8.0) == pytest.approx(2.0 * esd.gun_a(30e-9, 4.0))


def test_the_array_model_holds_the_tlp_points_of_the_datasheet():
    volts = {amp: volt for volt, amp in esd.ARRAY_POINTS}
    assert volts[1.0] == 10.0
    assert volts[5.0] == 14.0


@needs_ngspice
def test_a_series_resistor_lowers_the_current_into_the_chip():
    base = esd.run(esd.Case(kv=4.0, r_series=0.0))
    with_r = esd.run(esd.Case(kv=4.0, r_series=22.0))
    assert 0.0 < with_r.peak_a < base.peak_a
    assert 0.0 < with_r.at_30ns_a < base.at_30ns_a
    assert base.peak_a < max(esd.gun_a(k * 1e-11, 4.0) for k in range(1, 1000))
