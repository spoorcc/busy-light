#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Writes settings with the name of a flow into a flash image (plan 33 section 4.1, SW-023).

For the check of the ESP32-C3 image in QEMU (scripts/sim_target.sh). It makes the bytes from the
layout in the plan and not with code of the firmware, so it also checks that the two agree.
Usage: sim_settings_image.py FLASH_IMAGE OFFSET FLOW_NAME
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

SECTORS, SECTOR = 8, 4096
RECORD_FLOW = 1
NAME_MAX = 32
ARGUMENTS = 4


def part(text: bytes) -> bytes:
    """The mark of a sector, and the first and the last part of a slot."""
    return text.ljust(32, b"\xff")


def padded(data: bytes, size: int) -> bytes:
    return data + bytes(-len(data) % size)


def settings_area(name: str, sequence: int = 1) -> bytes:
    data = name.encode("ascii")
    if not 1 <= len(data) <= NAME_MAX:
        raise ValueError("the name of a flow has 1 to 32 characters")
    payload = padded(struct.pack("<HH", RECORD_FLOW, len(data)) + data, 4)
    head = struct.pack("<4sIHBB", b"LMN1", sequence, len(payload), 1, 0)
    # the CRC takes the last 4 bytes of the image, whose size is a multiple of 32
    body = padded(head + payload + bytes(4), 32)[:-4]
    image = body + struct.pack("<I", zlib.crc32(body))
    first = part(b"LMNE") + part(b"LMNS") + image + part(b"LMNC")
    blank = part(b"LMNE").ljust(SECTOR, b"\xff")
    return first.ljust(SECTOR, b"\xff") + blank * (SECTORS - 1)


def main(argv: list[str]) -> int:
    if len(argv) != ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    path, offset, area = Path(argv[1]), int(argv[2], 0), settings_area(argv[3])
    flash = bytearray(path.read_bytes())
    if offset + len(area) > len(flash):
        print("sim_settings_image: the area is not in the flash image", file=sys.stderr)
        return 1
    flash[offset : offset + len(area)] = area
    path.write_bytes(flash)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
