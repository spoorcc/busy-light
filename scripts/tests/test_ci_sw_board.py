# SPDX-License-Identifier: Apache-2.0
"""scripts/ci_sw.sh builds the application for a board that has an overlay (plan 13 S2).

CI failed with `DT_N_NODELABEL_busy_light_pins_P_unused_io_gpios_IDX_3_VAL_pin undeclared`: the
application build used `-b native_sim` (the 32-bit board), whose overlay file does not exist; the
pins of the cap logic come from `sw/app/boards/native_sim_native_64.overlay`."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ci_sw.sh"
BOARDS = ROOT / "sw" / "app" / "boards"


def build_boards() -> list[str]:
    return re.findall(r"west build -b (\S+) sw/app", SCRIPT.read_text(encoding="utf-8"))


def test_the_script_builds_the_application_at_least_once() -> None:
    assert build_boards()


def test_every_application_build_has_a_board_overlay() -> None:
    for board in build_boards():
        overlay = BOARDS / (board.replace("/", "_") + ".overlay")
        assert overlay.is_file(), f"{board}: {overlay.name} is missing"


def test_twister_and_the_application_build_use_the_same_native_board() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    twister = set(re.findall(r"-p (\S+)", text))
    assert set(build_boards()) <= twister
