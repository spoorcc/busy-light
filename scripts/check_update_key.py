#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refuse a key for firmware updates that everybody has (SW-044, plan 40, D132).

MCUboot publishes its test keys with the private part. The check compares the public part of KEY
with that of each key file in the folder of MCUboot, so a copy with another name is found too.

Usage: check_update_key.py KEY MCUBOOT_FOLDER    Exit: 0, 1 for a published key, or 2.
"""

import subprocess
import sys
from pathlib import Path

ARGUMENTS = 2


def public_part(key: Path) -> bytes | None:
    """The public key in DER, of a file with a private or a public key. None: not a key."""
    for kind in ([], ["-pubin"]):
        done = subprocess.run(
            ["openssl", "pkey", *kind, "-in", str(key), "-passin", "pass:", "-pubout"]
            + ["-outform", "DER"],
            check=False,
            capture_output=True,
        )
        if done.returncode == 0:
            return done.stdout
    return None


def main(arguments: list[str]) -> int:
    if len(arguments) != ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    key = public_part(Path(arguments[0]))
    published = {public_part(p): p.name for p in sorted(Path(arguments[1]).rglob("*.pem"))}
    published.pop(None, None)
    if key is None or not published:
        what = "the key cannot be read" if key is None else "no published keys to compare with"
        print(f"update key: {what}", file=sys.stderr)
        return 2
    if key in published:
        print(f"update key: this is {published[key]} of MCUboot. Everybody has it", file=sys.stderr)
        return 1
    print(f"update key: not one of the {len(published)} published keys")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
