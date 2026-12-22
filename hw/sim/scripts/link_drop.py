# SPDX-License-Identifier: Apache-2.0
"""Drop of the VBUS link R22 (HW-017) for the candidate parts, J1 to U7 pin 1 (analysis, not a measurement).

HW-017 amendment (owner, 2026-11-22): the drop from the J1 VBUS pins to the TPS2553 input, the link at its maximum
resistance, is at most 100 mV; since plan 13 it is evaluated at the HW-020 limit maximum 1.72 A. Copper part: 15.9 mV at
that current (`hw/kicad/gen/pcb_power_check.py` on the stored four-layer board: VBUS 10.6 mV plus VBUS_IC 5.3 mV, rerun 2026-12-22). Parts:
  RLM12FTCMR005 (stored): 5 mohm +-1 %, 0.3 % TCR over 60 K, 0.5 % soldering, 1 % life (HW-017 text: 5.14 mohm class).
  1206W4F0000T5E (C17888, Basic): jumper, resistance below 50 mohm, rated current 2 A, overload 10 A, -55 to 155 degC
    (UNI-ROYAL data sheet, thick film chip resistors, LCSC copy sha256 11cd644d..., read 2026-12-21, table of jumpers).
HW-017 asks a rating of at least [3] A.
Run: python3 -I link_drop.py
"""

I_MAX = 1.72
COPPER_MV = 15.9
BUDGET_MV = 100.0
RATING_ASKED_A = 3.0
PARTS = {
    "RLM12 (stored)": (5.14e-3, 3.0),
    "C17888 at its maximum": (50e-3, 2.0),
    "C17888 typical (assumed)": (20e-3, 2.0),
}


def drop_mv(r_ohm: float, i: float = I_MAX) -> float:
    return COPPER_MV * i / I_MAX + r_ohm * i * 1e3


def verdict(name: str) -> dict[str, float | bool]:
    r, rating = PARTS[name]
    d = drop_mv(r)
    return {"drop_mv": d, "margin_mv": BUDGET_MV - d, "rating_ok": rating >= RATING_ASKED_A}


if __name__ == "__main__":
    for n in PARTS:
        v = verdict(n)
        print(
            f"{n}: drop {v['drop_mv']:.1f} mV, margin {v['margin_mv']:+.1f} mV, rating >= 3 A: {v['rating_ok']}"
        )
