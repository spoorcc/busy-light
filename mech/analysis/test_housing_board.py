# SPDX-License-Identifier: Apache-2.0
"""The generators make the housing of the stored round 58.5 mm board.

MECH-001 (largest dimension at most 66 mm), MECH-009 (snap hooks on the board edge), MECH-004
(USB-C window); ADR-0027 (round 58.5 mm board in a 65.5 mm housing). The board model reserves the
hook and post places (mech_outline hook_keepouts and post_keepouts); the housing must use them.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import housing_params as p  # noqa: E402
from test_check_tolerance import load_mech_outline  # noqa: E402


def test_generators_use_the_board_and_housing() -> None:
    mo = load_mech_outline()
    assert (2 * mo.R_PCB, 2 * mo.R_OUT, mo.T_WALL) == (p.D_PCB, p.D_OUT, p.WALL)


def test_posts_sit_in_the_bottom_keepouts_of_the_board() -> None:
    mo = load_mech_outline()
    assert tuple(p.POST_DEG) == tuple(mo.m("POST_AZ"))  # 30, 150, 270: off the antenna and J1
    assert pytest.approx(mo.r_post()) == p.POST_R  # R_PCB - 2.0 = 27.25
    for az, r0, r1, half in mo.post_keepouts():
        assert az in p.POST_DEG
        assert r0 - 1e-9 <= p.POST_R - p.POST_PAD_R / 2
        assert r1 + 1e-9 >= p.POST_R + p.POST_PAD_R / 2
        assert half + 1e-9 >= p.POST_PAD_W / 2


def test_hooks_sit_in_the_top_keepouts_of_the_board() -> None:
    mo = load_mech_outline()
    assert tuple(p.HOOK_DEG) == tuple(mo.m("POST_AZ"))
    assert pytest.approx(mo.R_PCB) == p.HOOK_R
    for az, r0, _r1, half in mo.hook_keepouts():
        assert az in p.HOOK_DEG
        assert r0 - 1e-9 <= p.HOOK_R - p.HOOK_LIP  # the lip stays inside the keep-out strip
        assert half + 1e-9 >= p.HOOK_W / 2


def test_module_standin_is_the_whole_module_at_the_board_edge() -> None:
    mo = load_mech_outline()
    x0, y0, x1, y1 = mo.module_rect()  # antenna end at -X
    assert pytest.approx(-x1, abs=0.05) == p.MOD_INNER_R
    assert pytest.approx(x1 - x0) == p.MOD_STANDIN_L
    assert pytest.approx((y1 - y0) / 2) == p.MOD_HALF_W
    assert p.MOD_INNER_R + p.MOD_STANDIN_L <= p.D_PCB / 2 + 0.01  # inside the board circle at y = 0


def test_usb_opening_is_centred_on_the_receptacle() -> None:
    # J1 GCT USB4085 3D model on the stored board (kicad-cli glb export, 2026-12-07): shell 1.8 to
    # 5.0 mm above the board underside, centred on the housing X axis, 9.0 mm wide.
    assert pytest.approx(p.Z_PCB_BOT + p.J1_ZC_ABOVE_PCB_BOT) == p.USB_ZC
    assert pytest.approx(3.4) == p.J1_ZC_ABOVE_PCB_BOT


def test_the_key_fits_the_notch_of_the_board() -> None:
    mo = load_mech_outline()
    assert (mo.m("NOTCH_AZ"), mo.m("NOTCH_R")) == (p.KEY_DEG, p.KEY_NOTCH_R)
    assert p.KEY_R < p.KEY_NOTCH_R


def test_lips_and_springs_cover_the_hook_places_of_the_board() -> None:
    assert set(p.HOOK_DEG) == {a % 360 for a in (p.LIP_DEG[0], *p.SPRING_DEG)}


def test_largest_dimension_meets_mech_001() -> None:
    mo = load_mech_outline()
    assert mo.m("MAX_DIM_MECH001") >= p.D_OUT
