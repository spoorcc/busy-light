#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the board: every fitted pin and passive against the limit of its datasheet (HW-003, HW-013, HW-020).

The idea follows PCBUnit (arXiv 2612.27211, known here from search summaries of the abstract, not the paper): the
datasheet is the test oracle, the harness grades, and a part without a limit is a visible gap. Steady state only.

Usage: python3 pin_limits.py      print the tables as Markdown
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import avl  # noqa: E402
import hold_ok_divider as divider  # noqa: E402
import parasitics  # noqa: E402
import worst_case as wc  # noqa: E402

V5 = wc.VBUS_MAX  # highest VBUS of a USB source; +5V follows it
V3 = wc.LDO_HI
VDD_U1 = min(V5, divider.VZ_MAX)
USB_SIGNAL = 3.6  # highest level of USB full speed signalling
SURGE_V = 14.0  # TVS1 clamp at 20 A (journal 2026-12-21 D5); what the plug-in ring reaches is measured (TC-217)
R_POWER_W, R_VOLT = 0.0625, 50.0  # the smallest rating of any chip resistor on the board (0402)
SHUNT_W, SHUNT_A = 1.0, 1.72
# Rated voltage by part number, decoded from the part number; a part change makes the script fail until it is added.
CAP_VOLTS = {
    "CL05B104KO5NNNC": 16,
    "CC0603KRX7R9BB104": 50,
    "CL10A106KP8NNNC": 10,
    "CL21A106KAYNNNE": 25,
    "CL05A105KA5NQNC": 25,
    "CL10A225KO8NNNC": 16,
    "CL10A475KO8NNNC": 16,
    "0402B102K500NT": 50,
    "GRM3195C1H683JA05D": 50,
}
# Fitted parts that this script cannot grade, and why. Test points, fiducials and the button contacts need no limit.
NO_LIMIT = {
    "TVS1": "fitted part H5VHD3BC has no claim in the evidence register (5 V stand-off below the 5.5 V maximum, journal D5)",
    "TVS2": "fitted part H3V3SD3B has no claim in the evidence register (3.3 V stand-off, the line idles at up to 3.35 V)",
    "DZ1": "fitted part BZT52C5V1S has no claim in the evidence register (cited by hash in worst_case.py only)",
    "SW1": "a switch contact to ground behind R12; no voltage limit claimed",
}
# Why a resistor over 62.5 mW stays within its rating unless something else has failed.
FAULT_NOTES = {
    "R24": "needs two faults: CC shorted to VBUS and the far end to ground (the source limits the CC current)",
    "R25": "needs two faults: CC shorted to VBUS and the far end to ground (the source limits the CC current)",
}
# (pins, evidence file, claim) per part
PIN_RULES = {
    "U1": [
        ("1 2", "tusb321", "abs_max_cc"),
        ("5", "tusb321", "abs_max_vbus_det"),
        ("12", "tusb321", "abs_max_vdd"),
    ],
    "U2": [
        ("5", "sn74lvc1g04", "abs_max_vcc"),
        ("2", "sn74lvc1g04", "abs_max_vi"),
        ("4", "sn74lvc1g04", "abs_max_vo_hiz"),
    ],
    "U5": [("6", "tps3808g01", "abs_max_vdd"), ("1 5", "tps3808g01", "abs_max_reset_sense")],
    "U7": [("1 3 4 5 6", "tps2553", "abs_max_v_pins")],
    "U8": [("1 3", "tlv75733p", "abs_max_vin")],
    "U9": [("3", "esp32-c3-mini-1", "abs_max_vdd33")],
    "U11": [("5", "sn74ahct1g125", "abs_max_vcc"), ("2", "sn74ahct1g125", "abs_max_vi")],
    "U16": [("1 2 4 5 6 7 9 10", "tpd4e05u06", "vrwm")],
    "J1": [("A4 A9 B4 B9", "usb-c-receptacle", "voltage_rating")],
    **{f"D{i}": [("4", "ws2812b-2020-v6", "abs_max_vdd")] for i in range(1, 37)},
}
# ESP32 inputs: VIH max is VDD + 0.3 V (the data sheet states no absolute maximum per pin). USB pins 26 and 27 use the PHY.
U9_INPUTS = "5 8 12 16 19 20 21 22 23 30 31"


@dataclass(frozen=True)
class Check:
    ref: str
    pins: str
    net: str
    reading: float
    limit: float
    source: str
    verdict: str
    note: str = ""
    unit: str = "V"


def grade(reading: float, limit: float) -> str:
    return "FAIL" if reading > limit + 1e-9 else "PASS"


