"""TPS25221 (TI SLVSDT3D) as a pin-compatible second source for U7 (TPS2553DBVR): base limit against the HW-020 bracket.

Scope and limits (see docs/verification/reports/analysis-u7-tps25221-ilim-2026-12-22.md):
- Only the base limit set by R_ILIM1 is checked, against power_budget.BRACKET_MA (HW-020: 1.45 A to 1.72 A).
  The stepped limits of ADR-0010 (branch resistors switched by Q2/Q3) are NOT computed for this part.
- TI equation (1), datasheet section 9.5.1, is checked against the section 7.6 table (page 5) at 20, 30 and 80 kOhm.
  The equation is not used above 80 kOhm: at 210 kOhm its maximum (about 295 mA) is below the table's 25 degC maximum
  (330 mA), so it does not bound the table there.
- Resistor worst case: tolerance, drift, soldering and life from ilim_steps.tol_eff with the power_budget AT class.

Run: python3 -I hw/sim/scripts/tps25221_ilim.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hw" / "kicad" / "sim"))
sys.path.insert(0, str(ROOT / "hw" / "sim" / "scripts"))

import ilim_steps  # noqa: E402
import power_budget as pb  # noqa: E402


# TI datasheet SLVSDT3D section 9.5.1, equation (1). Current in mA, resistance in kOhm.
def ios_max_ma(r_k: float) -> float:
    return 52640.0 / r_k**0.97


def ios_nom_ma(r_k: float) -> float:
    return 55960.0 / r_k**1.004


def ios_min_ma(r_k: float) -> float:
    return 56850.0 / r_k**1.033


# Section 7.6 table, page 5: (R kOhm, 25 degC min, typ, max, -40..125 degC min, max), mA.
TABLE = (
    (20.0, 2585, 2720, 2850, 2560, 2880),
    (30.0, 1710, 1820, 1930, 1700, 1945),
    (80.0, 630, 690, 755, 610, 790),
)

BRACKET_MA = pb.BRACKET_MA  # HW-020: (1450, 1720)
R_ILIM1_TPS2553_K = pb.R_ILIM1_K  # 16.2 kOhm, the design value for TPS2553
EQ_RANGE_K = (20.0, 80.0)  # range where equation (1) was checked against the table
TOL_R = ilim_steps.tol_eff(
    *pb.AT_CLASS, t_range=pb.T_RANGE_C
)  # worst-case resistor deviation, fraction


def window_ma(r_k: float, tol: float = TOL_R) -> tuple[float, float]:
    """Worst-case (lowest, highest) TPS25221 limit for nominal resistor r_k.

    The lowest limit occurs at the largest resistor, the highest at the smallest."""
    return ios_min_ma(r_k * (1.0 + tol)), ios_max_ma(r_k * (1.0 - tol))


def fits(r_k: float, tol: float = TOL_R) -> bool:
    lo, hi = window_ma(r_k, tol)
    return lo >= BRACKET_MA[0] and hi <= BRACKET_MA[1]


def margins_ma(r_k: float, tol: float = TOL_R) -> tuple[float, float]:
    """(margin to the low bound, margin to the high bound) in mA. Negative means outside the bracket."""
    lo, hi = window_ma(r_k, tol)
    return lo - BRACKET_MA[0], BRACKET_MA[1] - hi


def feasible_range_k(tol: float = TOL_R, step: float = 0.01) -> tuple[float, float] | None:
    """(lowest, highest) nominal resistor in kOhm within EQ_RANGE_K that fits the bracket, or None."""
    n = round((EQ_RANGE_K[1] - EQ_RANGE_K[0]) / step)
    ok = [EQ_RANGE_K[0] + i * step for i in range(n + 1) if fits(EQ_RANGE_K[0] + i * step, tol)]
    return (min(ok), max(ok)) if ok else None


def high_ratio_at_80k() -> float:
    """Table (-40..125 degC) maximum over equation (1) maximum at 80 kOhm: the temperature-range spread the equation
    does not show there (the equation tracks the 25 degC maximum at 80 kOhm, but the temperature-range maximum at 20 and 30)."""
    r, _t25min, _t25typ, _t25max, _tmin, tmax = TABLE[2]
    return tmax / ios_max_ma(r)


def main() -> None:
    print(
        f"Resistor worst-case deviation (tol_eff, AT class, {pb.T_RANGE_C} degC): {TOL_R * 100:.2f} %"
    )
    print("Equation (1) against the section 7.6 table (-40..125 degC min and max, 25 degC typ):")
    for r, _t25min, t25typ, t25max, tmin, tmax in TABLE:
        print(
            f"  R {r:5.1f} k: max eq {ios_max_ma(r):7.1f} / table {tmax} (temp), {t25max} (25 degC)"
            f" | min eq {ios_min_ma(r):7.1f} / table {tmin} | nom eq {ios_nom_ma(r):7.1f} / table typ {t25typ}"
        )
    print(f"  table temp-range max over equation max at 80 k: {high_ratio_at_80k():.3f}")
    lo, hi = pb.u7_bracket(R_ILIM1_TPS2553_K)
    print(
        f"TPS2553 at R_ILIM1 {R_ILIM1_TPS2553_K} k (power_budget model): {lo:.0f} to {hi:.0f} mA,"
        f" bracket {BRACKET_MA[0]:.0f} to {BRACKET_MA[1]:.0f} mA"
    )
    for r in (33.2, 34.0, 34.4, 34.8):
        m_lo, m_hi = margins_ma(r)
        lo_r, hi_r = window_ma(r)
        print(
            f"TPS25221 at {r:4.1f} k: {lo_r:7.1f} to {hi_r:7.1f} mA; margin low {m_lo:6.1f}, high {m_hi:6.1f};"
            f" fits {fits(r)}"
        )
    rng = feasible_range_k()
    if rng is None:
        print("No resistor in the checked range fits the bracket.")
    else:
        print(f"Resistor window that fits (0.01 k steps): {rng[0]:.2f} to {rng[1]:.2f} kOhm")


if __name__ == "__main__":
    main()
