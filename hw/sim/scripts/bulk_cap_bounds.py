#!/usr/bin/env python3
"""Bounds for the capacitance of the +5V rail (HW-014 draft, analysis-5v-bulk-capacitance.md).

Lower bound: the part makers' minimum at the loads (owner decision 2026-11-08 after RV-013). The
derived lower bound of the first draft (load step against the cable inductance) was withdrawn:
RV-013 found it unsound (no cable resistance, LED PWM edges, CC IC minimum of 4.5 V). The prototype
measurement decides more capacitance (HW-016).

Upper bound (start-up), two corners (plan 13 S1, plan 34; HW-014, HW-020):
  1. FAULT delay: at plug-in the load switch charges the rail. In the worst case the whole charge
     flows at the lowest limit of HW-020. The time in current limit must stay well below the
     shortest overcurrent FAULT delay, or FAULT_N reports a false fault at every plug-in.
     C_max = (t_allow * (I_OS,min - I_start) - Q_3V3) / V_max. The 3V3 capacitors are charged
     through the regulator in the same window (Q_3V3).
  2. Source side: the soft start of the switch sets the slew rate of the rail, so the source sees
     C x dV/dt plus the start load. A default source gives 500 mA. The datasheet gives a typical
     (2.05 ms) and a maximum rise time, but NO minimum. T_RISE_MIN is half of the typical value
     (ASSUMED). The USB-IF inrush text is not read (HW-014 criterion 4 stays open). The 100 uF
     bound is kept and not raised by this derivation.

Read values:
  TPS25200 SLVSCJ0F: overcurrent FAULT delay 5 / 8 / 12 ms (5.6); rise time 2.05 / 3.2 ms (typical
    and maximum, 1 uF and 100 ohm); limit equations in load_switch.py.
  TLV757P SBVS322C: input capacitor 1 uF or larger; nominal capacitance after derating above 0.47
    uF.
  ASSUMED (to be replaced by bench data): the start-up load, the 3V3 capacitance, the margin on the
    delay and 5.5 V as the highest charge voltage (Type-C vSafe5V maximum, not read here)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import load_switch as ls  # noqa: E402  (the limit model of U7)

# read
T_DEGLITCH_MIN = ls.T_DEGLITCH_MIN_S  # s, overcurrent FAULT delay, minimum
R_ILIM1 = ls.R_ILIM1_K  # kohm: HW-020
C_MIN_LDO_NOMINAL = 1e-6  # F, TLV757P input, nominal
C_MIN_LDO_EFFECTIVE = 0.47e-6  # F, TLV757P input, after derating (must be above)

# assumed
I_START = 0.10  # A: load during the charge (processor in reset, LEDs dark)
C_3V3 = 10e-6  # F: 3V3 rail (C6 plus module), charged through the regulator
V_3V3 = 3.3
V_MAX = 5.5  # V: highest charge voltage
DEGLITCH_MARGIN = 0.5  # use half of the shortest deglitch
I_SOURCE_DEFAULT = 0.5  # A: default source (SYS-020)
T_RISE_MIN = 0.5 * 2.05e-3  # s: half of the typical rise time (ASSUMED, no minimum is given)
V_SWING = 0.8 * 5.0  # V: 10 to 90 % of 5.0 V (ASSUMED)

# sensitivity corners (RV-013 finding 8)
I_START_CASES = (0.05, 0.10, 0.20, 0.30)
C_3V3_CASES = (10e-6, 22e-6, 47e-6)


def i_limit_min() -> float:
    """Lowest limit of U7 in A for R_ILIM1, with the drift of the chosen part."""
    return ls.window_ma(R_ILIM1, ls.RT_CLASS)[0] / 1000.0


def c_max(i_start: float = I_START, c_3v3: float = C_3V3, v_max: float = V_MAX) -> float:
    """Largest +5V capacitance (F) that charges within the allowed time; raises if none fits."""
    i_lim = i_limit_min()
    if i_start >= i_lim:
        raise ValueError("start load at or above the current limit")
    q = T_DEGLITCH_MIN * DEGLITCH_MARGIN * (i_lim - i_start) - c_3v3 * V_3V3
    if q <= 0:
        raise ValueError("the 3V3 charge alone uses the time budget")
    return q / v_max


def time_in_limit(
    c_f: float, i_start: float = I_START, c_3v3: float = C_3V3, v_max: float = V_MAX
) -> float:
    """Worst-case time the switch spends in current limit while it charges the rails."""
    return (c_f * v_max + c_3v3 * V_3V3) / (i_limit_min() - i_start)


def dv_dt() -> float:
    """Slew rate of the rail in V/s at the minimum soft-start rise time (the steepest case)."""
    return V_SWING / T_RISE_MIN


def inrush_a(
    c_5v: float, c_3v3: float = C_3V3, i_start: float = I_START, dvdt: float | None = None
) -> float:
    """Current from the source while the rails charge at the soft-start slew rate: (C_5V +
    C_3V3) x dV/dt + start load. The 3V3
    rail follows through the regulator, so its capacitance is counted whole (conservative)."""
    return (c_5v + c_3v3) * (dv_dt() if dvdt is None else dvdt) + i_start


def c_max_source(
    i_source: float = I_SOURCE_DEFAULT,
    i_start: float = I_START,
    c_3v3: float = C_3V3,
    dvdt: float | None = None,
) -> float:
    """Largest +5V capacitance (F) for which `inrush_a` stays at or below the source current;
    raises if none fits."""
    room = i_source - i_start
    if room <= 0:
        raise ValueError("start load at or above the source current")
    c = room / (dv_dt() if dvdt is None else dvdt) - c_3v3
    if c <= 0:
        raise ValueError("the 3V3 charge alone uses the source current")
    return c


def ldo_input_ok(c_nominal: float, c_effective: float) -> bool:
    """TLV757P input: 1 uF nominal or larger and more than 0.47 uF after derating."""
    return c_nominal >= C_MIN_LDO_NOMINAL and c_effective > C_MIN_LDO_EFFECTIVE


def sensitivity() -> list[str]:
    rows = [
        "| I_start (A) | " + " | ".join(f"C_3V3 {c * 1e6:.0f} uF" for c in C_3V3_CASES) + " |",
        "|---|" + "---|" * len(C_3V3_CASES),
    ]
    for i in I_START_CASES:
        cells = []
        for c in C_3V3_CASES:
            try:
                cells.append(f"{c_max(i, c) * 1e6:.0f} uF")
            except ValueError:
                cells.append("none")
        rows.append(f"| {i:.2f} | " + " | ".join(cells) + " |")
    return rows


def report() -> list[str]:
    out = [
        f"Lowest limit (R_ILIM1 {R_ILIM1} kohm, HW-020 minimum): {i_limit_min() * 1000:.0f} mA",
        f"Lower bound: TLV757P input {C_MIN_LDO_NOMINAL * 1e6:.0f} uF nominal, more than "
        f"{C_MIN_LDO_EFFECTIVE * 1e6:.2f} uF effective",
        f"C_max, FAULT deglitch corner (charge in {T_DEGLITCH_MIN * DEGLITCH_MARGIN * 1e3:.1f} ms, "
        f"I_start {I_START} A, "
        f"C_3V3 {C_3V3 * 1e6:.0f} uF): {c_max() * 1e6:.0f} uF",
        f"C_max, source side (default source {I_SOURCE_DEFAULT * 1000:.0f} mA, "
        f"dV/dt {dv_dt():.0f} V/s): "
        f"{c_max_source() * 1e6:.0f} uF; steepest reading (5 V in {T_RISE_MIN * 1e3:.1f} ms): "
        f"{c_max_source(dvdt=5.0 / T_RISE_MIN) * 1e6:.0f} uF",
        f"Inrush at 100 uF: {inrush_a(100e-6) * 1000:.0f} mA; "
        f"at the populated 20 uF: {inrush_a(20e-6) * 1000:.0f} mA",
        f"Time in limit at 100 uF: {time_in_limit(100e-6) * 1e3:.2f} ms "
        f"(shortest deglitch {T_DEGLITCH_MIN * 1e3:.0f} ms)",
        "Sensitivity of C_max:",
    ]
    return out + sensitivity()


if __name__ == "__main__":
    print("\n".join(report()))
