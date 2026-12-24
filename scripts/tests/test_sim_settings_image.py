# SPDX-License-Identifier: Apache-2.0
"""The settings image for QEMU has the golden bytes of the firmware test (SW-023, TC-371)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import sim_settings_image as tool

SUITE = Path(__file__).resolve().parents[2] / "sw/app/tests/cfg_store/src/main.c"


def test_the_bytes_are_those_of_the_golden_test_of_the_firmware() -> None:
    text = re.search(r"first\[32\] = \{(.*?)\};", SUITE.read_text(encoding="utf-8"), re.S)
    assert text
    golden = bytes(
        ord(value[1]) if value.startswith("'") else int(value, 0)
        for value in re.findall(r"'.'|0x[0-9A-F]+|\d+", text[1])
    )
    area = tool.settings_area("abc")
    assert area[64:96] == golden
    assert (area[:4], area[32:36], area[96:100]) == (b"LMNE", b"LMNS", b"LMNC")
    assert len(area) == 8 * 4096
    assert all(area[at : at + 5] == b"LMNE\xff" for at in range(0, len(area), 4096))


@pytest.mark.parametrize("length", range(1, 33))
def test_the_image_has_a_multiple_of_32_bytes(length: int) -> None:
    assert tool.settings_area("x" * length).index(b"LMNC") % 32 == 0


def test_the_command_writes_only_the_area(tmp_path: Path) -> None:
    path = tmp_path / "flash.bin"
    path.write_bytes(bytes(0x10000))
    assert tool.main(["x", str(path), "0x4000", "level-gauge"]) == 0
    flash = path.read_bytes()
    assert flash[:0x4000] + flash[0xC000:] == bytes(0x8000)
    assert b"level-gauge" in flash[0x4000:0xC000]
    assert tool.main(["x", str(path), "0x9000", "level-gauge"]) == 1
    assert tool.main(["x"]) != 0
    with pytest.raises(ValueError, match="1 to 32"):
        tool.settings_area("")
