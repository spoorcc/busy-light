# SPDX-License-Identifier: Apache-2.0
"""The simulator of MCUboot (mcuboot_sim.sh) must have the flash and options of the device."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PATCH = (ROOT / "scripts/mcuboot-sim-lumnal.patch").read_text(encoding="utf-8")
SCRIPT = (ROOT / "scripts/mcuboot_sim.sh").read_text(encoding="utf-8")
FLASH = (ROOT / "scripts/flash_board.sh").read_text(encoding="utf-8")
BLOCK = 0x1000


def test_the_slots_are_those_of_the_device() -> None:
    added = re.findall(r"^\+.*add_image\((\w+), (\w+), FlashId::Image\d", PATCH, re.MULTILINE)
    slots = [(int(at, 16), int(size, 16)) for at, size in added]
    trailers = re.search(r"TRAILERS=\((\w+) (\w+)\)", FLASH)
    app = re.search(r"APP_AT=(\w+)", FLASH)
    assert trailers and app
    assert [at + size - BLOCK for at, size in slots] == [int(t, 16) for t in trailers.groups()]
    assert slots[0][0] == int(app[1], 16)
    assert f'Some("{slots[0][1] // BLOCK}")' in PATCH


def test_the_features_are_the_options_of_the_bootloader() -> None:
    conf = (ROOT / "sw/app/sysbuild.conf").read_text(encoding="utf-8")
    conf += (ROOT / "sw/app/sysbuild/mcuboot.conf").read_text(encoding="utf-8")
    for option, feature in {
        "SB_CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256": "sig-ecdsa",
        "SB_CONFIG_MCUBOOT_MODE_SWAP_USING_OFFSET": "swap-offset",
        "CONFIG_BOOT_VALIDATE_SLOT0": "validate-primary-slot",
    }.items():
        assert f"\n{option}=y\n" in conf
        assert feature in SCRIPT


def test_ci_runs_it() -> None:
    text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    steps = yaml.safe_load(text)["jobs"]["bootloader-power-cuts"]["steps"]
    hit = [s for s in steps if s.get("run") == "scripts/mcuboot_sim.sh"]
    assert len(hit) == 1
    assert "continue-on-error" not in hit[0]
