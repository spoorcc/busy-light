# SPDX-License-Identifier: Apache-2.0
"""Tests for check_accessories.py (MECH-008, MECH-016, MECH-017, MECH-018; plan 37 section 6)."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accessory_params as a  # noqa: E402
import check_accessories as ca  # noqa: E402
import housing_params as p  # noqa: E402


def test_working_geometry_passes() -> None:
    out, fail = ca.run()
    assert fail == []
    assert out


def test_cantilever_matches_hand_values() -> None:
    b = ca.cantilever(1.0, 5.4, 12.5, 0.6)
    assert b["strain"] == pytest.approx(1.5 * 0.6 / 156.25)
    assert b["force"] == pytest.approx(3 * 1500 * (5.4 / 12) * 0.6 / 12.5**3)  # 3 E I d / L^3


def test_push_on_the_plug_is_carried_by_both_stops() -> None:
    c = ca.connector()
    along = 2 * c["stop_force"] * math.cos(math.radians(180.0 - p.STOP_DEG[0]))
    assert along == pytest.approx(ca.PLUG_PUSH_N)


def test_lug_load_balances_the_moment_about_the_edge() -> None:
    # near lug and two far lugs, each with a force that grows with its distance to the edge
    near = ca.lug_load(28.0, 15.0, 52.75)
    d_near, d_far = 28.0 + 18.65, 28.0 - 18.65 / 2
    moment = near * d_near + 2 * near * d_far / d_near * d_far
    assert moment == pytest.approx(15.0 * (52.75 + 28.0))


def test_a_light_print_tips_and_the_solid_print_does_not() -> None:
    assert ca.tip_reserve(1.0, 0, ca.BUTTON_OFF) > 0 > ca.tip_reserve(0.5, 0, ca.BUTTON_OFF)


def test_without_a_push_only_the_weight_holds() -> None:
    weight = sum(g for g, _ in a.STAND_MASS.values()) * ca.G
    reserve = ca.tip_reserve(1.0, 0, 0, push=0.0)
    assert 0.8 * weight * a.TPU_R[1] < reserve < weight * a.TPU_R[1]


def test_loop_need_is_zero_without_a_turn(monkeypatch) -> None:
    monkeypatch.setattr(a, "TURN_DEG", 0.0)
    assert ca.loop_need() == pytest.approx(0.0)


def test_monitor_forces_are_in_balance() -> None:
    m = ca.monitor_forces()
    assert m["lip"] - m["jaw"] == pytest.approx(ca.BUTTON_N)


@pytest.mark.parametrize(
    ("mod", "name", "value", "word"),
    [
        (p, "USB_OPEN_H", 4.0, "opening"),
        (p, "KEY_R", 1.0, "across the plug"),
        (p, "EDGE_CLEAR", 0.5, "along the plug"),
        (p, "SPRING_ARC_DEG", 14.0, "spring hook"),
        (p, "FINGER_L", 10.0, "release finger"),
        (p, "NUB_CATCH", 0.6, "nub"),
        (p, "TRACK_DEPTH", 1.4, "two lines"),
        (p, "BAY_LUG_ARC_DEG", 14.0, "lip of the groove"),
        (a, "TPU_R", (30.0, 40.0), "tips"),
        (a, "TILT_DEG", 70.0, "tips"),
        (a, "LOOP_SPARE", 10.0, "loop"),
        (a, "SPRING_ROOT_Y", 11.0, "jaw spring"),
        (a, "TONGUE_T", 3.0, "tongue"),
        (a, "JAW_DISC_T", 1.2, "paddle"),
    ],
)
def test_each_broken_value_is_found(monkeypatch, mod, name: str, value, word: str) -> None:
    monkeypatch.setattr(mod, name, value)
    _, fail = ca.run()
    assert any(word in f for f in fail), fail
