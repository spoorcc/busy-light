# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/check_power_budgets.py (plan 13 S2): one matching tree, trees that must fail."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import check_power_budgets as cpb
import pytest

REPO = Path(__file__).resolve().parents[2]
NOTE = "docs/journal/2026-12-05-owner-approval-s1.md"
APPROVED = f"Approved (owner, test, 2026-12-05, {NOTE}; recorded by the assistant)."
TABLE = {
    "schema": 2,
    "status": APPROVED,
    "chips": {
        "esp32c3": {
            "status": APPROVED,
            "budget_ua": {"DEFAULT": 46400, "HIGH_LOCKED": 396400, "HIGH": 896400},
        },
        "esp32c6": {
            "status": APPROVED,
            "budget_ua": {"DEFAULT": 75200, "HIGH_LOCKED": 346000, "HIGH": 846000},
        },
    },
    "led_model": {"n_led": 36, "i_ch_ua": [14400, 14400, 14400], "i_dark_ua": 1200},
}
KCONFIG = """\
menu "lumnal power cap"

config LUMNAL_BUDGET_DEFAULT_UA
\tint "default budget"
\tdefault 75200 if SOC_SERIES_ESP32C6
\tdefault 46400

config LUMNAL_BUDGET_HIGH_LOCKED_UA
\tint "high locked budget"
\tdefault 346000 if SOC_SERIES_ESP32C6
\tdefault 396400

config LUMNAL_BUDGET_HIGH_UA
\tint "high budget"
\tdefault 846000 if SOC_SERIES_ESP32C6
\tdefault 896400

config LUMNAL_HIGH_UNLOCKED
\tbool "unlock"
\tdefault n

config LUMNAL_LED_COUNT
\tint "LEDs"
\tdefault 36

config LUMNAL_LED_I_CH_UA_R
\tint "red"
\tdefault 14400

config LUMNAL_LED_I_CH_UA_G
\tint "green"
\tdefault 14400

config LUMNAL_LED_I_CH_UA_B
\tint "blue"
\tdefault 14400

config LUMNAL_LED_I_DARK_UA
\tint "dark"
\tdefault 1200

endmenu
"""
PRJ = "CONFIG_LOG=y\nCONFIG_GPIO=y\n"


