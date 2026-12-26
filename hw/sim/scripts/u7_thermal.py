# SPDX-License-Identifier: Apache-2.0
"""Junction temperature of U7 (TPS25200, WSON-6) (HW-020 criteria 5 to 7; ADR-0043, plan 34).

Usage: python3 u7_thermal.py

Model: TJ = T_ambient + R_thJA x P, solved by fixed-point iteration. Two states:
- switch on:  P = I^2 x RON(TJ). RON goes in straight lines between the three datasheet rows
  (70 mohm at 25 degC, 90 mohm at 85 degC, 99 mohm at 125 degC, all maximum values) and stays at
  70 mohm below 25 degC (not extrapolated).
- clamp: the input is above the clamp voltage of 5.25 V (lowest value), P = (VIN - 5.25 V) x I.
Pass (HW-020 (5), (6)): TJ at least MARGIN_K below the thermal stop.

Sources: TPS25200 datasheet SLVSCJ0F (July 2025), sections 5.1 to 5.5, 7.3.2 and 8.2.2.6.
Not covered: the thermal resistance of this board (the value of the JEDEC board is used; the
copper, the housing and the neighbours change it); current limit into an overload or a short (the
switch then has up to the full input voltage across it and cycles on its thermal stop, bench only,
HW-020 (5)); transients; the temperature rise in the housing.
"""

from __future__ import annotations

import sys

RTH_JA_C_PER_W = 66.5  # section 5.4, JEDEC board; the pad below the part is soldered
RON_ROWS = ((25.0, 0.070), (85.0, 0.090), (125.0, 0.099))  # section 5.5, maximum
RON_25C_OHM, RON_125C_OHM = RON_ROWS[0][1], RON_ROWS[-1][1]
TSD_C = 135.0  # section 7.3.2: lowest stop, in current limit; 155 degC in the other states
MARGIN_K = 10.0  # HW-020 (5), (6): TJ at least [10] K below the stop
ROW_CURRENT_A = 2.6  # section 5.3: highest continuous output current
ROW_TJ_C = 125.0  # section 5.3
V_CLAMP_MIN = 5.25  # section 5.5
# firmware maximum, lowest and highest limit of load_switch.py, bracket maximum of HW-020
CURRENTS_A = (1.35, 1.427, 1.718, 1.76)
AMBIENTS_C = (-40.0, 25.0, 35.0, 55.0, 70.0)
VIN_CLAMP_V = (5.5, 5.75, 6.0, 6.5)
CONVERGED_K = 1e-9  # fixed-point iteration stops when TJ moves less than this


def ron_ohm(tj_c: float) -> float:
    """Maximum on-resistance in ohm at junction temperature `tj_c`."""
    if tj_c <= RON_ROWS[0][0]:
        return RON_ROWS[0][1]
    (t0, r0), (t1, r1) = RON_ROWS[:2] if tj_c <= RON_ROWS[1][0] else RON_ROWS[1:]
    return r0 + (r1 - r0) * (tj_c - t0) / (t1 - t0)


def junction_c(i_a: float, t_amb_c: float, rth: float = RTH_JA_C_PER_W, ron=ron_ohm) -> float:
    """Junction temperature in degC with the switch on (fixed point)."""
    tj = t_amb_c
    for _ in range(200):
        nxt = t_amb_c + rth * i_a * i_a * ron(tj)
        if abs(nxt - tj) < CONVERGED_K:
            return nxt
        tj = nxt
    return tj


def clamp_junction_c(v_in: float, i_a: float, t_amb_c: float, rth: float = RTH_JA_C_PER_W) -> float:
    """Junction temperature in degC with the output clamp active; not below the switch-on state."""
    clamp = t_amb_c + rth * max(0.0, v_in - V_CLAMP_MIN) * i_a
    return max(clamp, junction_c(i_a, t_amb_c, rth))


def passes(tj_c: float) -> bool:
    return tj_c <= TSD_C - MARGIN_K


def max_ambient_c(i_a: float) -> float:
    """Highest ambient in degC at which `passes` holds at current `i_a` (bisection)."""
    lo, hi = -100.0, 200.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if passes(junction_c(i_a, mid)):
            lo = mid
        else:
            hi = mid
    return lo


def max_input_v(i_a: float, t_amb_c: float) -> float:
    """Highest input voltage at which the clamp state passes."""
    return V_CLAMP_MIN + (TSD_C - MARGIN_K - t_amb_c) / (RTH_JA_C_PER_W * i_a)


def drop_mv(i_a: float, ron: float) -> float:
    """Voltage drop of the switch in mV (HW-020 (7), SYS-021)."""
    return i_a * ron * 1000.0


def table() -> list[dict]:
    rows = []
    for i in CURRENTS_A:
        for ta in AMBIENTS_C:
            tj = junction_c(i, ta)
            rows.append(
                {
                    "current_a": i,
                    "ambient_c": ta,
                    "tj_c": round(tj, 1),
                    "margin_to_stop_k": round(TSD_C - tj, 1),
                    "passes": passes(tj),
                }
            )
    return rows


def main() -> int:
    print(
        f"U7 on, R_thJA {RTH_JA_C_PER_W} K/W (JEDEC board), pass at most {TSD_C - MARGIN_K:.0f} degC"
    )
    print("| Current | Ambient | TJ | Margin to the stop | Pass |\n|---|---|---|---|---|")
    for r in table():
        print(
            f"| {r['current_a']:.3f} A | {r['ambient_c']:.0f} degC | {r['tj_c']:.1f} degC "
            f"| {r['margin_to_stop_k']:.1f} K | {'yes' if r['passes'] else 'NO'} |"
        )
    print("\nHighest ambient that passes")
    for i in CURRENTS_A:
        print(f"  {i:.3f} A: {max_ambient_c(i):.1f} degC")
    print("\nClamp state at 70 degC ambient")
    print("| Input | TJ at 1.35 A | TJ at 1.76 A |\n|---|---|---|")
    for v in VIN_CLAMP_V:
        a, b = clamp_junction_c(v, 1.35, 70.0), clamp_junction_c(v, 1.76, 70.0)
        print(f"| {v} V | {a:.0f} degC | {b:.0f} degC |")
    print(f"Highest input that passes at 1.35 A and 70 degC: {max_input_v(1.35, 70.0):.2f} V")
    print(
        f"\nDrop: {drop_mv(1.35, RON_25C_OHM):.0f} mV at 1.35 A and 25 degC, "
        f"{drop_mv(1.76, RON_125C_OHM):.0f} mV at 1.76 A and 125 degC"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
