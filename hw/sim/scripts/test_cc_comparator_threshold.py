# SPDX-License-Identifier: Apache-2.0
import cc_comparator_threshold as c


def test_nominal_is_inside_the_free_band_and_near_its_middle() -> None:
    v = c.threshold(c.V3, c.R_TOP, c.R_BOT)
    assert 0.61 < v < 0.70
    assert abs(v - 0.655) < 0.01


def test_worst_case_band_is_inside_the_requirement_with_a_thin_margin() -> None:
    m1, m2 = c.margins()
    assert m1 > 0 and m2 > 0
    assert min(m1, m2) < 0.03  # thin: the claim of the report


def test_a_wider_3v3_tolerance_would_fail() -> None:
    c.V3_TOL = 0.06
    try:
        assert min(c.margins()) < 0
    finally:
        c.V3_TOL = 0.03


def test_band_is_ordered() -> None:
    lo, hi = c.band()
    assert lo < c.threshold(c.V3, c.R_TOP, c.R_BOT) < hi
