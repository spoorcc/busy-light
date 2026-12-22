"""Tests for tps25221_ilim.py: TI equation (1) against the datasheet table, and the U7 bracket window."""

import power_budget as pb
import pytest
import tps25221_ilim as t


def test_equation_min_matches_table_temperature_min_within_1_percent():
    for r, _a, _b, _c, tmin, _tmax in t.TABLE:
        assert abs(t.ios_min_ma(r) - tmin) / tmin < 0.01, r


def test_equation_max_matches_temperature_max_at_20_and_30_kohm():
    for r, _a, _b, _c, _tmin, tmax in t.TABLE[:2]:
        assert abs(t.ios_max_ma(r) - tmax) / tmax < 0.01, r


def test_equation_max_tracks_25c_maximum_not_temperature_maximum_at_80_kohm():
    # Known limit of equation (1): at 80 kOhm it is 5 % below the -40..125 degC maximum (790 mA),
    # close to the 25 degC maximum (755 mA). The equation does not bound the high limit over temperature there.
    r, _a, _b, t25max, _tmin, tmax = t.TABLE[2]
    assert abs(t.ios_max_ma(r) - t25max) / t25max < 0.01
    assert t.high_ratio_at_80k() == pytest.approx(790 / t.ios_max_ma(80.0))
    assert t.high_ratio_at_80k() > 1.04


def test_equation_nominal_within_2_percent_of_typical():
    for r, _a, typ, _c, _tmin, _tmax in t.TABLE:
        assert abs(t.ios_nom_ma(r) - typ) / typ < 0.02, r


def test_tps2553_design_value_is_inside_hw020_bracket():
    # Reference: the design as it stands (power_budget model, anchored), so a change to it is visible here.
    assert pb.within_bracket(pb.R_ILIM1_K)


def test_tps25221_at_design_value_is_far_outside_bracket_and_its_rating():
    # At 16.2 kOhm the equation gives about 3.4 A nominal, above the 2 A continuous rating of the switch,
    # and below the 20 kOhm recommended minimum of the resistor. A plain swap at the same R is not possible.
    assert t.ios_nom_ma(16.2) > 2000.0
    assert not t.fits(16.2)


def test_e96_neighbours_of_the_window_do_not_fit():
    assert not t.fits(34.0)
    assert not t.fits(34.8)


def test_value_34_4_kohm_fits_with_equation_margins():
    lo_m, hi_m = t.margins_ma(34.4)
    assert t.fits(34.4)
    assert lo_m > 0 and hi_m > 0


def test_window_is_narrow_and_lies_between_e96_values():
    rng = t.feasible_range_k()
    assert rng is not None
    assert 34.0 < rng[0] < rng[1] < 34.8
    assert rng[1] - rng[0] < 0.5


def test_high_side_at_34_4_is_unresolved_under_the_80k_ratio():
    # Pessimistic check, not a datasheet value: applying the 80 kOhm temperature ratio at 34.4 kOhm puts the
    # high limit above the 1.72 A bracket. The window needs Figure 24 of the datasheet or a bench measurement.
    _lo, hi = t.window_ma(34.4)
    assert hi <= pb.BRACKET_MA[1]
    assert hi * t.high_ratio_at_80k() > pb.BRACKET_MA[1]