def envelope(values: dict[str, str]) -> dict[str, float]:
    """Highest steady voltage of every net, keyed without the leading slash."""
    r = {ref: wc.resistor(values[ref]) for ref in ("R6", "R29", "R26", "R27", "R21")}
    high = lambda ref: r[ref][0] * (1 + r[ref][1])  # noqa: E731
    low = lambda ref: r[ref][0] * (1 - r[ref][1])  # noqa: E731
    rvbus_pd = wc.claim("tusb321", "rvbus_pd", "typ") * 1e3
    out = dict.fromkeys(
        (
            "+5V",
            "VBUS",
            "VBUS_IC",
            "VBUS_KS",
            "VBUS_IC_KS",
            "CC1",
            "CC2",
            "CC1_IC",
            "CC2_IC",
            "CC_OUT1_N",
            "LED_BUF",
            "ILIM",
        ),
        V5,
    )
    out |= dict.fromkeys(
        (
            "+3V3",
            "BUTTON",
            "Net-(R12-Pad2)",
            "CHIP_EN",
            "FAULT_N",
            "CC_OK_1A5",
            "LED_DATA",
            "UART_RXD",
            "UART_TXD",
        ),
        V3,
    )
    out |= dict.fromkeys(
        (f"Net-(U9-{n})" for n in ("GPIO0", "GPIO2_(strap)", "GPIO8_(strap)", "GPIO9_(boot)")), V3
    )
    out |= dict.fromkeys(("LED_ROW2", "LED_ROW3", "LED_ROW4"), V5)
    out |= dict.fromkeys(("USB_DP", "USB_DN"), USB_SIGNAL)
    out |= {"GND": 0.0, "": 0.0, "VDD_U1": VDD_U1, "SUP_CT": VDD_U1}
    out["HOLD_OK"] = VDD_U1 * high("R29") / (low("R6") + high("R29"))
    out["SUP_SENSE"] = V5 * high("R27") / (low("R26") + high("R27"))
    out["Net-(U1-VBUS_DET)"] = V5 * rvbus_pd / (low("R21") + rvbus_pd)
    return out


def net_volts(env: dict[str, float], net: str) -> float:
    name = net.lstrip("/")
    if name.startswith("unconnected-"):
        return 0.0
    if name.startswith("Net-(D"):  # the LED data chain, powered from +5V
        return V5
    return env[name]


class Board:
    def __init__(self, path: Path = wc.BOARD) -> None:
        copper = parasitics.Board(path)
        self.values = wc.board_values(path)
        self.pads: dict[str, dict[str, str]] = {}
        for pad in copper.pads:
            self.pads.setdefault(pad.ref, {})[pad.num] = pad.net
        self.fitted = {ref for ref in self.pads if ref and ref not in copper.unfitted}
        self.footprints = {}
        for block in path.read_text(encoding="utf-8").split("\n\t(footprint ")[1:]:
            ref = block.split('(property "Reference" "', 1)[1].split('"', 1)[0]
            self.footprints[ref] = block.split('"', 2)[1]
        self.records = avl.load_records()

    def mpn(self, ref: str) -> str:
        record = avl.resolve(self.values[ref], self.footprints[ref], self.records)
        if record is None:
            raise KeyError(f"{ref}: no part record for {self.values[ref]}")
        return record["part"]["mpn"]


def ic_checks(board: Board, env: dict[str, float]) -> list[Check]:
    out = []
    for ref, rules in PIN_RULES.items():
        for pins, part, key in rules:
            limit = wc.claim(part, key, "max")
            by_net: dict[str, list[str]] = {}
            for pin in pins.split():
                by_net.setdefault(board.pads[ref][pin], []).append(pin)
            for net, on_net in by_net.items():
                volts = net_volts(env, net)
                out.append(
                    Check(
                        ref,
                        " ".join(on_net),
                        net,
                        volts,
                        limit,
                        f"{part}.{key}",
                        grade(volts, limit),
                    )
                )
    # TUSB321 OUT1 and OUT2: VDD + 0.3 V. The pull-ups go to VBUS_IC, the supply sits behind R_SU1 and the zener.
    out.append(
        Check(
            "U1",
            "7",
            board.pads["U1"]["7"],
            net_volts(env, board.pads["U1"]["7"]),
            divider.VZ_MIN + 0.3,
            "tusb321.abs_max_out (VDD + 0.3)",
            grade(V5, divider.VZ_MIN + 0.3),
            "zener at its minimum; R1 and R28 limit the current to about 8 uA",
        )
    )
    for pin in U9_INPUTS.split():
        net = board.pads["U9"][pin]
        volts, limit = net_volts(env, net), wc.LDO_LO + 0.3
        out.append(
            Check(
                "U9",
                pin,
                net,
                volts,
                limit,
                "esp32-c3-mini-1 VIH max (VDD + 0.3)",
                grade(volts, limit),
            )
        )
    return out


