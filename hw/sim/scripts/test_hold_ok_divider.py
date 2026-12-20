# SPDX-License-Identifier: Apache-2.0
"""Tests for hold_ok_divider.py: hand arithmetic and the pass or fail verdicts of the analysis of 2026-12-20."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hold_ok_divider as h  # noqa: E402


def test_nominal_ratios_by_hand():
    # R29 / (R6 + R29) with R6 = 100 k
    assert h.node(5.4, 180e3, ratio_low=True, leak=0.0) == pytest.approx(5.4 * 0.6429, rel=0.03)
    assert pytest.approx(3.24) == 5.4 * 150e3 / 250e3
    assert pytest.approx(3.60) == 5.4 * 200e3 / 300e3


def test_limits_by_hand():
    assert h.vih_max_corner() == pytest.approx(0.75 * 3.3 * 1.03)
    assert h.limit_high() == pytest.approx(3.3 * 0.97 + 0.3)


def test_the_stored_180k_is_thin_on_the_high_side_when_the_zener_sits_at_its_maximum():
    assert h.low_margin(180e3) > 0.1
    assert h.high_margin(180e3) > 0.1  # zener current model
    assert 0 <= h.high_margin_flat(180e3) < 0.05  # zener held at 5.4 V: a few mV


def test_200k_fails_the_high_side_with_the_zener_held_at_its_maximum():
    # the ADR-0036 bound: 5.4 V x 0.667 = 3.6 V, worst corners 3.62 V, limit 3.50 V
    assert h.high_margin_flat(200e3) < 0


def test_150k_passes_the_high_side_with_room():
    assert h.high_margin_flat(150e3) > 0.2
    assert h.high_margin(150e3) > 0.2


def test_150k_low_side_is_thin_at_the_sag_floor_and_fine_at_a_normal_source():
    assert 0 <= h.low_margin(150e3, 4.5) < 0.05  # stacked worst case: tens of mV
    assert h.low_margin(150e3, 4.75) > 0.1


def test_read_high_threshold_order():
    assert (
        h.read_high_threshold(200e3) < h.read_high_threshold(180e3) < h.read_high_threshold(150e3)
    )
