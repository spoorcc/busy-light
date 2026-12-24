# SPDX-License-Identifier: Apache-2.0
"""Tests for input_transients.py: a known answer, then the findings that ADR-0042 uses."""

import math
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import input_transients as t  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice is not installed")


def test_small_ring_agrees_with_the_formula(monkeypatch):
    # nearly no voltage dependence and no load: overshoot of a series RLC circuit
    monkeypatch.setattr(t, "C2_HALF_V", 1e4)
    ind, res = t.CABLES["1 m"]
    c = 4.7e-6
    zeta = (res + t.NO_DAMP) / 2 * math.sqrt((c + 100e-9) / ind)
    want = 12 * (1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)))
    got = t.plug(t.E_PG, None, 12.0, "1 m", c, t.NO_DAMP)["vinmax"]
    assert got == pytest.approx(want, rel=0.03)


def test_clamp_alone_does_not_keep_the_switch_below_28_v():
    assert t.worst(t.plug, t.E_PG, t.TVS2200, 21.0, rd=t.NO_DAMP)["vinmax"] > t.E_PG.in_max


def test_resistor_gives_2_v_of_margin_and_the_rail_stays_off():
    r = t.worst(t.plug, t.E_PG, t.TVS2200, 21.0)
    assert r["vinmax"] < t.E_PG.in_max - 2
    assert r["voutmax"] < 0.1


@pytest.mark.parametrize("v", [5.25, 5.5])
def test_plain_divider_can_stay_off_after_a_normal_plug_in(v):
    assert t.worst(t.plug, t.E_PLAIN, t.TVS2200, v)["vend"] < 1
    assert t.worst(t.plug, t.E_PG, t.TVS2200, v)["vend"] > v - 0.1


def test_tps25200_is_above_its_maximum_at_21_v_also_with_the_resistor():
    assert t.worst(t.plug, t.D_TPS25200, None, 15.0)["vinmax"] < t.D_TPS25200.in_max
    assert t.worst(t.plug, t.D_TPS25200, None, 21.0)["vinmax"] > t.D_TPS25200.in_max


@pytest.mark.parametrize("us", [1.0, 40.0, 100.0])
def test_rail_stays_below_6_v_when_the_source_goes_wrong(us):
    r = t.worst(t.step, t.E_PG, t.TVS2200, 21.0, us)
    assert r["voutmax"] < 6.0
    assert r["vinmax"] < t.E_PG.in_max


def test_switch_off_point_leaves_room_for_a_5_5_v_source():
    lowest_trip = 1.183 * t.OVLO_K * (1 - t.OVLO_E)
    assert lowest_trip > 5.5 + 0.08
    assert t.E_PG.trip < 6.0
    assert t.E_PG.reset_off > 5.5 > t.E_PLAIN.reset_off
