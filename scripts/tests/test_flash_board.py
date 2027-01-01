# SPDX-License-Identifier: Apache-2.0
"""Tests of flash_board.sh (plan 40 U9): it must stop before esptool runs. No board is needed."""

import os
import struct
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHIPS = ["esp32c3", "esp32c6"]
# ets_efuse_program, ets_efuse_write_key, EFUSE_CONF and EFUSE_CMD
EFUSE = {
    "esp32c3": [0x400006D4, 0x400006DC, 0x600088CC, 0x600088D4],
    "esp32c6": [0x40000804, 0x4000080C, 0x600B09CC, 0x600B09D4],
}
EFUSE_CASES = [(chip, address) for chip in CHIPS for address in EFUSE[chip]]
CODE = "42000000 <z_cstart>:\n42000000: 00000013 nop\n"
NAMES = "42000000 T z_cstart\n42000100 T esp_efuse_utility_read_reg\n400006d4 A ets_efuse_program\n"


def config(chip: str) -> str:
    return f"CONFIG_SOC_SERIES_{chip.upper()}=y\nCONFIG_SOC_SECURE_BOOT_SUPPORTED=y\n"


REFUSED = 1
USAGE = 2


def image(folder: Path, chip: str) -> Path:
    folder.mkdir(parents=True)
    (folder / "zephyr.elf").write_text("elf")
    (folder / "zephyr.bin").write_bytes(b"\x13\x00\x00\x00")
    (folder / ".config").write_text(config(chip))
    (folder / "code").write_text(CODE)
    (folder / "names").write_text(NAMES)
    return folder


@pytest.fixture(params=CHIPS)
def chip(request: pytest.FixtureRequest) -> str:
    return str(request.param)


@pytest.fixture
def build(tmp_path: Path, chip: str) -> Path:
    """A build with a bootloader, and tools that answer with the files next to the ELF."""
    image(tmp_path / "b/mcuboot/zephyr", chip)
    (image(tmp_path / "b/app/zephyr", chip) / "zephyr.signed.bin").write_bytes(b"signed")
    for name, body in {
        "objdump": 'cat "$(dirname "$2")/code"',
        "nm": 'cat "$(dirname "$1")/names"',
        "esptool": f'echo "$@" >>{tmp_path}/calls',
    }.items():
        (tmp_path / name).write_text(f"#!/bin/sh\n{body}\n")
        (tmp_path / name).chmod(0o755)
    return tmp_path / "b"


def run(build: Path, *args: str) -> tuple[int, list[str]]:
    tools = {t.upper(): str(build.parent / t) for t in ("objdump", "nm", "esptool")}
    done = subprocess.run(
        [str(ROOT / "scripts/flash_board.sh"), *args],
        env=os.environ | tools,
        check=False,
        capture_output=True,
        text=True,
    )
    calls = build.parent / "calls"
    return done.returncode, calls.read_text().splitlines() if calls.exists() else []


@pytest.mark.parametrize("part", ["mcuboot", "app"])
@pytest.mark.parametrize(
    ("file", "more"),
    [
        ("names", "42000200 T esp_efuse_utility_burn_chip\n"),
        ("names", "42000200 t esp_efuse_write_field_blob\n"),
        (".config", "CONFIG_SECURE_BOOT=y\n"),
        (".config", "CONFIG_SECURE_FLASH_ENC_ENABLED=y\n"),
        (".config", "CONFIG_SECURE_DISABLE_JTAG=y\n"),
        (".config", "CONFIG_ESP_FLASH_ENCRYPTION=y\n"),
    ],
)
def test_an_image_that_can_lock_the_chip_is_not_flashed(
    build: Path, part: str, file: str, more: str
) -> None:
    with (build / part / "zephyr" / file).open("a") as f:
        f.write(more)
    assert run(build, str(build), "port") == (REFUSED, [])


@pytest.mark.parametrize("part", ["mcuboot", "app"])
@pytest.mark.parametrize(("chip", "address"), EFUSE_CASES)
def test_each_way_to_write_an_efuse_is_found(build: Path, part: str, address: int) -> None:
    """In the code, and as a pointer in the data."""
    folder = build / part / "zephyr"
    (folder / "code").write_text(f"{CODE}42000004: 6d4080e7 jalr 1748(ra) # {address:x} <x>\n")
    assert run(build, str(build), "port") == (REFUSED, [])
    (folder / "code").write_text(CODE)
    (folder / "zephyr.bin").write_bytes(b"\0" * 8 + struct.pack("<I", address))
    assert run(build, str(build), "port") == (REFUSED, [])


@pytest.mark.parametrize("part", ["mcuboot", "app"])
@pytest.mark.parametrize("file", ["zephyr.elf", "zephyr.bin", ".config", "code", "names"])
def test_it_refuses_what_it_cannot_search(build: Path, part: str, file: str) -> None:
    (build / part / "zephyr" / file).write_text("")
    assert run(build, str(build), "port") == (REFUSED, [])


@pytest.mark.parametrize("part", ["mcuboot", "app"])
def test_an_unknown_chip_and_two_chips_in_one_build(build: Path, chip: str, part: str) -> None:
    other = next(c for c in CHIPS if c != chip)
    for text in ("CONFIG_SOC_SERIES_ESP32S3=y\n", config(other), config(chip) + config(other)):
        (build / part / "zephyr/.config").write_text(text)
        assert run(build, str(build), "port") == (REFUSED, [])


def test_a_file_without_a_signature(build: Path) -> None:
    (build / "app/zephyr/zephyr.signed.bin").unlink()
    assert run(build, str(build), "port") == (REFUSED, [])


def test_a_good_build_is_flashed_after_the_trailers_are_erased(build: Path, chip: str) -> None:
    code, calls = run(build, str(build), "port")
    assert code == 0
    start = f"--chip {chip} --port port "
    assert calls == [
        f"{start}erase-region 0x1df000 0x1000",
        f"{start}erase-region 0x39f000 0x1000",
        f"{start}write-flash 0x0 {build}/mcuboot/zephyr/zephyr.bin "
        f"0x20000 {build}/app/zephyr/zephyr.signed.bin",
    ]


def test_a_build_without_a_bootloader(build: Path, chip: str) -> None:
    plain = build.parent / "plain"
    image(plain / "zephyr", chip)
    code, calls = run(build, str(plain), "port")
    assert code == 0
    assert calls[-1].endswith(f"write-flash 0x0 {plain}/zephyr/zephyr.bin")


def test_check_does_not_flash(build: Path) -> None:
    assert run(build, "--check", str(build)) == (0, [])
    for other in CHIPS:  # builds for both chips in one call
        image(build.parent / other / "zephyr", other)
    both = [str(build.parent / c) for c in CHIPS]
    assert run(build, "--check", *both, str(build)) == (0, [])
    assert run(build, str(build)) == (USAGE, [])
    assert run(build) == (USAGE, [])
