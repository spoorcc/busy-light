# SPDX-License-Identifier: Apache-2.0
"""Firmware files for the simulation, and a look at its flash with the rules of MCUboot."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from simulation import ROOT

MCUBOOT = ROOT / "bootloader/mcuboot"
KEY = MCUBOOT / "root-ec-p256.pem"
OTHER_KEY = MCUBOOT / "samples/zephyr/bad-keys/bad-ec-p256.pem"
HEADER = 32
BLOCK = 4096
SLOT, SLOT_SIZE = 0x75000, 0x69000  # slot 1 of native_sim
MAX = 322560  # 75 % of the slot
MAGIC = bytes.fromhex("77c295f360d2ef7f3552500f2cb67980")
HASH_RECORD = bytes.fromhex("10002000")


def firmware(
    size: int = 20000, version: str = "0.1.0", key: Path | None = KEY, hardware: int = 2
) -> bytes:
    """A signed file. Its code never runs."""
    code = bytes((i * 7 + (i >> 8)) & 0xFF for i in range(size))
    record = b"LMNL" + hardware.to_bytes(2, "little") + b"\x01\x00"
    command = [sys.executable, MCUBOOT / "scripts/imgtool.py", "sign", "--version", version]
    command += ["--header-size", hex(HEADER), "--pad-header", "--slot-size", "0x1c0000"]
    command += ["--align", "4", "--custom-tlv", "0x00A0", "0x" + record.hex()]
    command += ["--key", key] if key else []
    with tempfile.TemporaryDirectory() as folder:
        source, signed = Path(folder) / "code.bin", Path(folder) / "signed.bin"
        source.write_bytes(code)
        subprocess.run([*map(str, command), source, signed], check=True, capture_output=True)
        return signed.read_bytes()


def hash_of(file: bytes) -> str:
    """The first 8 digits, as the page shows them."""
    at = file.index(HASH_RECORD, HEADER + int.from_bytes(file[12:16], "little"))
    return file[at + 4 : at + 8].hex()


def next_start(flash: Path, file: bytes) -> str:
    """What the bootloader finds in slot 1: "old" (no mark), "new", or "damaged"."""
    slot = flash.read_bytes()[SLOT : SLOT + SLOT_SIZE]
    if slot[-16:] != MAGIC or slot[-40] == 0xFF:
        return "old"  # without the kind of the swap, MCUboot does nothing
    return "new" if slot[BLOCK : BLOCK + len(file)] == file else "damaged"
