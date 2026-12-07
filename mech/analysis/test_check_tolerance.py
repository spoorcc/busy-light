# SPDX-License-Identifier: Apache-2.0
"""Tests for check_tolerance.py (MECH-004, MECH-007, MECH-009)."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tolerance as ct  # noqa: E402
import housing_params as p  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_WC_GAP = 1.38
EPS = 0.01


def test_working_geometry_passes() -> None:
    _, fail = ct.run()
    assert fail == []


def test_pcb_gap_matches_concept_report() -> None:
    assert abs(ct.pcb_gap()["wc"] - EXPECTED_WC_GAP) < EPS


def test_small_window_fails(monkeypatch) -> None:
    monkeypatch.setattr(p, "WIN_W", 13.2)
    monkeypatch.setattr(p, "WIN_H", 7.3)
    _, fail = ct.run()
    assert any("USB-C" in f for f in fail)


def test_thin_floor_skin_fails(monkeypatch) -> None:
    monkeypatch.setattr(p, "BAY_DEPTH", 1.5)
    _, fail = ct.run()
    assert any("skin" in f for f in fail)


def test_label_outside_ring_fails(monkeypatch) -> None:
    monkeypatch.setattr(p, "LABEL_CIRCLE_D", 36.0)
    _, fail = ct.run()
    assert any("label" in f for f in fail)


def test_big_board_binds(monkeypatch) -> None:
    monkeypatch.setattr(p, "D_PCB", p.D_PCB + 3.0)  # 3 mm larger than the board
    _, fail = ct.run()
    assert any("PCB binds" in f for f in fail)


def test_window_has_reserve_at_worst_case() -> None:
    u = ct.usb_window()
    assert u["slack"] - u["need_wc"] >= 0.1 - 1e-9


def test_spigot_binds_when_clearance_small(monkeypatch) -> None:
    monkeypatch.setattr(p, "SPIGOT_CLEAR", 0.25)
    _, fail = ct.run()
    assert any("spigot" in f for f in fail)


def test_thin_skirt_fails(monkeypatch) -> None:
    monkeypatch.setattr(p, "SKIRT_T", 0.6)
    _, fail = ct.run()
    assert any("skirt" in f for f in fail)


def test_steep_ledge_fails(monkeypatch) -> None:
    monkeypatch.setattr(p, "LEDGE_Z", 13.6)
    _, fail = ct.run()
    assert any("ledge" in f for f in fail)


# Centre button chains (plan 09 section 3.4, informational)
BUTTON_VERTICAL_WC = 1.41
BUTTON_VERTICAL_RSS = 0.6017
BUTTON_LATERAL_WC = 3.05
BUTTON_LATERAL_RSS = 2.0402
NOMINAL_RECESS = 0.30
RECESS_WC = 0.10


def test_button_vertical_chain_matches_hand_values() -> None:
    chain = ct.button_vertical_chain(ct.BUTTON_VERTICAL)
    assert abs(chain["wc"] - BUTTON_VERTICAL_WC) < EPS / 10
    assert abs(chain["rss"] - BUTTON_VERTICAL_RSS) < EPS / 10


def test_button_lateral_chain_matches_hand_values() -> None:
    chain = ct.button_lateral_chain(ct.BUTTON_LATERAL)
    assert abs(chain["wc"] - BUTTON_LATERAL_WC) < EPS / 10
    assert abs(chain["rss"] - BUTTON_LATERAL_RSS) < EPS / 10


def test_nominal_lateral_gap_value_is_the_housing_value() -> None:
    assert abs(ct.BUTTON_LATERAL["pcb_wall_gap"] - ct.pcb_gap()["nominal"]) < EPS / 10
    assert abs(ct.BUTTON_LATERAL["spigot_play"] - ct.spigot()["play_max"]) < EPS / 10


def test_button_values_are_tied_to_the_housing_tolerances() -> None:
    v = ct.BUTTON_VERTICAL
    assert abs(v["pcb_post"] - (p.TOL_FDM_FINE + p.TOL_PCB_T)) < EPS / 10
    assert v["lid_ledge"] == p.TOL_FDM
    assert v["lid_plate"] == p.TOL_FDM_FINE
    assert v["disc_plunger"] == p.TOL_FDM_FINE
    assert ct.BUTTON_LATERAL["plunger_tip"] == p.TOL_PLACE


def test_recess_ignores_the_ledge_that_moves_disc_and_band_together() -> None:
    tol = dict(ct.BUTTON_VERTICAL)
    base = ct.recess_worst_case(NOMINAL_RECESS, tol)
    tol["lid_ledge"] = 5.0
    assert ct.recess_worst_case(NOMINAL_RECESS, tol) == base


def test_recess_worst_case_keeps_the_nominal_step_minus_the_plate_term() -> None:
    assert abs(ct.recess_worst_case(NOMINAL_RECESS, ct.BUTTON_VERTICAL) - RECESS_WC) < EPS / 10


def test_button_chains_need_every_key() -> None:
    partial = {k: v for k, v in ct.BUTTON_VERTICAL.items() if k != "switch_height"}
    try:
        ct.button_vertical_chain(partial)
    except KeyError as exc:
        assert "switch_height" in str(exc)
    else:
        raise AssertionError("a missing key must raise KeyError")


def test_button_chains_are_not_part_of_run() -> None:
    out, fail = ct.run()
    assert fail == []
    assert not any("button" in line.lower() for line in out)


def load_mech_outline() -> ModuleType:
    """The board model of the spike (plan 08 section S), loaded by path."""
    path = ROOT / "hw" / "kicad" / "gen" / "mech_outline.py"
    spec = importlib.util.spec_from_file_location("mech_outline", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("mech_outline", mod)  # a dataclass in the module looks itself up here
    spec.loader.exec_module(mod)
    return mod


def test_profile_r58_is_tied_to_the_board_model() -> None:
    """Plan 08 section S item 6: the round 58.5 mm board and its housing use one set of numbers."""
    mo = load_mech_outline()
    r58 = mo.prof("r58r8")  # plan 20 S1a: the board profile (same radius, outline and wall)
    assert 2 * r58.r_pcb == p.PROFILE_R58.D_PCB
    assert 2 * r58.r_out == p.PROFILE_R58.D_OUT
    assert r58.t_wall == p.PROFILE_R58.WALL
    got = (p.PROFILE_R58.D_PCB, p.PROFILE_R58.D_OUT, p.PROFILE_R58.WALL)
    assert got == (58.5, 65.5, 1.6)
    largest = mo.largest_dim_mm(mo.j1_mouth_r("r58r8"), "r58r8")
    assert largest <= mo.m("MAX_DIM_MECH001")  # MECH-001 66 mm


def test_profile_r58_carries_the_tolerances_of_the_module() -> None:
    for name in ("TOL_FDM", "TOL_PCB_D", "TOL_PLACE"):
        assert getattr(p.PROFILE_R58, name) == getattr(p, name), name


def test_pcb_gap_of_the_r58_board_is_1_9_mm_nominal() -> None:
    g = ct.pcb_gap(params=p.PROFILE_R58)
    assert g["nominal"] == pytest.approx(1.90)
    # the worst case is recorded, not judged: (62.3 - 0.3 - (58.5 + 0.15)) / 2 - 0.3 = 1.375 mm
    assert g["wc"] == pytest.approx(1.375)
    assert g["wc"] < g["rss"] < g["nominal"]


def test_pcb_gap_default_is_the_r58_housing() -> None:
    # since 2026-12-07 the generators use the r58 board (test_housing_r58.py)
    assert ct.pcb_gap() == ct.pcb_gap(params=p.PROFILE_R58)
    assert ct.pcb_gap()["nominal"] == pytest.approx(1.9)  # (65.5 - 3.2 - 58.5) / 2


# Centre button in the lid (plan 17, informational like the chains above)
TILT_WALK = (14.95 - 8.3) * (0.5 + 0.2) / (2 * 12.4)  # column length x largest disc tilt
LATERAL_LOCATED_WC = 0.4 + 0.3 + 0.075 + 0.1 + 0.65 + 0.7 + TILT_WALK + 0.3
LATERAL_LOCATED_RSS = (
    0.4**2 + 0.3**2 + 0.075**2 + 0.1**2 + 0.65**2 + 0.7**2 + TILT_WALK**2 + 0.3**2
) ** 0.5
STOP_CHAIN_WC = 1.01
STOP_CHAIN_RSS = 0.5311


def test_located_lateral_chain_matches_hand_values() -> None:
    chain = ct.button_lateral_chain_located(ct.BUTTON_LATERAL_LOCATED)
    assert chain["wc"] == pytest.approx(2.7127, abs=1e-4)
    assert chain["wc"] == pytest.approx(LATERAL_LOCATED_WC)
    assert chain["rss"] == pytest.approx(LATERAL_LOCATED_RSS)
    assert chain["rss"] == pytest.approx(1.1417, abs=1e-4)


def test_located_lateral_values_are_tied_to_the_housing() -> None:
    lat = ct.BUTTON_LATERAL_LOCATED
    # three hooks at 120 degrees: a shift between two hooks is the clearance / cos 60
    assert lat["hook_clearance"] == pytest.approx(2 * p.HOOK_CLEAR)
    assert lat["hook_position"] == p.TOL_FDM
    assert lat["pcb_outline"] == pytest.approx(p.TOL_PCB_D / 2)
    assert lat["switch_placement"] == p.SW_PLACE
    assert lat["spigot_play"] == pytest.approx(ct.spigot()["play_max"])
    assert lat["disc_in_bore"] == pytest.approx(p.CENTRE_CLEAR + p.TOL_FDM)
    assert lat["tilt_walk"] == pytest.approx(TILT_WALK)
    assert lat["plunger_tip"] == p.TOL_PLACE


def test_module_chain_is_the_board_and_lid_part_of_the_located_chain() -> None:
    assert pytest.approx(0.4 + 0.3 + 0.075 + 0.1 + 0.65) == ct.MODULE_LATERAL


def test_stop_chain_matches_hand_values() -> None:
    chain = ct.button_stop_chain(ct.BUTTON_STOP)
    assert chain["wc"] == pytest.approx(STOP_CHAIN_WC, abs=1e-6)
    assert chain["rss"] == pytest.approx(STOP_CHAIN_RSS, abs=1e-4)
    for k in ct.BUTTON_STOP_KEYS:
        assert ct.BUTTON_STOP[k] == ct.BUTTON_VERTICAL[k]
    assert "lid_plate" not in ct.BUTTON_STOP_KEYS  # the disc rests on the plate underside


def test_stop_window_of_the_working_values_does_not_close() -> None:
    """Plan 17 section 4.4: a rigid plunger cannot both always click and never bottom the B3U."""
    w = ct.button_stop_window(
        stop_travel_mm=p.STOP_TRAVEL,
        plunger_gap_mm=p.PLUNGER_GAP,
        click_max_mm=p.SW_CLICK_MAX,
        free_travel_mm=p.SW_FREE_TRAVEL,
        chain_mm=STOP_CHAIN_WC,
        stop_tol_mm=p.STOP_TOL,
        board_float_mm=p.BOARD_FLOAT,
    )
    assert w["click_margin"] == pytest.approx(0.3 - 1.46)
    assert w["switch_margin"] == pytest.approx(0.4 - 1.61 - 0.4)
    assert w["rest_gap_min"] == pytest.approx(0.1 - 1.01 - 0.4)


def test_stop_window_without_tolerance_is_the_switch_window() -> None:
    w = ct.button_stop_window(0.5, 0.1, 0.35, 0.4, 0.0, 0.0)
    assert w["click_margin"] == pytest.approx(0.05)
    assert w["switch_margin"] == pytest.approx(0.0)
    assert w["rest_gap_min"] == pytest.approx(0.1)


def test_board_float_only_hurts_the_rest_gap_and_the_switch() -> None:
    a = ct.button_stop_window(0.5, 0.1, 0.35, 0.4, 0.2, 0.1)
    b = ct.button_stop_window(0.5, 0.1, 0.35, 0.4, 0.2, 0.1, board_float_mm=0.4)
    assert b["click_margin"] == pytest.approx(a["click_margin"])
    assert b["switch_margin"] == pytest.approx(a["switch_margin"] - 0.4)
    assert b["rest_gap_min"] == pytest.approx(a["rest_gap_min"] - 0.4)


def test_board_float_is_the_hook_lip_height() -> None:
    assert pytest.approx(0.4) == p.BOARD_FLOAT  # housing.py: the lip at the board top + 0.4


def test_stop_window_margins_sum_to_the_switch_window_minus_the_tolerances() -> None:
    for stop, gap, chain, tol in (
        (0.5, 0.1, 1.01, 0.2),
        (0.8, 0.3, 0.2, 0.05),
        (0.3, 0.0, 0.0, 0.1),
    ):
        w = ct.button_stop_window(stop, gap, 0.35, 0.4, chain, tol)
        total = w["click_margin"] + w["switch_margin"]
        assert total == pytest.approx(0.4 - 0.35 - 2 * chain - 2 * tol)


def test_disc_gap_range_of_the_working_values() -> None:
    g = ct.disc_gap_range(p.DISC_GAP, ct.DISC_GAP_TOL)
    assert g["min"] == pytest.approx(-0.30)  # the gap can close: the disc can touch the aperture
    assert g["max"] == pytest.approx(1.10)
    assert g["rss_min"] == pytest.approx(0.4 - 0.4528, abs=1e-4)
    assert g["rss_max"] == pytest.approx(0.4 + 0.4528, abs=1e-4)


def test_disc_gap_terms_are_tied_to_the_housing() -> None:
    assert ct.DISC_GAP_TOL["aperture"] == pytest.approx(p.TOL_FDM / 2)
    assert ct.DISC_GAP_TOL["disc"] == pytest.approx(p.TOL_FDM / 2)
    assert ct.DISC_GAP_TOL["centring"] == pytest.approx(p.BORE_R - p.FLANGE_R_OUT)


def test_disc_gap_needs_every_key() -> None:
    with pytest.raises(KeyError):
        ct.disc_gap_range(0.4, {"aperture": 0.15, "disc": 0.15})


def test_centring_clearance_stays_open_at_the_fdm_worst_case() -> None:
    assert p.CENTRE_CLEAR - p.TOL_FDM > 0  # bore and flange each off by half the tolerance


def test_flange_covers_the_aperture_at_the_largest_disc_shift() -> None:
    shift = p.CENTRE_CLEAR + p.TOL_FDM
    assert p.FLANGE_OVERLAP - shift > 0


def test_stop_bump_shear_at_the_overload() -> None:
    # 20 N on three bumps of 2.0 mm x 0.4 mm root (0.05 mm clear of each groove face): 8.33 MPa
    assert pytest.approx(p.STOP_GROOVE_H - 0.1) == p.STOP_BUMP_H
    assert ct.stop_bump_shear_mpa(20.0) == pytest.approx(20.0 / (3 * 2.0 * 0.4))
    assert ct.stop_bump_shear_mpa(20.0) < 0.5 * 40.0  # half the assumed PETG yield (plan 09 A2)


def test_centre_button_checks_are_not_part_of_run() -> None:
    out, fail = ct.run()
    assert fail == []
    assert not any("disc" in line.lower() or "plunger" in line.lower() for line in out)
