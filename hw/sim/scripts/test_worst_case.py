# SPDX-License-Identifier: Apache-2.0
"""Tests for worst_case.py: hand arithmetic, and the set of rows that fail on the stored board."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import worst_case as w  # noqa: E402

# Each entry is recorded: RV-027 C6 (VDD_U1), ADR-0024 (CC Rd), RISK-056 (LED rating). The buffer supply at 4.5 V
# is first recorded in analysis-worst-case-2026-12-22.md. A new FAIL must be looked at, not added here blindly.
KNOWN_FAIL = {"u11-supply-4v5", "led-supply-high", "vddu1-4v5", "cc1-rd", "cc2-rd"}
KNOWN_OPEN = {"led-supply-low", "vddu1-4v75"}


@pytest.fixture(scope="module")
def rows():
    return {r.key: r for r in w.rows()}


def test_resistor_value_texts():
    assert w.resistor("16.2k 0.1%") == pytest.approx((16200.0, 0.001))
    assert w.resistor("470") == pytest.approx((470.0, 0.01))
    assert w.resistor("5m 1% 1W") == pytest.approx((0.005, 0.01))
    with pytest.raises(ValueError, match="not a resistor"):
        w.resistor("TVS")


def test_current_limit_by_hand():
    # 16.2 k with 0.1 % + 0.2 % + 0.5 % + 0.5 %: 25230 / 16.41**1.016 and 22980 / 15.99**0.94
    lo, hi = w.ilim_bracket("16.2k 0.1%")
    assert lo == pytest.approx(25230 / (16.2 * 1.013) ** 1.016 / 1e3)
    assert hi == pytest.approx(22980 / (16.2 * 0.987) ** 0.94 / 1e3)


def test_rd_seen_by_the_source_by_hand(rows):
    assert rows["cc1-rd"].high == pytest.approx((5600 + 101) / 1e3)
    assert rows["cc1-rd"].low == pytest.approx((4600 + 99) / 1e3)


def test_controller_supply_at_the_sag_floor_by_hand(rows):
    # 4.5 V - 474.7 ohm x (100 + 10 uA + 4.43 V / 99 k)
    assert rows["vddu1-4v5"].low == pytest.approx(4.5 - 474.7 * (110e-6 + 4.43 / 99e3), abs=2e-3)


def test_failing_and_open_rows_are_exactly_the_recorded_ones(rows):
    assert {k for k, r in rows.items() if r.verdict == "FAIL"} == KNOWN_FAIL
    assert {k for k, r in rows.items() if r.verdict == "OPEN"} == KNOWN_OPEN


def test_a_wrong_value_on_the_board_is_reported():
    values = w.board_values()
    values["R_ILIM1"] = "20k 0.1%"  # limit about 1.2 A: below the 1.45 A of HW-020
    values["R29"] = "180k"
    bad = {r.key: r.verdict for r in w.rows(values)}
    assert bad["ilim"] == "FAIL"
    values = w.board_values()
    values["R29"] = "100k"  # GPIO6 reads low
    assert {r.key: r.verdict for r in w.rows(values)}["holdok-high-level"] == "FAIL"
