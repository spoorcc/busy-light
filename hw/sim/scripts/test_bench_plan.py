# SPDX-License-Identifier: Apache-2.0
"""Tests for bench_plan.py: the bench steps of the stored board (TC-206, TC-213, TC-217, TC-219; HW-013, HW-017, HW-020, HW-021)."""

from __future__ import annotations

import copy

import bench_plan as bp
import pytest

HOLD_OFF_MIN_MS = 200  # HW-021 criterion 3: the hold-off is at least 200 ms
DEBOUNCE_MARGIN_MS = 20  # HW-021 criterion 3: the minimum exceeds the debounce by at least 20 ms


@pytest.fixture(scope="module")
def data():
    return bp.load()


@pytest.fixture(scope="module")
def layout():
    return bp.Layout()


def by_id(data, sid):
    return next(s for s in data["steps"] if s["id"] == sid)


def mutated(data, sid, **changes):
    d = copy.deepcopy(data)
    next(s for s in d["steps"] if s["id"] == sid).update(changes)
    return d


def test_plan_has_no_problems(data, layout):
    assert bp.problems(data, layout) == []


def test_debounce_leaves_the_hold_off_margin(data):
    step = by_id(data, "Y2")
    assert step["limit"]["high"] == HOLD_OFF_MIN_MS - DEBOUNCE_MARGIN_MS
    assert step["expect"]["high"] <= step["limit"]["high"]


def test_phases_run_in_order(data):
    phases = [bp.PHASES.index(s["phase"]) for s in data["steps"]]
    assert phases == sorted(phases)


def test_first_power_up_is_current_limited(data):
    first = next(s for s in data["steps"] if s["phase"] != "unpowered")
    assert first["supply"]["amps"] <= bp.FIRST_POWER_A


def test_open_item_without_a_step_is_reported(data, layout):
    d = copy.deepcopy(data)
    for s in d["steps"]:
        s["settles"] = [i for i in s.get("settles", []) if i != "tc219:10"]
    assert any(
        p.startswith("tc219:10: open, but no step settles it") for p in bp.problems(d, layout)
    )


def test_stress_step_without_confirmation_is_reported(data, layout):
    d = mutated(data, "S1", confirm="")
    assert any(
        p.startswith("S1: stress step without a confirmation") for p in bp.problems(d, layout)
    )


def test_powering_before_the_rail_check_is_reported(data, layout):
    d = copy.deepcopy(data)
    d["steps"] = [s for s in d["steps"] if s["id"] != "N2"]
    assert any("powered before the resistance check of VBUS" in p for p in bp.problems(d, layout))


def test_supply_above_two_amp_is_reported(data, layout):
    d = mutated(data, "S3", supply={**by_id(data, "S3")["supply"], "amps": 3.0})
    assert any(p.startswith("S3: current limit above") for p in bp.problems(d, layout))


def test_risk_is_zero_inside_the_limit():
    step = {
        "id": "X",
        "title": "t",
        "phase": "dc",
        "severity": 3,
        "instrument": "m",
        "trace": ["HW-1"],
        "expect": {"low": 2, "high": 4, "unit": "V", "why": "y"},
        "limit": {"low": 1, "high": 5, "unit": "V", "source": "z"},
    }
    assert bp.risk({}, step) == 0.0


def test_risk_is_the_severity_wholly_beyond_the_limit():
    step = {
        "id": "X",
        "title": "t",
        "phase": "dc",
        "severity": 3,
        "instrument": "m",
        "trace": ["HW-1"],
        "expect": {"low": 6, "high": 7, "unit": "V", "why": "y"},
        "limit": {"low": 1, "high": 5, "unit": "V", "source": "z"},
    }
    assert bp.risk({}, step) == 3.0


def test_risk_is_the_share_of_a_straddling_band():
    step = {
        "id": "X",
        "title": "t",
        "phase": "dc",
        "severity": 3,
        "instrument": "m",
        "trace": ["HW-1"],
        "expect": {"low": 4, "high": 6, "unit": "V", "why": "y"},
        "limit": {"low": 1, "high": 5, "unit": "V", "source": "z"},
    }
    assert bp.risk({}, step) == pytest.approx(1.5)


def test_every_step_has_a_card(data, layout):
    text = bp.render(data, layout)
    for s in data["steps"]:
        assert f"### {s['id']} " in text
