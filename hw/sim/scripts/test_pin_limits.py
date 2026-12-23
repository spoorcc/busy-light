# SPDX-License-Identifier: Apache-2.0
"""Tests for pin_limits.py (HW-003, HW-013, HW-020): every fitted pin and passive against its limit."""

from __future__ import annotations

import pin_limits as pl
import pytest

LEDS = {f"D{i}" for i in range(1, 37)}
# A change of the board that removes one of these must remove it here; a new one fails the test.
KNOWN_FAIL = LEDS | {"U1"}  # LED supply above 5.3 V (RISK-056); TUSB321 OUT1 above VDD + 0.3 V
KNOWN_FAULT = {"R10", "R24", "R25", "R_SU1"}  # over the 0402 rating only after a short
KNOWN_BENCH = {"U7"}  # plug-in ring on the switch input (RISK-046)


@pytest.fixture(scope="module")
def board():
    return pl.Board()


@pytest.fixture(scope="module")
def items(board):
    return pl.checks(board)


def parts(items, verdict):
    return {c.ref for c in items if c.verdict == verdict}


def test_known_results(items):
    assert parts(items, "FAIL") == KNOWN_FAIL
    assert parts(items, "FAULT") == KNOWN_FAULT
    assert parts(items, "BENCH") == KNOWN_BENCH
    assert [c.pins for c in items if c.ref == "U1" and c.verdict == "FAIL"] == ["7"]


def test_every_fitted_part_is_graded_or_explained(board, items):
    assert pl.uncovered(board, items) == []
    assert set(pl.NO_LIMIT) <= board.fitted
    assert not set(pl.NO_LIMIT) & {c.ref for c in items}


def test_every_net_of_the_board_has_a_voltage(board):
    env = pl.envelope(board.values)
    for pads in board.pads.values():
        for net in pads.values():
            assert 0.0 <= pl.net_volts(env, net) <= pl.V5


def test_a_new_net_fails_closed(board):
    with pytest.raises(KeyError):
        pl.net_volts(pl.envelope(board.values), "/NEW_SIGNAL")


def test_divider_nets_follow_the_resistors(board):
    env = pl.envelope(board.values)
    assert env["HOLD_OK"] == pytest.approx(5.4 * 151.5e3 / (99e3 + 151.5e3))
    assert env["SUP_SENSE"] == pytest.approx(5.5 * 101e3 / (900.9e3 + 101e3))


def test_a_new_capacitor_part_fails_closed(board, monkeypatch):
    monkeypatch.setattr(pl, "CAP_VOLTS", {})
    with pytest.raises(KeyError):
        pl.passive_checks(board, pl.envelope(board.values))


def test_unfitted_parts_are_not_graded(board, items):
    assert not ({c.ref for c in items} - board.fitted)


def test_report_prints(capsys):
    assert pl.main() == 0
    out = capsys.readouterr().out
    assert "The LED row stands for all 36 LEDs." in out
    assert "NOT covered" not in out
