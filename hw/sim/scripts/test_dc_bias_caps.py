"""Tests for dc_bias_caps.py: arithmetic and requirement checks, not the assumed retention."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import dc_bias_caps as d  # noqa: E402

N_BEHIND_R_STORED = 3  # C24, C25, C26 on the stored board
MIN_PROTECTION_ROOM = 3e-6  # F left on VBUS_IC for protection parts
MIN_X7R_RETENTION = 0.99  # the 100 nF X7R part keeps its value at 5 V
ROOM_OVER_PROTECTION = 1000  # room divided by the protection-part capacitance
VBUS_PIN_SENSITIVITY_FACTOR = (
    1e4  # the U6 VBUS pin would have to be this many times the assumed value
)


def test_low_and_high_factors_by_hand():
    assert pytest.approx(0.9 * 0.85) == d.LOW
    assert pytest.approx(1.1 * 1.15) == d.HIGH


def test_c2_meets_the_usb_minimum_at_the_maker_retention():
    # 4.7 uF x 0.4705 x 0.765 = 1.692 uF
    assert d.hw015_low() == pytest.approx(1.692e-6, rel=0.002)
    assert d.hw015_low() >= d.USB_MIN


def test_c2_fails_below_its_break_even_retention():
    be = d.break_even(d.CAPS["C2"][1], d.USB_MIN)
    assert be == pytest.approx(0.278, abs=0.002)
    assert d.hw015_low(be * 0.99) < d.USB_MIN


def test_a_nominal_1uf_would_fail_the_usb_minimum():
    # the finding of the analysis: the old "1u" C2 cannot reach 1.0 uF at 5.25 V
    assert d.c_low(1e-6, d.RETENTION["C2"]) < d.USB_MIN


def test_vbus_sum_at_0v_is_inside_the_usb_maximum_with_room_for_protection_parts():
    # no-gate design: C2 and C26 only, 4.7 uF x 1.265 + 0.1 uF x 1.265 = 6.07 uF
    assert d.N_VBUS_BEHIND_R == 1
    assert d.hw015_high() == pytest.approx(6.07e-6, rel=0.005)
    assert d.USB_MAX - d.hw015_high() > MIN_PROTECTION_ROOM


def test_stored_r58_board_keeps_three_capacitors_behind_resistors():
    # C24, C25, C26 until plan 13 S4 removes C24 and C25: 4.7 uF x 1.265 + 3 x 0.1 uF x 1.265
    # = 6.33 uF
    assert d.N_VBUS_BEHIND_R_R58 == N_BEHIND_R_STORED
    assert d.hw015_high(d.N_VBUS_BEHIND_R_R58) == pytest.approx(6.33e-6, rel=0.005)


def test_c5_meets_the_regulator_minimum_effective_value():
    assert d.hw014_ldo_input() == pytest.approx(0.6737e-6, rel=0.005)
    assert d.hw014_ldo_input() > d.LDO_EFFECTIVE_MIN


def test_c5_fails_below_its_break_even_retention():
    be = d.break_even(d.CAPS["C5"][1], d.LDO_EFFECTIVE_MIN)
    assert d.hw014_ldo_input(be * 0.99) < d.LDO_EFFECTIVE_MIN


def test_populated_5v_sum_and_spare_headroom():
    # default profile r58 since plan 08 S6a: (10 + 2.2 + 36 x 0.1) uF x 1.265 = 19.99 uF
    assert d.hw014_sum_at_0v() == pytest.approx(19.99e-6, rel=0.002)
    assert d.spare_headroom() == pytest.approx(80.0e-6, rel=0.002)


def test_start_up_bound_is_above_the_populated_sum_plus_zero_spares():
    assert d.start_up_bound() > d.hw014_sum_at_0v()


def test_100n_x7r_keeps_its_value_at_5v():
    # 0.1 uF x 0.9983 x 0.765 = 76.4 nF
    assert d.c_100n_low_5v() == pytest.approx(76.4e-9, rel=0.002)
    assert d.RETENTION_100N > MIN_X7R_RETENTION


def test_spare_nominal_room_follows_the_headroom():
    # 80.0 uF / 1.265 = 63.2 uF nominal for C4 and C32 together (default profile r58)
    assert d.spare_nominal_max_at_0v() == pytest.approx(63.25e-6, rel=0.005)
    assert d.spare_nominal_max_at_0v() * d.HIGH == pytest.approx(d.spare_headroom())


def test_protection_parts_fit_in_the_usb_maximum_with_three_orders_of_margin():
    # no-gate design (DZ14 and DZ15 go with U14 and U15): 300 pF + 35 pF + 45 pF = 0.38 nF
    assert d.protection_total() == pytest.approx(0.38e-9, rel=1e-6)
    assert d.hw015_high_with_protection() < d.USB_MAX
    assert (d.USB_MAX - d.hw015_high()) / d.protection_total() > ROOM_OVER_PROTECTION


def test_stored_r58_board_protection_parts_by_hand():
    # 3 x 300 pF + 35 pF + 45 pF = 0.98 nF
    assert d.protection_total(d.PROTECTION_R58) == pytest.approx(0.98e-9, rel=1e-6)
    assert d.hw015_high_with_protection(d.N_VBUS_BEHIND_R_R58, d.PROTECTION_R58) < d.USB_MAX


def test_u6_vbus_pin_capacitance_would_need_to_be_microfarads_to_matter():
    # 10 uF - 6.07 uF - (0.38 nF - 35 pF) = 3.93 uF
    assert d.u6_vbus_break_even() == pytest.approx(3.93e-6, rel=0.005)
    assert d.u6_vbus_break_even() / d.PROTECTION["U6"] > VBUS_PIN_SENSITIVITY_FACTOR
    # stored board: 10 uF - 6.33 uF - (0.98 nF - 35 pF) = 3.67 uF
    assert d.u6_vbus_break_even(d.N_VBUS_BEHIND_R_R58, d.PROTECTION_R58) == pytest.approx(
        3.67e-6, rel=0.005
    )


R58_LED_CAPS = 36  # C8 to C23, C35 to C50, C51 to C54


def test_led_capacitor_count_follows_the_profile() -> None:
    # plan 20 S1a: the board has the same 36 LED capacitors
    assert d.led_cap_count("r58r8") == R58_LED_CAPS
    assert d.led_cap_count() == d.N_LED_CAPS
    with pytest.raises(ValueError, match="r46"):
        d.led_cap_count("r46")  # the 46 mm profile of before S6b is gone


def test_populated_5v_sum_for_the_r58_ring() -> None:
    # (10 + 2.2 + 36 x 0.1) uF x 1.265 = 19.99 uF; headroom 100 - 19.99 = 80.0 uF
    # plan 20 S1a: the board profile
    assert d.hw014_sum_at_0v("r58r8") == pytest.approx(19.99e-6, rel=0.002)
    assert d.spare_headroom("r58r8") == pytest.approx(80.0e-6, rel=0.002)


def test_led_cells_is_imported_by_a_path_insert_of_the_generator_sources():
    text = (Path(__file__).parent / "dc_bias_caps.py").read_text()
    assert '"kicad" / "gen"' in text
    assert d.led_cells.__name__ == "led_cells"
