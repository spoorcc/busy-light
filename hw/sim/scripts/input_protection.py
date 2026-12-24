# SPDX-License-Identifier: Apache-2.0
"""Input protection between the USB-C connector and the load switch (ADR-0042, HW-031, RISK-073).

Usage: python3 input_protection.py   (prints the tables of the analysis report)

Four questions:
1. Which parts of the present input exceed their rating when a source applies 9 V to 21 V for a long time?
2. Can a fuse carry the highest current of HW-020 and still open on a source of 5 V and 3 A?
3. Which current-limit range do the candidate switches give, against the bracket of HW-020?
4. How high does the input ring when a cable is plugged in, against the maximum of each candidate?

Source labels: [DS] datasheet read on 2026-12-24 (number and revision in the report); [EV] stored in
hw/evidence/parts; [ASSUME] stated parameter, no source.
Not covered: the fall of the capacitance with voltage (it makes the ring higher), the behaviour of a part
after its rating is exceeded, heat flow, and every real part: this is arithmetic, not a measurement.
"""

from __future__ import annotations

import math

LASTING_V = (5.5, 9.0, 12.0, 15.0, 20.0, 21.0)  # [ASSUME] 21 V is 20 V plus 5 %
SOURCE_A = 3.0  # HW-031
HW020_MIN_A, HW020_MAX_A = 1.45, 1.72  # HW-020
BUDGET_A = 1.35  # SW-011, top cap

TVS1_VBR_MIN, TVS1_VCL_12A = 5.5, 14.0  # [EV] pesd5v0s1ba
R_SU1_OHM, DZ1_V = 470.0, 5.1  # board; nominal voltage of the zener
R_SU1_W = 0.0625  # [ASSUME] usual rating of an 0402 resistor
C2_RATED_V = 16.0  # board: 4.7u 16V X5R

FUSE_CONTINUOUS = 0.7  # [DS] MFU: permissible continuous current over rated current at 23 degC
FUSE_HOLDS_1H = 1.25  # [DS] MFU: more than 1 h at this multiple
FUSE_OPENS_5S = 2.0  # [DS] MFU: less than 5 s at this multiple

SWITCH_ABS_V = {"TPS2553": 7.0, "TPS25200": 20.0, "TPS25947": 28.0}  # [DS]
R_TOL = 0.0055  # 0.1 % part, 0.15 % drift, 50 ppm/K over 60 K


def branch_w(v_in: float) -> tuple[float, float]:
    """Power in R_SU1 and in DZ1 with `v_in` on the input."""
    i = max(0.0, v_in - DZ1_V) / R_SU1_OHM
    return i * i * R_SU1_OHM, i * DZ1_V


def tvs1_w(v_in: float) -> tuple[float, float]:
    """Lowest and highest power in TVS1 when the source is in its own current limit.

    The voltage across the part is between the lowest breakdown voltage and the clamp voltage, and
    never above the source voltage.
    """
    if v_in <= TVS1_VBR_MIN:
        return 0.0, 0.0
    low = 0.0 if v_in < 9.5 else SOURCE_A * TVS1_VBR_MIN  # [EV] highest breakdown voltage 9.5 V
    return low, SOURCE_A * min(v_in, TVS1_VCL_12A)


def fuse_rating_for(continuous_a: float) -> float:
    """Smallest rated current that may carry `continuous_a` for ever."""
    return continuous_a / FUSE_CONTINUOUS


def fuse_verdict(rated_a: float, fault_a: float) -> str:
    """What the datasheet promises for a fault current."""
    multiple = fault_a / rated_a
    if multiple >= FUSE_OPENS_5S:
        return "opens in 5 s"
    if multiple <= FUSE_HOLDS_1H:
        return "holds for more than 1 h"
    return "no promise"


def limit_tps25200(r_kohm: float, tol: float = R_TOL) -> tuple[float, float]:
    """[DS] equation 1 of the TPS25200, in ampere, with the tolerance of the resistor."""
    low = 97399 / (r_kohm * (1 + tol)) ** 1.015 - 30
    high = 96754 / (r_kohm * (1 - tol)) ** 0.985 + 30
    return low / 1000, high / 1000


def limit_tps25947(r_ohm: float, tol: float = R_TOL) -> tuple[float, float]:
    """[DS] equation 5 of the TPS25947 and its accuracy of 10 % above 1 A, in ampere."""
    return 3334 / (r_ohm * (1 + tol)) * 0.9, 3334 / (r_ohm * (1 - tol)) * 1.1


def ring_peak(v_in: float, l_uh: float, c_uf: float, r_ohm: float) -> float:
    """Peak of a series R-L-C circuit after a voltage step into an empty capacitor."""
    zeta = r_ohm / 2 * math.sqrt(c_uf / l_uh)
    if zeta >= 1:
        return v_in
    return v_in * (1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta * zeta)))


def main() -> int:
    print("| Source | R_SU1 (W) | DZ1 (W) | TVS1 (W) | C2 (V over rating) |")
    print("|---|---|---|---|---|")
    for v in LASTING_V:
        r, z = branch_w(v)
        lo, hi = tvs1_w(v)
        print(
            f"| {v:g} V | {r:.2f} | {z:.2f} | {lo:.0f} to {hi:.0f} | {max(0.0, v - C2_RATED_V):g} |"
        )
    print("\n| Fuse must carry | Rated at least | Next value | On 3 A |")
    print("|---|---|---|---|")
    for need, rated in ((BUDGET_A, 2.0), (HW020_MAX_A, 2.5)):
        print(
            f"| {need} A | {fuse_rating_for(need):.2f} A | {rated} A | {fuse_verdict(rated, SOURCE_A)} |"
        )
    print("\n| Switch | Resistor | Limit |")
    print("|---|---|---|")
    for r_k in (60.4, 61.2, 61.9):
        lo, hi = limit_tps25200(r_k)
        print(f"| TPS25200 | {r_k} kohm | {lo:.3f} to {hi:.3f} A |")
    for r_o in (2050, 2100, 2150):
        lo, hi = limit_tps25947(r_o)
        print(f"| TPS25947 | {r_o} ohm | {lo:.3f} to {hi:.3f} A |")
    print("\n| Live source | Ring, lowest | Ring, highest |")
    print("|---|---|---|")
    for v in LASTING_V:
        peaks = [
            ring_peak(v, ind, c, r) for ind in (0.5, 1.5) for c in (2.0, 4.7) for r in (0.1, 0.3)
        ]
        print(f"| {v:g} V | {min(peaks):.1f} V | {max(peaks):.1f} V |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
