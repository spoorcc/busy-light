#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write the public part of the key for updates as C code (SW-040, plan 40 section 5).

The build gives it the key file of the bootloader, so the firmware and the bootloader have one key.

Usage: update_key_to_c.py KEY FILE    Exit: 0, or 2 if KEY is not a key of ECDSA P-256.
"""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_update_key import public_part  # noqa: E402

ARGUMENTS = 2
# The start of the public key in DER: ecPublicKey, prime256v1, and a point that is not compressed.
P256 = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d03010703420004")
POINT = 65


def rows(data: bytes) -> str:
    parts = [data[i : i + 12] for i in range(0, len(data), 12)]
    return "\n".join("\t" + " ".join(f"0x{b:02x}," for b in part) for part in parts)


def code(der: bytes) -> str:
    return (
        "/* Made by scripts/update_key_to_c.py. Do not change it. */\n"
        '#include "update/image_sign.h"\n\n'
        f"const uint8_t image_key[IMAGE_KEY_LEN] = {{\n{rows(der[-POINT:])}\n}};\n"
        "const uint8_t image_key_hash[IMAGE_HASH_LEN] = "
        f"{{\n{rows(hashlib.sha256(der).digest())}\n}};\n"
    )


def main(arguments: list[str]) -> int:
    if len(arguments) != ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    der = public_part(Path(arguments[0]))
    if der is None or not der.startswith(P256) or len(der) != len(P256) - 1 + POINT:
        print(f"update key: {arguments[0]} is not a key of ECDSA P-256", file=sys.stderr)
        return 2
    Path(arguments[1]).write_text(code(der), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