def make_tree(
    tmp_path: Path,
    *,
    table: dict[str, object] | None = None,
    kconfig: str = KCONFIG,
    prj: str = PRJ,
    with_hash: bool = False,
    note: bool = True,
) -> Path:
    report = tmp_path / "docs/verification/reports/power-budget-no-gate.md"
    report.parent.mkdir(parents=True)
    report.write_text("report\n")
    data = copy.deepcopy(TABLE if table is None else table)
    if with_hash:
        data["report_sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
    (tmp_path / "docs/verification/power-budgets.json").write_text(json.dumps(data))
    (tmp_path / "sw/app").mkdir(parents=True)
    (tmp_path / "sw/app/Kconfig.lumnal").write_text(kconfig)
    (tmp_path / "sw/app/prj.conf").write_text(prj)
    if note:
        note_path = tmp_path / NOTE
        note_path.parent.mkdir(parents=True)
        note_path.write_text("owner note\n")
    return tmp_path


def check(root: Path, *extra: str) -> int:
    return cpb.main(["--root", str(root), *extra])


def test_the_repository_tree_matches_the_approved_table() -> None:
    assert cpb.main(["--root", str(REPO), "--require-approved"]) == cpb.EXIT_OK


def test_a_matching_tree_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert check(make_tree(tmp_path)) == cpb.EXIT_OK
    assert "equal power-budgets.json" in capsys.readouterr().out


def test_a_matching_tree_with_the_report_hash_passes(tmp_path: Path) -> None:
    assert check(make_tree(tmp_path, with_hash=True), "--require-approved") == cpb.EXIT_OK


def test_an_absent_hash_is_reported_as_a_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert check(make_tree(tmp_path)) == cpb.EXIT_OK
    assert "report_sha256" in capsys.readouterr().out


def test_a_changed_kconfig_default_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kconfig = KCONFIG.replace("default 396400", "default 396401")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF
    assert "LUMNAL_BUDGET_HIGH_LOCKED_UA default 396401" in capsys.readouterr().err


def test_a_changed_prj_value_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prj = PRJ + "CONFIG_LUMNAL_LED_COUNT=40\n"
    assert check(make_tree(tmp_path, prj=prj)) == cpb.EXIT_DIFF
    assert "prj.conf LUMNAL_LED_COUNT=40" in capsys.readouterr().err


def test_an_equal_prj_value_passes(tmp_path: Path) -> None:
    prj = PRJ + "CONFIG_LUMNAL_LED_COUNT=36\n"
    assert check(make_tree(tmp_path, prj=prj)) == cpb.EXIT_OK


def test_a_missing_table_row_fails(tmp_path: Path) -> None:
    table = copy.deepcopy(TABLE)
    del table["chips"]["esp32c6"]["budget_ua"]["HIGH"]  # type: ignore[index]
    assert check(make_tree(tmp_path, table=table)) == cpb.EXIT_DIFF


def test_a_missing_kconfig_row_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    kconfig = KCONFIG.replace("config LUMNAL_LED_I_DARK_UA", "config LUMNAL_OTHER")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF
    assert "no default for LUMNAL_LED_I_DARK_UA" in capsys.readouterr().err


def test_the_unlock_flag_set_in_kconfig_fails(tmp_path: Path) -> None:
    kconfig = KCONFIG.replace("default n", "default y")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF


def test_the_unlock_flag_set_in_prj_fails(tmp_path: Path) -> None:
    prj = PRJ + "CONFIG_LUMNAL_HIGH_UNLOCKED=y\n"
    assert check(make_tree(tmp_path, prj=prj)) == cpb.EXIT_DIFF


def test_a_proposed_table_passes_without_the_flag_and_fails_with_it(tmp_path: Path) -> None:
    table = copy.deepcopy(TABLE)
    table["status"] = "Proposed (assistant, not approved)"
    root = make_tree(tmp_path, table=table)
    assert check(root) == cpb.EXIT_OK
    assert check(root, "--require-approved") == cpb.EXIT_DIFF


def test_an_approved_table_without_its_note_file_fails_under_the_flag(tmp_path: Path) -> None:
    root = make_tree(tmp_path, note=False)
    assert check(root) == cpb.EXIT_OK
    assert check(root, "--require-approved") == cpb.EXIT_DIFF


def test_an_explicit_approval_note_key_is_used(tmp_path: Path) -> None:
    table = copy.deepcopy(TABLE)
    table["status"] = "Approved"
    table["approval_note"] = NOTE
    assert check(make_tree(tmp_path, table=table), "--require-approved") == cpb.EXIT_OK


def test_an_approved_table_that_names_no_note_fails_under_the_flag(tmp_path: Path) -> None:
    table = copy.deepcopy(TABLE)
    table["status"] = "Approved"
    assert check(make_tree(tmp_path, table=table), "--require-approved") == cpb.EXIT_DIFF


def test_a_report_hash_mismatch_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    table = copy.deepcopy(TABLE)
    table["report_sha256"] = "0" * 64
    assert check(make_tree(tmp_path, table=table)) == cpb.EXIT_DIFF
    assert "report_sha256" in capsys.readouterr().err


def test_a_changed_report_after_pinning_fails(tmp_path: Path) -> None:
    root = make_tree(tmp_path, with_hash=True)
    (root / "docs/verification/reports/power-budget-no-gate.md").write_text("edited\n")
    assert check(root) == cpb.EXIT_DIFF


@pytest.mark.parametrize(
    "text",
    [
        "{not json",
        "[]",
        '{"status": "Approved", "led_model": {}}',
        '{"status": "Approved", "chips": {}, "led_model": {}}',
        '{"status": "Approved", "chips": {"esp32c3": 3}, "led_model": {}}',
        '{"status": "Approved", "chips": {"esp32c3": {"status": "Approved", "budget_ua": 3}}}',
    ],
)
def test_a_malformed_table_is_a_schema_error(tmp_path: Path, text: str) -> None:
    root = make_tree(tmp_path)
    (root / "docs/verification/power-budgets.json").write_text(text)
    assert check(root) == cpb.EXIT_DIFF


@pytest.mark.parametrize(
    "mutate",
    [
        lambda t: t["chips"]["esp32c3"]["budget_ua"].__setitem__("DEFAULT", "46400"),
        lambda t: t["chips"]["esp32c6"]["budget_ua"].__setitem__("DEFAULT", True),
        lambda t: t["chips"]["esp32c6"].pop("status"),
        lambda t: t["chips"].__setitem__("ESP32C6", t["chips"].pop("esp32c6")),
        lambda t: t["led_model"].__setitem__("i_ch_ua", [14400, 14400]),
        lambda t: t.__setitem__("status", "Draft"),
        lambda t: t.__setitem__("high_unlocked", "no"),
    ],
)
def test_a_wrong_type_is_a_schema_error(tmp_path: Path, mutate: object) -> None:
    table = copy.deepcopy(TABLE)
    mutate(table)  # type: ignore[operator]
    assert check(make_tree(tmp_path, table=table)) == cpb.EXIT_DIFF


@pytest.mark.parametrize(
    "victim",
    [
        "docs/verification/power-budgets.json",
        "sw/app/Kconfig.lumnal",
        "sw/app/prj.conf",
        "docs/verification/reports/power-budget-no-gate.md",
    ],
)
def test_a_missing_file_exits_2(tmp_path: Path, victim: str) -> None:
    root = make_tree(tmp_path)
    (root / victim).unlink()
    assert check(root) == cpb.EXIT_MISSING


def test_kconfig_parser_ignores_a_default_of_another_symbol() -> None:
    text = "config OTHER\n\tdefault 5\nconfig LUMNAL_A\n\tdefault 7\n\tdefault 9\n"
    assert cpb.kconfig_defaults(text, "esp32c3") == {"A": "7"}


def test_each_chip_gets_the_first_default_that_applies() -> None:
    text = (
        "config LUMNAL_A\n\tdefault 1 if SOC_SERIES_ESP32C6\n\tdefault 2\n"
        "config LUMNAL_B\n\tdefault 3\n\tdefault 4 if SOC_SERIES_ESP32C6\n"
        "config LUMNAL_C\n\tdefault 5 if SOC_SERIES_ESP32C6\n"
        "config LUMNAL_D\n\tdefault 6 if SOC_SERIES_ESP32C6 && OTHER\n\tdefault 7\n"
    )
    c6 = cpb.kconfig_defaults(text, "esp32c6")
    assert c6 == {"A": "1", "B": "3", "C": "5", "D": "6 if SOC_SERIES_ESP32C6 && OTHER"}
    c3 = cpb.kconfig_defaults(text, "esp32c3")
    assert c3 == {"A": "2", "B": "3", "D": "6 if SOC_SERIES_ESP32C6 && OTHER"}


def test_a_changed_default_of_one_chip_fails_and_names_the_chip(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kconfig = KCONFIG.replace("default 75200 if", "default 75201 if")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF
    err = capsys.readouterr().err
    assert "esp32c6: Kconfig LUMNAL_BUDGET_DEFAULT_UA default 75201" in err
    assert "esp32c3" not in err


def test_the_values_of_the_other_chip_fail(tmp_path: Path) -> None:
    kconfig = KCONFIG.replace("\tdefault 75200 if SOC_SERIES_ESP32C6\n", "")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF


def test_a_condition_that_the_script_cannot_read_fails(tmp_path: Path) -> None:
    kconfig = KCONFIG.replace("\tdefault 46400\n", "\tdefault 46400 if LUMNAL_SIM_PANEL\n")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF


def test_a_chip_that_is_not_in_the_table_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kconfig = KCONFIG.replace("\tdefault 46400\n", "\tdefault 9 if SOC_SERIES_X\n\tdefault 46400\n")
    assert check(make_tree(tmp_path, kconfig=kconfig)) == cpb.EXIT_DIFF
    assert "default for X, which is not in the table" in capsys.readouterr().err


def test_a_budget_in_prj_conf_cannot_fit_both_chips(tmp_path: Path) -> None:
    prj = PRJ + "CONFIG_LUMNAL_BUDGET_DEFAULT_UA=46400\n"
    assert check(make_tree(tmp_path, prj=prj)) == cpb.EXIT_DIFF


def test_one_chip_without_an_approval_fails_under_the_flag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    table = copy.deepcopy(TABLE)
    table["chips"]["esp32c6"]["status"] = "Proposed"  # type: ignore[index]
    root = make_tree(tmp_path, table=table)
    assert check(root) == cpb.EXIT_OK
    assert check(root, "--require-approved") == cpb.EXIT_DIFF
    assert "esp32c6: status" in capsys.readouterr().err
