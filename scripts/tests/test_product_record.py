# SPDX-License-Identifier: Apache-2.0
"""The product record of a firmware file, and which builds get one (SW-040, plan 40 section 4.2)."""

from __future__ import annotations

import re
from pathlib import Path

import product_record

APP = Path(__file__).resolve().parents[2] / "sw/app"


def test_the_bytes(tmp_path: Path) -> None:
    file = tmp_path / "record.bin"
    assert product_record.main([str(file), "1", "3"]) == 0
    assert file.read_bytes() == b"LMNL\x01\x00\x03\x00"
    assert product_record.main([str(file)]) != 0


def test_only_a_firmware_that_can_update_gets_one() -> None:
    """Lumnal would take a file without the update, and no later update could replace it."""
    kconfig = (APP / "Kconfig.lumnal").read_text(encoding="utf-8")
    before = kconfig[: kconfig.index("config MCUBOOT_EXTRA_IMGTOOL_ARGS")]
    assert re.findall(r"^if (.*)$", before, re.M)[-1] == "BOOTLOADER_MCUBOOT && LUMNAL_UPDATE"
