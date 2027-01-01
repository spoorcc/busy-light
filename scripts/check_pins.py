#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the pin list of U9 with the firmware and with the datasheet (SW-009, plan 41 U11).

The list is hw/pins/u9-esp32-c6.json, one row for each GPIO: its pad, its net (null: no connection),
its use and the pull of the chip. The script checks that
- the list has each GPIO of the module one time, at the pad of the evidence file (HW-012);
- the devicetree of a build gives the inputs, the button and the pull-downs of the list, and no
  device of the firmware has one of these pins.
The comparison with the netlist comes with the schematic (plan 41 step 7).

Usage: check_pins.py [--dts BUILD/zephyr/zephyr.dts]    Exit: 0, 1 with findings, or 2.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "hw/pins/u9-esp32-c6.json"
EVIDENCE = ROOT / "hw/evidence/parts/esp32-c6-mini-1.yaml"
FIELDS = {"gpio", "pad", "net", "use", "pull"}
USES = {"input", "output", "i2c", "usb", "strap", "test_pad", "unused"}
PULLS = {"none", "up", "down"}
# the property of the node lumnal_pins for each of these nets
PROPERTIES = {
    "CC_IO_N": "cc-ok-1a5-gpios",
    "HOLD_IO": "supply-ok-gpios",
    "FAULT_IO": "fault-n-gpios",
    "BUTTON": "button-gpios",
}
ACTIVE_LOW, PULL_UP = 0x1, 0x10
FLAGS = {"CC_IO_N": ACTIVE_LOW, "HOLD_IO": 0, "FAULT_IO": 0, "BUTTON": ACTIVE_LOW | PULL_UP}


def datasheet_pads(text: str) -> dict[Any, int]:
    """GPIO to pad, from the pins of an evidence file."""
    pads: dict[Any, int] = {}
    for pin in yaml.safe_load(text)["pins"]:
        for alias in pin.get("aliases", []):
            name = re.fullmatch(r"GPIO(\d+)", alias)
            if name is not None:
                pads[int(name[1])] = int(pin["pin"])
    return pads


def list_findings(rows: list[dict[str, Any]], pads: dict[Any, int]) -> list[str]:
    findings = []
    for row in rows:
        gpio = row.get("gpio")
        if set(row) != FIELDS or row["use"] not in USES or row["pull"] not in PULLS:
            findings.append(f"GPIO{gpio}: a field is missing or has an unknown value")
            continue
        if pads.get(row["gpio"]) != row["pad"]:
            findings.append(f"GPIO{gpio}: pad {row['pad']}, the datasheet says {pads.get(gpio)}")
        if (row["net"] is None) != (row["use"] == "unused"):
            findings.append(f"GPIO{gpio}: only an unused pin has no net")
        if row["use"] == "unused" and row["pull"] != "down":
            findings.append(f"GPIO{gpio}: an unused pin needs the pull-down (SW-009)")
    for field in ("gpio", "net"):
        values = [row.get(field) for row in rows if row.get(field) is not None]
        twice = {v for v in values if values.count(v) > 1}
        findings += [f"{field} {v} is in the list two times" for v in sorted(twice, key=str)]
    missing = set(pads) - {row.get("gpio") for row in rows}
    return findings + [f"GPIO{gpio} is not in the list" for gpio in sorted(missing)]


def gpios(dts: str, name: str) -> list[tuple[int, int]]:
    """Pin and flags of each entry of a property of the node lumnal_pins."""
    node = re.search(r"lumnal_pins: .*?\n\t\};", dts, re.DOTALL)
    text = re.search(rf"\b{name} = (.*?);", node[0], re.DOTALL) if node is not None else None
    if text is None:
        return []
    found = re.findall(r"<\s*&gpio0\s+(\w+)\s+(\w+)\s*>", text[1])
    return [(int(pin, 0), int(flags, 0)) for pin, flags in found]


def dts_findings(rows: list[dict[str, Any]], dts: str) -> list[str]:
    findings = []
    by_net = {row["net"]: row for row in rows}
    for net, name in PROPERTIES.items():
        want = [(by_net[net]["gpio"], FLAGS[net])] if net in by_net else []
        got = gpios(dts, name)
        if not want or got != want:
            findings.append(f"{net}: the list says {want}, the firmware {got}")
    want_down = sorted(row["gpio"] for row in rows if row["pull"] == "down")
    got_down = sorted(pin for pin, _ in gpios(dts, "unused-io-gpios"))
    if got_down != want_down:
        findings.append(f"pull-down: the list says {want_down}, the firmware {got_down}")
    uart = re.search(r'\buart0: .*?status = "(\w+)"', dts, re.DOTALL)
    if uart is None or uart[1] != "disabled":
        findings.append("uart0 is on: it would take GPIO16 and GPIO17 (SW-009)")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", maxsplit=1)[0])
    parser.add_argument("--dts", type=Path, help="devicetree of a build for a device")
    parser.add_argument("--pins", type=Path, default=PINS)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    args = parser.parse_args(argv)
    try:
        rows = json.loads(args.pins.read_text(encoding="utf-8"))
        pads = datasheet_pads(args.evidence.read_text(encoding="utf-8"))
        dts = args.dts.read_text(encoding="utf-8") if args.dts else None
    except (OSError, ValueError) as error:
        print(f"check_pins: {error}", file=sys.stderr)
        return 2
    findings = list_findings(rows, pads)
    if dts is not None and not findings:
        findings = dts_findings(rows, dts)
    for finding in findings:
        print(f"check_pins: {finding}", file=sys.stderr)
    if not findings:
        against = "the datasheet and the firmware" if dts else "the datasheet (no firmware given)"
        print(f"check_pins: {len(rows)} pins equal {against}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