def passive_checks(board: Board, env: dict[str, float]) -> list[Check]:
    out = []
    for ref in sorted(board.fitted):
        pads = board.pads[ref]
        if ref.startswith("C"):
            net = max(pads.values(), key=lambda n: net_volts(env, n))
            volts, limit = net_volts(env, net), float(CAP_VOLTS[board.mpn(ref)])
            out.append(
                Check(
                    ref,
                    "1 2",
                    net,
                    volts,
                    limit,
                    f"{board.mpn(ref)} rated voltage",
                    grade(volts, limit),
                )
            )
        elif ref.startswith("R") and ref != "R22":
            ohm, tol = wc.resistor(board.values[ref])
            net = max(pads.values(), key=lambda n: net_volts(env, n))
            volts = net_volts(env, net)
            watts = volts**2 / (ohm * (1 - tol))
            verdict = "FAIL" if volts > R_VOLT else "FAULT" if watts > R_POWER_W else "PASS"
            note = (
                FAULT_NOTES.get(ref, "over 62.5 mW only when the far end is shorted to ground")
                if verdict == "FAULT"
                else ""
            )
            out.append(
                Check(
                    ref,
                    "1 2",
                    net,
                    watts * 1e3,
                    R_POWER_W * 1e3,
                    "0402 rating, the smallest used",
                    verdict,
                    note,
                    "mW",
                )
            )
    amps = SHUNT_A * (1 + 0.01)
    watts = amps**2 * wc.resistor(board.values["R22"])[0] * 1.01
    out.append(
        Check(
            "R22",
            "1 2",
            "VBUS_IC",
            watts * 1e3,
            SHUNT_W * 1e3,
            "RLM12FTCMR005 1 W",
            grade(watts, SHUNT_W),
            "",
            "mW",
        )
    )
    limit = wc.claim("usb-c-receptacle", "vbus_current_rating", "max")
    out.append(
        Check(
            "J1",
            "A4 A9 B4 B9",
            "VBUS",
            SHUNT_A,
            limit,
            "usb-c-receptacle.vbus_current_rating",
            grade(SHUNT_A, limit),
            "",
            "A",
        )
    )
    return out


def surge_checks(board: Board) -> list[Check]:
    """Pins on VBUS or VBUS_IC whose limit is under the TVS clamp: only a measurement settles them."""
    out = []
    for ref, rules in PIN_RULES.items():
        for pins, part, key in rules:
            limit = wc.claim(part, key, "max")
            hit = [p for p in pins.split() if board.pads[ref][p] in ("VBUS", "VBUS_IC")]
            if hit and limit < SURGE_V:
                out.append(
                    Check(
                        ref,
                        " ".join(hit),
                        board.pads[ref][hit[0]],
                        SURGE_V,
                        limit,
                        f"{part}.{key}",
                        "BENCH",
                        "plug-in ring, TC-217 (RISK-046)",
                    )
                )
    return out


def checks(board: Board | None = None) -> list[Check]:
    board = board or Board()
    env = envelope(board.values)
    return ic_checks(board, env) + passive_checks(board, env) + surge_checks(board)


def uncovered(board: Board, items: list[Check]) -> list[str]:
    """Fitted parts with no check and no stated reason. Test points and fiducials are not parts."""
    graded = {c.ref for c in items}
    return sorted(
        r for r in board.fitted - graded - set(NO_LIMIT) if not r.startswith(("TP", "FID"))
    )


def table(items: list[Check]) -> str:
    rows = [
        "| Part | Pin | Net | Highest | Limit | Unit | Source | Verdict | Note |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    rows += [
        f"| {c.ref} | {c.pins} | {c.net.lstrip('/')} | {c.reading:.3g} | {c.limit:.3g} | {c.unit} | {c.source} | {c.verdict} | {c.note} |"
        for c in items
    ]
    return "\n".join(rows)


def main() -> int:
    board = Board()
    items = checks(board)
    count = {v: sum(c.verdict == v for c in items) for v in ("PASS", "FAIL", "FAULT", "BENCH")}
    print(
        f"{len(items)} checks on {len({c.ref for c in items})} parts: "
        + ", ".join(f"{n} {v}" for v, n in count.items())
    )
    bad = [c for c in items if c.verdict != "PASS"]
    leds = [c for c in bad if c.ref.startswith("D") and c.ref[1:].isdigit()]
    print("\n## Not passed\n")
    print(table([c for c in bad if c not in leds[1:]]))
    if leds:
        print(f"\nThe LED row stands for all {len(leds)} LEDs.")
    print("\n## Fitted parts without a graded limit\n")
    for ref, why in NO_LIMIT.items():
        print(f"- {ref}: {why}.")
    for ref in uncovered(board, items):
        print(f"- {ref}: NOT covered.")
    print("\n## All checks\n")
    print(table(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
