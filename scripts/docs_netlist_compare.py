#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""TC-347 (plan 28): the stored netlist equals the netlist of the stored schematic.

Usage: docs_netlist_compare.py STORED EXPORTED.
Compares references, values, part numbers and net pins.
Exit 1 on a difference, 2 when a file is missing or cannot be read.
"""

from __future__ import annotations

import sys
from pathlib import Path

from docs_circuits import Netlist, read_netlist

ARGUMENTS = 2  # the stored and the exported netlist


def differences(old: Netlist, new: Netlist) -> list[str]:
    out: list[str] = []
    for ref in sorted(set(old.parts) | set(new.parts)):
        a, b = old.parts.get(ref), new.parts.get(ref)
        if a is None or b is None:
            out.append(f"{ref}: only in the {'exported' if a is None else 'stored'} netlist")
        elif (a.value, a.mpn) != (b.value, b.mpn):
            out.append(f"{ref}: value or MPN differs: {a.value} {a.mpn} / {b.value} {b.mpn}")
    for name in sorted(set(old.nets) | set(new.nets)):
        pins_old = {(n.ref, n.pin) for n in old.nets.get(name, ())}
        pins_new = {(n.ref, n.pin) for n in new.nets.get(name, ())}
        if pins_old != pins_new:
            out.append(f"net {name}: pins differ: {sorted(pins_old ^ pins_new)}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        stored, exported = (read_netlist(Path(a)) for a in argv)
    except (OSError, ValueError, IndexError) as error:
        print(f"netlist compare: NOT RUN - {error}", file=sys.stderr)
        return 2
    found = differences(stored, exported)
    print("\n".join(found) or "netlist compare: no difference")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
