# SPDX-License-Identifier: Apache-2.0
import cc_adc_threshold as a


def test_atten1_stack_leaves_most_of_the_band() -> None:
    m1, m2 = a.margins("ATTEN1", 2.2e3)
    assert m1 > 0.030 and m2 > 0.030


def test_the_threshold_sits_in_the_middle_of_the_free_band() -> None:
    assert abs(a.THRESHOLD - 0.655) < 1e-9
    m1, m2 = a.margins("ATTEN1", 2.2e3)
    assert abs(m1 - m2) < 1e-9


def test_the_range_of_atten1_covers_the_upper_edge_and_atten0_does_not_cover_it_with_margin() -> (
    None
):
    assert a.RANGE["ATTEN1"] > a.HIGH_EDGE + 0.3
    assert a.RANGE["ATTEN0"] < a.RANGE["ATTEN1"]


def test_the_wide_range_costs_margin() -> None:
    assert min(a.margins("ATTEN3", 2.2e3)) < 0.010


def test_a_large_series_resistor_with_the_assumed_leakage_eats_margin() -> None:
    assert min(a.margins("ATTEN1", 10e3)) < min(a.margins("ATTEN1", 2.2e3))
