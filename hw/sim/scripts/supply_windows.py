#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rule PC-1 (draft, plan 34): the supply of each IC stays between its minimum and maximum.

Analysis, not a measurement. Inputs 4.75, 5.0 and 5.5 V at J1, no load and full load. At 4.5 V the
script reports the value without a verdict (open point M4 of ADR-0016).

The present board (`PRESENT`) has the zener DZ1 at VDD_U1. The script must fail it: point 1 of
`docs/verification/reports/board-check-14-questions.md`.

Source labels: [EV] hw/evidence/parts; [REQ] requirement; the values of the new circuit are those
of `load_switch.py`.
Run: python3 -I hw/sim/scripts/supply_windows.py [--present]   (exit 1 for a finding)
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import load_switch as ls

V_CHECK = (4.75, 5.0, 5.5)
V_REPORT = 4.5
RON_OLD_OHM = 0.135  # [EV] tps2553.yaml, hot
R_SU1_OLD_OHM = 470.0
# Zener with the lowest voltage and the widest knee: [EV] bzx84c5v1.yaml, 4.8 V at 5 mA, 480 ohm at 1 mA
VZ_MIN_V, IZ_TEST_A, IZ_KNEE_A = 4.8, 5e-3, 1e-3
RDIF_TEST_OHM, RDIF_KNEE_OHM = 60.0, 480.0


@dataclass(frozen=True)
class Window:
    """Supply pin of one IC: limits in V, and the net that feeds it."""

    ref: str
    part: str
    net: str
    low: float
    high: float
    kind: str  # "recommended" or "accepted": the owner accepted a value above the recommended one


# [EV] recommended supply range of each part. U1: 5.55 V of the clamp is above 5.5 V but below 6 V.
WINDOWS = (
    Window("U1", "TUSB321", "VDD_U1", 4.5, 5.5, "recommended"),
    Window("U5", "TPS3808G01", "U5_VDD", 1.7, 6.5, "recommended"),
    Window("U7", "TPS25200", "VBUS_IC", 2.5, 6.5, "recommended"),
    Window("U8", "TLV75733P", "+5V", 1.45, 5.5, "recommended"),
    Window("U9", "ESP32-C3-MINI-1", "+3V3", 3.0, 3.6, "recommended"),
    Window("U11", "SN74AHCT1G125", "+5V", 4.5, 5.5, "recommended"),
    Window("D1 to D36", "WS2812B-2020", "+5V", 3.5, 5.55, "accepted"),
)

Circuit = Callable[[float, float], dict[str, float]]


def new_circuit(v_j1: float, i_load: float) -> dict[str, float]:
    """Net voltages with the TPS25200 (ADR-0043). At no load the switch passes the input."""
    vbus_ic = v_j1 - i_load * ls.R_PATH_OHM
    v5 = min(vbus_ic - i_load * ls.RON_MAX_OHM, ls.V_CLAMP[1])
    return {
        "VBUS_IC": vbus_ic,
        "+5V": v5,
        "VDD_U1": ls.vdd_u1(v_j1, i_load),
        "U5_VDD": ls.V33[0],
        "+3V3": ls.V33[0],
    }


def zener_low_v(current_a: float) -> float:
    """Voltage of the lowest zener; two straight parts, one for each impedance of the datasheet."""
    v_knee = VZ_MIN_V - RDIF_TEST_OHM * (IZ_TEST_A - IZ_KNEE_A)
    if current_a >= IZ_KNEE_A:
        return VZ_MIN_V - RDIF_TEST_OHM * (IZ_TEST_A - current_a)
    return v_knee - RDIF_KNEE_OHM * (IZ_KNEE_A - current_a)


def present_circuit(v_j1: float, i_load: float) -> dict[str, float]:
    """Net voltages of the board with TPS2553, R_SU1 470 ohm and DZ1."""
    vbus_ic = v_j1 - i_load * ls.R_PATH_OHM
    lo, hi = 0.0, 50e-3
    for _ in range(60):
        mid = (lo + hi) / 2
        free = vbus_ic - R_SU1_OLD_OHM * (mid + ls.I_U1_TYP_A)
        if free > zener_low_v(mid):
            lo = mid
        else:
            hi = mid
    vdd = vbus_ic - R_SU1_OLD_OHM * (lo + ls.I_U1_TYP_A)
    return {
        "VBUS_IC": vbus_ic,
        "+5V": vbus_ic - i_load * RON_OLD_OHM,
        "VDD_U1": vdd,
        "U5_VDD": vdd,
        "+3V3": ls.V33[0],
    }


PRESENT, NEW = present_circuit, new_circuit


def findings(circuit: Circuit) -> list[str]:
    out = []
    for v in V_CHECK:
        for load in (0.0, ls.I_LOAD_A):
            nets = circuit(v, load)
            for w in WINDOWS:
                x = nets[w.net]
                if x < w.low - 1e-9:
                    out.append(
                        f"{w.ref} ({w.net}): {x:.2f} V at {v} V and {load} A, minimum {w.low} V"
                    )
                if x > w.high + 1e-9:
                    out.append(
                        f"{w.ref} ({w.net}): {x:.2f} V at {v} V and {load} A, maximum {w.high} V"
                    )
    return out


def main(argv: list[str]) -> int:
    circuit = PRESENT if "--present" in argv else NEW
    print("| Input (V) | Load (A) | VBUS_IC | +5V | VDD_U1 | +3V3 |\n|---|---|---|---|---|---|")
    for v in (V_REPORT, *V_CHECK):
        for load in (0.0, ls.I_LOAD_A):
            n = circuit(v, load)
            mark = " (no verdict, M4)" if v == V_REPORT else ""
            cells = " | ".join(f"{n[k]:.2f}" for k in ("VBUS_IC", "+5V", "VDD_U1", "+3V3"))
            print(f"| {v}{mark} | {load} | {cells} |")
    bad = findings(circuit)
    for b in bad:
        print("FAIL " + b)
    print(f"PC-1: {'FAIL' if bad else 'PASS'} ({len(bad)})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
