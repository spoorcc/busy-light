# SPDX-License-Identifier: Apache-2.0
"""Tests of check_pins.py (plan 41 U11): the real list, and lists and devicetrees that must fail."""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_pins as pins  # noqa: E402

USAGE = 2
GPIOS = 22
ROWS: list[dict[str, Any]] = json.loads(pins.PINS.read_text(encoding="utf-8"))
PADS = pins.datasheet_pads(pins.EVIDENCE.read_text(encoding="utf-8"))
# SW-009 as changed by D145
PULL_DOWN = {2, 3, 4, 5, 15, 16, 17, 20, 21, 22, 23}
DTS = (
    "\tlumnal_pins: lumnal-pins {\n"
    "\t\tcc-ok-1a5-gpios = < &gpio0 0x0 0x1 >;  /* x */\n"
    "\t\tsupply-ok-gpios = < &gpio0 0x13 0x0 >;\n"
    "\t\tfault-n-gpios = < &gpio0 0x7 0x0 >;\n"
    "\t\tbutton-gpios = < &gpio0 0xe 0x11 >;\n"
    "\t\tunused-io-gpios = "
    + ",\n\t\t ".join(f"< &gpio0 {p:#x} 0x0 >" for p in sorted(PULL_DOWN))
    + ";\n\t};\n"
    'uart0: uart@60000000 {\n\tstatus = "disabled";\n};\n'
)


def test_the_list_agrees_with_the_datasheet_and_the_requirement() -> None:
    assert pins.list_findings(ROWS, PADS) == []
    assert len(ROWS) == len(PADS) == GPIOS
    assert {row["gpio"] for row in ROWS if row["pull"] == "down"} == PULL_DOWN


def test_the_firmware_file_has_the_pins_of_the_list() -> None:
    """Without a build: the numbers of sw/app/boards/pins_esp32c6.dtsi."""
    text = (ROOT / "sw/app/boards/pins_esp32c6.dtsi").read_text(encoding="utf-8")
    numbers = {int(n) for n in re.findall(r"<&gpio0 (\d+) ", text)}
    assert numbers == PULL_DOWN | {0, 7, 14, 19}


def test_the_devicetree_of_a_build() -> None:
    assert pins.dts_findings(ROWS, DTS) == []


@pytest.mark.parametrize(
    ("old", "new", "what"),
    [
        ("< &gpio0 0x13 0x0 >", "< &gpio0 0x12 0x0 >", "HOLD_IO"),
        ("< &gpio0 0x0 0x1 >", "< &gpio0 0x0 0x0 >", "CC_IO_N"),
        ("< &gpio0 0xe 0x11 >", "< &gpio0 0xe 0x1 >", "BUTTON"),
        ("fault-n-gpios = < &gpio0 0x7 0x0 >;", "", "FAULT_IO"),
        ("< &gpio0 0x17 0x0 >", "< &gpio0 0x12 0x0 >", "pull-down"),
        ('"disabled"', '"okay"', "uart0"),
        ("uart0: ", "uart1: ", "uart0"),
    ],
)
def test_a_wrong_devicetree(old: str, new: str, what: str) -> None:
    assert old in DTS
    findings = pins.dts_findings(ROWS, DTS.replace(old, new))
    assert len(findings) == 1
    assert what in findings[0]


@pytest.mark.parametrize(
    ("gpio", "field", "value"),
    [
        (7, "pad", 17),
        (7, "net", "HOLD_IO"),
        (7, "net", None),
        (2, "net", "X"),
        (2, "pull", "none"),
        (2, "pull", "strong"),
        (2, "use", "spare"),
        (2, "gpio", 24),
    ],
)
def test_a_wrong_list(gpio: int, field: str, value: object) -> None:
    rows = copy.deepcopy(ROWS)
    next(row for row in rows if row["gpio"] == gpio)[field] = value
    assert pins.list_findings(rows, PADS)


def test_a_missing_or_double_row() -> None:
    assert pins.list_findings(ROWS[1:], PADS) == ["GPIO0 is not in the list"]
    assert "gpio 0 is in the list two times" in pins.list_findings([*ROWS, ROWS[0]], PADS)
    row = {k: v for k, v in ROWS[0].items() if k != "use"}
    assert pins.list_findings([row, *ROWS[1:]], PADS)


def test_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dts = tmp_path / "zephyr.dts"
    dts.write_text(DTS, encoding="utf-8")
    assert pins.main([]) == 0
    assert "no firmware given" in capsys.readouterr().out
    assert pins.main(["--dts", str(dts)]) == 0
    dts.write_text("", encoding="utf-8")
    assert pins.main(["--dts", str(dts)]) == 1
    assert pins.main(["--dts", str(tmp_path / "none")]) == USAGE
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    assert pins.main(["--pins", str(tmp_path / "bad.json")]) == USAGE
