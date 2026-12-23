# SPDX-License-Identifier: Apache-2.0
"""Tests for hold_ok_pairs.py: the stored pair fails the low side, a smaller R6 passes both sides."""

from __future__ import annotations

import hold_ok_divider as hod
import hold_ok_pairs as hp
import pytest


def test_margins_restore_r6() -> None:
    before = hod.R6
    hp.margins(47.5e3, 76.8e3)
    assert before == hod.R6


def test_stored_pair_fails_low_side() -> None:
    m = hp.margins(100e3, 150e3)
    assert m["low"] == pytest.approx(0.015, abs=0.002)
    assert m["low"] < hp.MARGIN_MIN
    assert m["high"] > hp.MARGIN_MIN


def test_pair_180k_fails_high_side_at_flat_bound() -> None:
    m = hp.margins(100e3, 180e3)
    assert m["low"] > hp.MARGIN_MIN
    assert m["high"] < hp.MARGIN_MIN


def test_recommended_pair_meets_both_limits() -> None:
    m = hp.margins(47.5e3, 76.8e3)
    assert m["low"] >= hp.MARGIN_MIN
    assert m["high"] >= hp.MARGIN_MIN
    assert m["high_zener"] >= hp.MARGIN_MIN


def test_passing_pairs_are_a_narrow_ratio_window() -> None:
    pairs = hp.passing_pairs()
    assert pairs
    for r6, r29, _ in pairs:
        ratio = r29 / (r6 + r29)
        assert 0.61 <= ratio <= 0.63


def test_stored_r6_with_r29_165k_meets_both_limits() -> None:
    # Only R29 changes (150 k to 165 k), R6 stays at 100 k.
    m = hp.margins(100e3, 165e3)
    assert m["low"] >= hp.MARGIN_MIN
    assert m["high"] >= hp.MARGIN_MIN
