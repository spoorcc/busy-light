# SPDX-License-Identifier: Apache-2.0
"""Tests for the centre button values of housing_params.py (plan 17; MECH-004, ADR-0026/0027)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tolerance as ct  # noqa: E402
import housing_params as p  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def test_the_side_hole_is_gone() -> None:
    """ADR-0026 puts SW1 at the board centre; the side hole of plan 05 has no switch behind it."""
    for name in ("BTN_D", "BTN_DEG", "BTN_Z_ABOVE_PCB"):
        assert not hasattr(p, name), name


def test_switch_is_on_the_housing_axis() -> None:
    # board-p1 revision 8: SW1 at (40, 40) = board centre, SW1_POS_R58 = (0.0, 0.0) in pcb_full.py
    assert p.SW_XY == (0.0, 0.0)
    src = (ROOT / "hw" / "kicad" / "spike-gate" / "src" / "pcb_full.py").read_text(encoding="utf-8")
    assert "SW1_POS_R58 = (0.0, 0.0)" in src


def test_switch_values_are_the_b3u_evidence() -> None:
    assert (p.SW_BODY_X, p.SW_BODY_Y) == (3.0, 2.5)
    assert pytest.approx(1.6) == p.SW_H
    assert pytest.approx(1.5) == p.SW_ACT_D
    assert pytest.approx(0.15 + 0.2) == p.SW_CLICK_MAX
    assert pytest.approx(0.4) == p.SW_FREE_TRAVEL


def test_disc_radii_follow_the_owner_disc_and_the_gap() -> None:
    assert pytest.approx(11.0) == p.DISC_R  # plan 09 D10, ADR-0027
    assert pytest.approx(11.4) == p.AP_R
    assert pytest.approx(12.4) == p.FLANGE_R_OUT
    assert pytest.approx(12.8) == p.BORE_R
    assert pytest.approx(13.6) == p.BORE_R + p.WALL_RING_T


def test_z_values_of_the_centre_button() -> None:
    assert pytest.approx(6.6) == p.Z_PCB_TOP
    assert pytest.approx(16.45) == p.Z_LID_TOP
    assert pytest.approx(16.15) == p.Z_DISC_TOP
    assert pytest.approx(14.95) == p.Z_DISC_BOT
    assert pytest.approx(14.45) == p.Z_FLANGE_BOT
    assert pytest.approx(13.95) == p.Z_STOP_TOP
    assert pytest.approx(8.2) == p.Z_SW_TOP
    assert pytest.approx(8.3) == p.Z_PAD_BOT
    assert pytest.approx(9.0) == p.Z_MODULE_TOP
    assert pytest.approx(10.0) == p.Z_NOTCH_BOT
    assert pytest.approx(7.9) == p.Z_WALL_RING_BOT


def test_centre_leds_are_the_stored_board_positions() -> None:
    assert pytest.approx(6.4) == p.CLED_R
    assert p.CLED_DEG == (45.0, 135.0, 225.0, 315.0)


def test_working_geometry_is_consistent() -> None:
    assert ct.button_geometry_checks() == []


@pytest.mark.parametrize(
    ("name", "value", "word"),
    [
        ("FLANGE_R_OUT", 11.3, "flange"),
        ("FLANGE_R_IN", 11.2, "flange"),
        ("BORE_R", 11.9, "bore"),
        ("STOP_R_IN", 12.1, "stop ring"),
        ("STOP_TRAVEL", 0.0, "stop ring"),
        ("PAD_R", 1.5, "pad"),
        ("SW_BODY_H", 0.5, "LED"),
        ("PLUNGER_GAP", -0.1, "rests on the switch"),
        ("DISC_RECESS", -0.1, "disc top"),
        ("MODULE_CLEAR", 0.5, "module"),
        ("NOTCH_SIDE", 1.0, "notch"),
        ("WALL_RING_GAP", 1.0, "small parts"),
        ("STOP_SLOT", 1.0, "slot"),
    ],
)
def test_each_broken_value_is_found(monkeypatch, name: str, value: float, word: str) -> None:
    monkeypatch.setattr(p, name, value)
    found = ct.button_geometry_checks()
    assert any(word in f for f in found), found
