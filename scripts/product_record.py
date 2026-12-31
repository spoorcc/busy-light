#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write the product record of a firmware file (SW-040, SW-041, plan 40 section 4.2).

The signature covers it. Lumnal refuses a file for another product, other hardware or older data.
8 bytes, little-endian: "LMNL", the hardware, the format of the stored data.

Usage: product_record.py FILE HARDWARE DATA_FORMAT
"""

import struct
import sys
from pathlib import Path

TYPE = 0x00A0
MARK = b"LMNL"
ARGUMENTS = 3


def record(hardware: int, data_format: int) -> bytes:
    return struct.pack("<4sHH", MARK, hardware, data_format)


def main(arguments: list[str]) -> int:
    if len(arguments) != ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    Path(arguments[0]).write_bytes(record(int(arguments[1]), int(arguments[2])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
