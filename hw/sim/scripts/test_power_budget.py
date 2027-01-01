# SPDX-License-Identifier: Apache-2.0
"""Tests for power_budget.py (plan 13 S1; HW-020, SW-011, SYS-020).

Anchors are figures that plan 13 section 4 and annex A.4 state, reproduced from the model and not
copied into it.
The tests check the arithmetic and the integer rules. They do not check that the assumptions are
true.
"""

import json
import random
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent))
import power_budget as pb  # noqa: E402

T_RANGE = (-40.0, 105.0)  # HW-020: temperature of U7 and of the set resistor in the limit model
AT_CLASS = (
    0.001,
    50.0,
    0.0005,
    0.001,
)  # 0.1 % tolerance, 50 ppm/K, soldering 0.05 %, life 0.10 % (annex A.4 (1))
ONE_PERCENT_100PPM = (0.01, 100.0, 0.0, 0.0)
JSON_PATH = Path(__file__).resolve().parents[3] / "docs" / "verification" / "power-budgets.json"


# ---- non-LED load and LED budgets (plan 13 A8, section 4 table)
def test_non_led_load_is_the_plan_a8_figure():
    assert pb.non_led_load_ua() == 453_600  # (350 + 28) mA x 1.2


def test_less_wifi_transmit_duty_lowers_the_load():
    assert pb.non_led_load_ua(tx_duty=0.5) == round((350 * 0.5 + 28) * 1.2 * 1000)
    assert pb.non_led_load_ua(tx_duty=0.0) < pb.non_led_load_ua(tx_duty=0.5) < pb.non_led_load_ua()


def test_total_limits_follow_sys_020():
    assert pb.total_limits_ma() == {
        "DEFAULT": 500.0,
        "HIGH_LOCKED": 850.0,
        "HIGH": 1350.0,
    }  # 1500 mA minus 10 %


def test_led_budgets_equal_the_plan_table():
    assert pb.led_budgets_ua() == {"DEFAULT": 46_400, "HIGH_LOCKED": 396_400, "HIGH": 896_400}


def test_the_esp32c6_loads_and_budgets_equal_the_approved_figures():
    # plan 41, annex: (316 + 38) mA x 1.2 and (382 + 38) mA x 1.2
    assert pb.c6_loads_ua() == {"limited": 424_800, "full": 504_000}
    assert pb.c6_budgets_ua() == {"DEFAULT": 75_200, "HIGH_LOCKED": 346_000, "HIGH": 846_000}


def test_the_esp32c6_currents_equal_the_evidence():
    # the figures are read from the datasheet records, and not copied twice by hand
    path = JSON_PATH.parents[2] / "hw" / "evidence" / "parts" / "esp32-c6-mini-1.yaml"
    claims = {c["id"].split(".", 1)[1]: c for c in yaml.safe_load(path.read_text())["claims"]}
    assert claims["i_tx_11g"]["max"] == pb.C6_TX_LIMITED_MA
    assert claims["i_tx_11b"]["max"] == pb.C6_TX_FULL_MA
    assert claims["i_cpu_160"]["typ"] == pb.C6_CPU_MA
    assert {claims[c]["status"] for c in ("i_tx_11g", "i_tx_11b", "i_cpu_160")} == {"verified"}


def test_no_level_of_either_chip_is_above_its_total_limit():
    limits = pb.total_limits_ma()
    c6, load = pb.c6_budgets_ua(), pb.c6_loads_ua()
    assert c6["DEFAULT"] + load["limited"] <= limits["DEFAULT"] * 1000
    for level in ("HIGH_LOCKED", "HIGH"):
        assert c6[level] + load["full"] <= limits[level] * 1000


def test_every_total_limit_is_below_the_u7_minimum_limit():
    lo, _hi = pb.u7_bracket(61.9, RT_CLASS, T_RANGE)
    assert lo > pb.total_limits_ma()["HIGH"]


def test_non_led_margin_is_the_20_percent_of_the_3v3_sum():
    assert pb.non_led_margin_ua() == 75_600  # 0.2 x (350 + 28) mA


def test_dark_current_share_of_the_non_led_margin_by_hand():
    # 36 LEDs x 1 mA = 36 mA of 75.6 mA
    assert pb.dark_margin_share(1000) == pytest.approx(36_000 / 75_600)
    assert pb.dark_margin_share(0) == 0.0
    assert pb.dark_margin_share(2100) == pytest.approx(1.0)  # 2.1 mA per LED uses the whole margin


def test_other_3v3_loads_use_a_small_part_of_the_margin():
    assert pb.other_loads_margin_share() == pytest.approx(5_025 / 75_600)


# ---- model parameters
def test_margin_is_applied_to_channel_and_dark_current_with_ceiling():
    assert pb.channel_current_ua(0) == 12_000
    assert pb.channel_current_ua(200) == 14_400
    assert pb.channel_current_ua(1) == 12_012
    assert pb.dark_current_ua(1, 200) == 2  # 1.2 rounds up
    assert pb.dark_current_ua(0, 200) == 0


