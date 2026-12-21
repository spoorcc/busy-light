# SPDX-License-Identifier: Apache-2.0
import link_drop as k


def test_the_stored_part_passes_with_margin_and_rating() -> None:
    v = k.verdict("RLM12 (stored)")
    assert v["margin_mv"] > 60 and v["rating_ok"]


def test_the_basic_jumper_at_its_maximum_resistance_misses_the_budget_by_a_hair() -> None:
    v = k.verdict("C17888 at its maximum")
    assert -5 < v["margin_mv"] < 0
    assert not v["rating_ok"]


def test_the_basic_jumper_at_a_typical_value_passes_the_budget_but_not_the_rating() -> None:
    v = k.verdict("C17888 typical (assumed)")
    assert v["margin_mv"] > 40 and not v["rating_ok"]


def test_the_drop_scales_with_current() -> None:
    assert k.drop_mv(20e-3, 1.5) < k.drop_mv(20e-3, 1.72)
