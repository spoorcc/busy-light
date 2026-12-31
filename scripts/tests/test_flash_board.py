# SPDX-License-Identifier: Apache-2.0
"""Tests of flash_board.sh (plan 40 U9): it must stop before esptool runs. No board is needed."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = "CONFIG_SOC_SERIES_ESP32C3=y\nCONFIG_SOC_SECURE_BOOT_SUPPORTED=y\n"
CODE = "42000000 <z_cstart>:\n42000000: 00000013 nop\n"
NAMES = "42000000 T z_cstart\n42000100 T esp_efuse_utility_read_reg\n400006d4 A ets_efuse_program\n"
REFUSED = 1
USAGE = 2


def image(folder: Path) -> Path:
    folder.mkdir(parents=True)
    (folder / "zephyr.elf").write_text("elf")
    (folder / "zephyr.bin").write_bytes(b"\x13\x00\x00\x00")
    (folder / ".config").write_text(CONFIG)
    (folder / "code").write_text(CODE)
    (folder / "names").write_text(NAMES)
    return folder


@pytest.fixture
def build(tmp_path: Path) -> Path:
    """A build with a bootloader, and tools that answer with the files next to the ELF."""
    image(tmp_path / "b/mcuboot/zephyr")
    (image(tmp_path / "b/app/zephyr") / "zephyr.signed.bin").write_bytes(b"signed")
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
        ("code", "42000004: 6d4080e7 jalr 1748(ra) # 400006d4 <ets_efuse_program>\n"),
        ("code", "42000004: 6dc080e7 jalr 1756(ra) # 400006dc <ets_efuse_write_key>\n"),
        ("code", "42000004: 0ce7a623 sw a4,204(a5) # 600088cc <EFUSE+0xcc>\n"),
        ("code", "42000004: 0ce7aa23 sw a4,212(a5) # 600088d4 <EFUSE+0xd4>\n"),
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
def test_a_pointer_to_the_function_is_found(build: Path, part: str) -> None:
    (build / part / "zephyr/zephyr.bin").write_bytes(b"\0" * 8 + bytes.fromhex("d4060040"))
    assert run(build, str(build), "port") == (REFUSED, [])


@pytest.mark.parametrize("part", ["mcuboot", "app"])
@pytest.mark.parametrize("file", ["zephyr.elf", "zephyr.bin", ".config", "code", "names"])
def test_it_refuses_what_it_cannot_search(build: Path, part: str, file: str) -> None:
    (build / part / "zephyr" / file).write_text("")
    assert run(build, str(build), "port") == (REFUSED, [])


def test_another_chip_and_a_file_without_a_signature(build: Path) -> None:
    (build / "app/zephyr/.config").write_text("CONFIG_SOC_SERIES_ESP32C6=y\n")
    assert run(build, str(build), "port") == (REFUSED, [])
    (build / "app/zephyr/.config").write_text(CONFIG)
    (build / "app/zephyr/zephyr.signed.bin").unlink()
    assert run(build, str(build), "port") == (REFUSED, [])


def test_a_good_build_is_flashed_after_the_trailers_are_erased(build: Path) -> None:
    code, calls = run(build, str(build), "port")
    assert code == 0
    start = "--chip esp32c3 --port port "
    assert calls == [
        f"{start}erase-region 0x1df000 0x1000",
        f"{start}erase-region 0x39f000 0x1000",
        f"{start}write-flash 0x0 {build}/mcuboot/zephyr/zephyr.bin "
        f"0x20000 {build}/app/zephyr/zephyr.signed.bin",
    ]


def test_a_build_without_a_bootloader(build: Path) -> None:
    plain = build.parent / "plain"
    image(plain / "zephyr")
    code, calls = run(build, str(plain), "port")
    assert code == 0
    assert calls[-1].endswith(f"write-flash 0x0 {plain}/zephyr/zephyr.bin")


def test_check_does_not_flash(build: Path) -> None:
    assert run(build, "--check", str(build)) == (0, [])
    assert run(build, str(build)) == (USAGE, [])
    assert run(build) == (USAGE, [])