def test_available_budget_is_budget_minus_the_dark_current_of_all_leds():
    assert pb.avail_ua(46_400, 1000) == 46_400 - 36 * 1000


# ---- limiter model, integer rules
def solid(rgb, n=pb.N_LED):
    return [rgb] * n


def test_a_frame_that_fits_is_unchanged():
    s, out = pb.limit_frame(solid((10, 0, 0)), 10**9, (12_000,) * 3)
    assert s == 256 and out == solid((10, 0, 0))


def test_no_budget_gives_scale_zero_and_all_dark():
    s, out = pb.limit_frame(solid((255, 255, 255)), 0, (12_000,) * 3)
    assert s == 0 and out == solid((0, 0, 0))
    s, out = pb.limit_frame(solid((255, 255, 255)), -5, (12_000,) * 3)
    assert s == 0


def test_the_sent_frame_never_exceeds_the_budget_and_the_scale_is_the_largest_that_fits():
    rng = random.Random(1)
    for _ in range(300):
        frame = [
            (rng.randrange(256), rng.randrange(256), rng.randrange(256)) for _ in range(pb.N_LED)
        ]
        i_ch = tuple(rng.randrange(8_000, 20_000) for _ in range(3))
        avail = rng.randrange(1, 900_000)
        s, out = pb.limit_frame(frame, avail, i_ch)
        assert pb.estimate_times_255(out, i_ch) <= avail * 255
        for a, b in zip(frame, out, strict=True):
            assert all(o <= v for o, v in zip(b, a, strict=True))
        if s < 256:
            nxt = [tuple(v * (s + 1) // 256 for v in px) for px in frame]
            assert pb.estimate_times_255(nxt, i_ch) > avail * 255


def test_scale_is_the_same_factor_for_all_channels():
    s, out = pb.limit_frame(solid((255, 128, 64)), 100_000, (12_000,) * 3)
    assert out[0] == tuple(v * s // 256 for v in (255, 128, 64))


# ---- plan 13 table, proportional rule, typical currents, no margin, no dark current (best case)
@pytest.mark.parametrize(
    ("level", "white_scale", "white_max", "colour_scale", "colour_max"),
    [("DEFAULT", 9, 8, 27, 26), ("HIGH_LOCKED", 78, 77, 234, 233), ("HIGH", 177, 176, 255, 255)],
)
def test_plan_table_figures_by_the_proportional_rule(
    level, white_scale, white_max, colour_scale, colour_max
):
    budget = pb.led_budgets_ua()[level]
    full_white = pb.N_LED * 3 * 12_000  # uA
    full_colour = pb.N_LED * 12_000
    s_w = min(256, budget * 256 // full_white)
    s_c = min(256, budget * 256 // full_colour)
    assert (s_w, 255 * s_w // 256) == (white_scale, white_max)
    assert (min(s_c, 255), 255 * min(s_c, 255) // 256 if s_c < 256 else 255) == (
        colour_scale,
        colour_max,
    )


def test_search_rule_is_at_least_as_bright_as_the_proportional_rule():
    for level, budget in pb.led_budgets_ua().items():
        s, _ = pb.limit_frame(solid((255, 255, 255)), budget, (12_000,) * 3)
        assert s >= min(256, budget * 256 // (pb.N_LED * 3 * 12_000)), level


def test_default_white_by_the_search_rule_is_one_step_above_the_plan_figure():
    # 46.4 mA: proportional rule 9 (max 8); the search rule keeps going while the floored
    # outputs still fit: 10 (max 9)
    s, out = pb.limit_frame(solid((255, 255, 255)), 46_400, (12_000,) * 3)
    assert (s, out[0][0]) == (10, 9)


# ---- hue error and tripwire
def test_hue_of_primaries_and_amber():
    assert pb.hue_deg((255, 0, 0)) == pytest.approx(0.0)
    assert pb.hue_deg((0, 255, 0)) == pytest.approx(120.0)
    assert pb.hue_deg((255, 160, 0)) == pytest.approx(37.65, abs=0.01)
    assert pb.hue_deg((0, 0, 0)) is None


def test_hue_error_is_zero_at_full_scale_and_large_at_tiny_scale():
    amber = pb.PALETTE["amber"]
    assert pb.hue_error_deg(amber, amber) == 0.0
    assert pb.hue_error_deg(amber, tuple(v * 2 // 256 for v in amber)) > 20.0  # (1, 1, 0) is yellow
    assert pb.hue_error_deg(amber, (0, 0, 0)) is None


def test_palette_check_reports_dark_and_hue_failures():
    ok = pb.palette_report(46_400 * 0 + 10**9, (12_000,) * 3)
    assert all(
        r["scale_q8"] == 256 and r["hue_error_deg"] == 0.0 and not r["fails"] for r in ok.values()
    )
    dark = pb.palette_report(0, (12_000,) * 3)
    assert all(r["dark"] and r["fails"] for r in dark.values())


def test_tripwire_for_white_by_the_plan_arithmetic_is_about_1008_microamps_per_led():
    # plan 13 section 4: proportional rule scale_q8 = 1 from about 1.008 mA per LED at the
    # DEFAULT budget, typical currents
    full = pb.N_LED * 3 * 12_000
    first = next(d for d in range(2000) if (46_400 - pb.N_LED * d) * 256 // full <= 1)
    assert first == 1008


def test_budget_is_zero_at_1289_microamps_per_led():
    assert pb.avail_ua(46_400, 1288) > 0
    assert pb.avail_ua(46_400, 1289) < 0


def test_first_failing_dark_current_is_monotone_for_the_dark_test():
    a = pb.first_dark_ua("DEFAULT", "red", margin_permille=0)
    b = pb.first_dark_ua("HIGH_LOCKED", "red", margin_permille=0)
    assert a is not None and (b is None or b > a)
    # never fails in the range for HIGH at typical currents and a 255 channel
    assert pb.first_dark_ua("HIGH", "red", margin_permille=0, limit_ua=1500) is None


# ---- U7 bracket (HW-020 as amended on 2026-12-24; hand calculations with equation 1 of SLVSCJ0F)
RT_CLASS = (0.001, 50.0, 0.005, 0.005)
R_K = 61.9


def test_bracket_of_the_chosen_part():
    # tolerance 0.1 % + 50 ppm/K x 80 K + 1.0 % drift = 1.5 %: 60.97 to 62.83 kohm
    lo, hi = pb.u7_bracket(R_K, RT_CLASS, T_RANGE)
    assert lo == pytest.approx(97399.0 / 62.8285**1.015 - 30.0, abs=0.1)
    assert hi == pytest.approx(96754.0 / 60.9715**0.985 + 30.0, abs=0.1)
    assert (round(lo), round(hi)) == (1427, 1718)
    assert pb.BRACKET_MA[0] <= lo and hi <= pb.BRACKET_MA[1]


def test_one_percent_100ppm_is_inside_the_bracket():
    lo, hi = pb.u7_bracket(R_K, ONE_PERCENT_100PPM, T_RANGE)
    assert pb.BRACKET_MA[0] <= lo and hi <= pb.BRACKET_MA[1]


def test_less_drift_makes_the_window_smaller():
    lo, hi = pb.u7_bracket(R_K, RT_CLASS, T_RANGE)
    lo_at, hi_at = pb.u7_bracket(R_K, AT_CLASS, T_RANGE)
    assert lo < lo_at and hi_at < hi


def test_margins_to_the_bracket_edges_are_reported():
    m = pb.bracket_margins(R_K, RT_CLASS, T_RANGE)
    assert m["min_margin_ma"] == pytest.approx(36.9, abs=0.2)
    assert m["max_margin_ma"] == pytest.approx(42.2, abs=0.2)


def test_leakage_shift_for_a_third_of_a_microampere():
    # the set pin gives only 16 uA, so 0.35 uA is 2 % of it
    shift = pb.leakage_shift_ma_per_ua(R_K, RT_CLASS, T_RANGE)
    assert shift * 0.35 == pytest.approx(35.0, abs=1.5)


def test_resistor_band_is_inverse_of_the_limit_model_and_contains_the_value():
    r_min, r_max = pb.resistor_band_k(RT_CLASS, T_RANGE)
    assert r_min < R_K < r_max
    assert pb.u7_bracket(r_max, RT_CLASS, T_RANGE)[0] == pytest.approx(pb.BRACKET_MA[0], abs=0.05)
    assert pb.u7_bracket(r_min, RT_CLASS, T_RANGE)[1] == pytest.approx(pb.BRACKET_MA[1], abs=0.05)


def test_a_value_outside_the_bracket_is_reported_as_such():
    assert not pb.within_bracket(56.0, RT_CLASS, T_RANGE)
    assert not pb.within_bracket(16.2, RT_CLASS, T_RANGE)  # the resistor of the old part
    assert pb.within_bracket(R_K, RT_CLASS, T_RANGE)


# ---- the stored table
def test_stored_table_equals_the_model():
    stored = json.loads(JSON_PATH.read_text())
    assert stored == pb.budget_table()


@pytest.mark.parametrize(
    ("chip", "note"),
    [
        (None, "docs/journal/2026-12-05-owner-approval-s1.md"),
        ("esp32c3", "docs/journal/2026-12-05-owner-approval-s1.md"),
        ("esp32c6", "docs/journal/2027-01-01-owner-approval-plan-41.md"),
    ],
)
def test_stored_status_names_the_owner_approval_note_and_the_note_exists(chip, note):
    table = json.loads(JSON_PATH.read_text())
    status = (table if chip is None else table["chips"][chip])["status"]
    assert status.startswith("Approved (owner")
    assert note in status
    assert (JSON_PATH.parents[2] / note).is_file()
