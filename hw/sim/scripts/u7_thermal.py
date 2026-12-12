# SPDX-License-Identifier: Apache-2.0
"""Junction temperature of U7 (TPS2553, DBV package) at a given current and ambient (plan 13 S1;
HW-020 criteria 5 to 7).

Usage: python3 u7_thermal.py   (prints the table of the S1 report)

Model: TJ = T_ambient + R_thJA x I^2 x RON(TJ), solved by fixed-point iteration. RON rises in a
straight line between the two datasheet
rows (95 mohm maximum at 25 degC, 135 mohm maximum over -40 to 125 degC) and stays at 95 mohm below
25 degC (not extrapolated).
Pass (HW-020 (5), (6)): TJ at least MARGIN_K below the thermal-shutdown threshold. The absolute-
maximum junction rating is not in the
evidence file; it is not smaller than the shutdown threshold in the datasheet's own logic, so the
shutdown rule is the stricter one here
and the absolute-maximum check is not evaluated separately (stated, unverified).

Source labels: [DS] stored in hw/evidence/parts/tps2553.yaml; [F17] compliance-matrix finding F17,
read on 2026-12-04 from a copy
of the datasheet whose SHA-256 differs from the stored file (finding F18), so unverified and not in
the evidence file; [PLAN] plan 13;
[ASSUME] stated parameter.
Not covered: this board's thermal resistance (the JEDEC value is used; copper area, the housing and
the neighbouring parts change it);
a hard short behind U7 (U7 is then in current limit with about 5 V across it and cycles on thermal
shutdown, bench only, HW-020 (5));
transient heating (steady state only); the temperature rise of the housing.
"""

from __future__ import annotations

import sys

RTH_JA_C_PER_W = (
    182.6  # [F17] DBV package on the JEDEC board (section 6.4); this board's value is not known
)
RON_25C_OHM = 0.095  # [DS] TPS2553.rds_on.dbv_25c, maximum at TJ 25 degC
RON_125C_OHM = 0.135  # [DS] TPS2553.rds_on.dbv_125c, maximum over -40 to 125 degC
TSD_C = 135.0  # [F17] thermal shutdown (section 8.3.1); not in the evidence file
MARGIN_K = 10.0  # [PLAN] HW-020 (5), (6): TJ at least [10] K below shutdown
ROW_CURRENT_A = (
    1.5  # [DS] TPS2553.rec_iout.tj105: recommended continuous output current at TJ up to 105 degC
)
ROW_TJ_C = 105.0  # [DS] same row
AMBIENT_RANGE_C = (
    -40.0,
    70.0,
)  # [PLAN] HW-020 (6) and plan 13 S1: ambient of U7 over -40 to 70 degC
CURRENTS_A = (
    1.35,
    1.478,
    1.687,
    1.72,
)  # firmware maximum (1.5 A minus 10 %), limit minimum, limit maximum (AT class), bracket maximum
AMBIENTS_C = (-40.0, 25.0, 35.0, 55.0, 70.0)


RON_LOW_TJ_C = 25.0  # junction temperature of the first RON row
RON_SPAN_K = 100.0  # 25 to 125 degC, the two rows
CONVERGED_K = 1e-9  # fixed-point iteration stops when TJ moves less than this


def ron_ohm(tj_c: float) -> float:
    """Maximum on-resistance in ohm at junction temperature `tj_c`."""
    if tj_c <= RON_LOW_TJ_C:
        return RON_25C_OHM
    return RON_25C_OHM + (RON_125C_OHM - RON_25C_OHM) * (tj_c - RON_LOW_TJ_C) / RON_SPAN_K


def junction_c(i_a: float, t_amb_c: float, rth: float = RTH_JA_C_PER_W, ron=ron_ohm) -> float:
    """Steady-state junction temperature in degC (fixed point of TJ = Ta + rth x I^2 x RON(TJ))."""
    tj = t_amb_c
    for _ in range(200):
        nxt = t_amb_c + rth * i_a * i_a * ron(tj)
        if abs(nxt - tj) < CONVERGED_K:
            return nxt
        tj = nxt
    return tj


def passes(tj_c: float) -> bool:
    return tj_c <= TSD_C - MARGIN_K


def max_ambient_c(i_a: float) -> float:
    """Highest ambient in degC at which `passes` holds at current `i_a` (bisection; below -40
    degC means it never passes)."""
    lo, hi = -100.0, 200.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if passes(junction_c(i_a, mid)):
            lo = mid
        else:
            hi = mid
    return lo


def current_over_row_a(i_a: float) -> float:
    """Current above the recommended-row current of the datasheet (1.5 A at TJ up to 105 degC)."""
    return max(0.0, round(i_a - ROW_CURRENT_A, 9))


def tj_over_row_k(tj_c: float) -> float:
    """Junction temperature above the 105 degC of the recommended row."""
    return max(0.0, tj_c - ROW_TJ_C)


def drop_mv(i_a: float, ron: float) -> float:
    """Voltage drop of the switch in mV (HW-020 (7), SYS-021)."""
    return i_a * ron * 1000.0


def table():
    rows = []
    for i in CURRENTS_A:
        for ta in AMBIENTS_C:
            tj = junction_c(i, ta)
            rows.append(
                {
                    "current_a": i,
                    "ambient_c": ta,
                    "tj_c": round(tj, 1),
                    "margin_to_shutdown_k": round(TSD_C - tj, 1),
                    "tj_over_row_k": round(tj_over_row_k(tj), 1),
                    "passes": passes(tj),
                }
            )
    return rows


def main() -> int:
    print(
        f"== U7 junction temperature, R_thJA {RTH_JA_C_PER_W:.1f} K/W (JEDEC, unverified), "
        f"TSD {TSD_C:.0f} degC, pass at most {TSD_C - MARGIN_K:.0f} degC"
    )
    print("   current  ambient  TJ     margin to TSD  over 105 degC row  pass")
    for r in table():
        print(
            f"   {r['current_a']:.3f} A  {r['ambient_c']:5.0f}    {r['tj_c']:5.1f}  "
            f"{r['margin_to_shutdown_k']:6.1f} K       {r['tj_over_row_k']:5.1f} K          "
            f"{'yes' if r['passes'] else 'NO'}"
        )
    print("== highest ambient that passes")
    for i in CURRENTS_A:
        print(
            f"   {i:.3f} A: {max_ambient_c(i):.1f} degC "
            f"(current above the 1.5 A row: {current_over_row_a(i):.3f} A)"
        )
    low, high = drop_mv(1.35, RON_25C_OHM), drop_mv(1.72, RON_125C_OHM)
    print(
        f"== switch drop: {low:.1f} mV at 1.35 A and 95 mohm; "
        f"{high:.1f} mV at 1.72 A and 135 mohm (HW-020 (7))"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
