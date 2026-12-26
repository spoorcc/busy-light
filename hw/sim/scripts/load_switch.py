#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""USB input with the load switch TPS25200 (plan 34 step 1; ADR-0043; HW-014, HW-020, HW-021).

Analysis, not a measurement. Six questions, each with the limit of its requirement:

1. Limit window of U7 for R_ILIM1, with the tolerance, the temperature and the drift of the
   resistor, and the leakage at the set pin (HW-020 (1)).
2. Supply of the CC chip U1 behind the switch and R_SU1 (HW-021, plan 34 section 6).
3. Level of HOLD_OK, CC_IO_N and FAULT_IO at the processor pins (HW-021 (5)).
4. Threshold of the supervisor U5 at VDD_U1, and the time to a valid HOLD_OK (HW-021 (3)).
5. Current of the vias with the new hole of 0.2 mm.
6. Voltage and current at the enable pin of U7 behind 300 kohm.

Source labels: [DS] datasheet TPS25200, SLVSCJ0F (July 2025), section in the comment;
[EV] hw/evidence/parts; [REQ] requirement; [ASSUME] assumption, not read from a source.
Run: python3 -I hw/sim/scripts/load_switch.py   (exit 1 when a value is outside its limit)
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

# ---- U7
R_SET_RANGE_K = (33.0, 1100.0)  # [DS] 5.3
BRACKET_MA = (1390.0, 1760.0)  # [REQ] HW-020
T_RANGE_C = (-40.0, 105.0)  # [REQ] HW-020
T_REF_C = 25.0
R_ILIM1_K = 61.9
V_ILIM_V = 1.0  # [ASSUME] the datasheet does not give the voltage of the set pin
RON_MAX_OHM = 0.099  # [DS] 5.5, 2.5 to 5 V, up to TJ 125 degC
V_CLAMP = (5.25, 5.55)  # [DS] 5.5
I_EN_A = 2e-6  # [DS] 5.5, both directions
V_EN_ON = 1.9  # [DS] 5.5, highest turn-on threshold
V_PIN_MAX = 7.0  # [DS] 5.1, OUT, EN, ILIM, FAULT
V_IN_MAX = 20.0  # [DS] 5.1
R_EN_OHM = 300e3
I_FAULT_LEAK_A = 1e-6  # [DS] 5.5
T_ON_MAX_S = 7.3e-3  # [DS] 5.6, 1 uF and 100 ohm
T_DEGLITCH_MIN_S = 5e-3  # [DS] 5.6

# ---- the other parts
R_TOL = 0.01  # [EV] resistors.yaml, 1 % parts
R_SU1_OHM = 220.0
I_U1_TYP_A = 100e-6  # [EV] TUSB321 6.5: active and unattached, typical value; no maximum is given
U1_VDD_MIN = 4.5  # [EV] TUSB321.rec_vdd
U1_VDD_ABS = 6.0  # [EV] TUSB321.abs_max_vdd
R_PATH_OHM = 0.0111  # J1 to U7 on the stored board: 15 mV at 1.35 A (power check, plan 34)
I_LOAD_A = 1.35  # [REQ] highest total limit of the firmware
U5_VIT, U5_VIT_TOL, U5_HYS = 0.405, 0.015, 0.03  # [EV] TPS3808G01: accuracy, highest hysteresis
U5_I_SENSE_A = 25e-9  # [EV]
U5_I_LEAK_A = 300e-9  # [EV] TPS3808G01.ioh_reset
R26_OHM, R27_OHM = 910e3, 100e3
HOLDOFF_S = (0.2218, 0.5727)  # holdoff_cap.tps3808_window(68 nF, 5 %)
V33 = (3.3 * 0.98, 3.3 * 1.02)  # [ASSUME] 2 % for the regulator over load and temperature
VIH, VIL = 0.75, 0.25  # [EV] ESP32-C3, share of the 3.3 V supply
I_PIN_A = 50e-9  # [ASSUME] input leakage of a processor pin
V_OL = 0.4  # V, open-drain outputs at a small current (U1, U5: datasheet limits at 1 mA or more)

# ---- vias
HOLE_MM, PLATING_UM = 0.2, 18.0  # 18 um: lowest average of IPC-6012 class 2 [ASSUME for the shop]
RISE_K = 10.0

# resistor classes: tolerance, ppm/K, soldering, life (hw/evidence/parts/ilim-resistors.yaml)
RT_CLASS = (0.001, 50.0, 0.005, 0.005)  # Yageo RT0603BRE: the chosen part
AT_CLASS = (0.001, 50.0, 0.0005, 0.001)  # less drift; no part of 61.9 kohm was found in stock


def ios_min(r_k: float) -> float:
    """Lowest limit in mA. [DS] equation 1, R in kohm."""
    return float(97399.0 / r_k**1.015 - 30.0)


def ios_nom(r_k: float) -> float:
    return float(98322.0 / r_k**1.003)


def ios_max(r_k: float) -> float:
    return float(96754.0 / r_k**0.985 + 30.0)


def tol_eff(
    drift: tuple[float, float, float, float], t_range: tuple[float, float] = T_RANGE_C
) -> float:
    """Worst deviation of the resistor as a fraction."""
    tol, ppm, solder, life = drift
    span = max(abs(t - T_REF_C) for t in t_range)
    return tol + ppm * 1e-6 * span + solder + life


def window_ma(
    r_k: float,
    drift: tuple[float, float, float, float],
    leak_a: float = 0.0,
    t_range: tuple[float, float] = T_RANGE_C,
) -> tuple[float, float]:
    """Lowest and highest limit in mA. A leakage from the set pin to ground raises the limit."""
    te = tol_eff(drift, t_range)
    r_low = 1.0 / (1.0 / (r_k * (1 - te)) + leak_a * 1e3 / V_ILIM_V)
    return ios_min(r_k * (1 + te)), ios_max(r_low)


def leak_allowed_a(r_k: float, drift: tuple[float, float, float, float]) -> float:
    """Largest leakage (A) at the set pin for which the limit stays in the bracket."""
    lo, hi = 0.0, 10e-6
    if window_ma(r_k, drift)[1] > BRACKET_MA[1]:
        return 0.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if window_ma(r_k, drift, mid)[1] <= BRACKET_MA[1]:
            lo = mid
        else:
            hi = mid
    return lo


def resistor_band_k() -> tuple[float, float]:
    """R_ILIM1 measured after assembly (soldering is in the value): band for the bracket.

    The temperature and the life of the chosen part come on top of the measured value.
    """
    later = tol_eff((0.0, RT_CLASS[1], 0.0, RT_CLASS[3]))
    r = [30.0 + i * 0.01 for i in range(6000)]
    ok = [
        x
        for x in r
        if ios_min(x * (1 + later)) >= BRACKET_MA[0] and ios_max(x * (1 - later)) <= BRACKET_MA[1]
    ]
    return min(ok), max(ok)


def vdd_u1(v_j1: float, i_load: float = I_LOAD_A, i_u1: float = I_U1_TYP_A) -> float:
    """Lowest VDD_U1 (V) with `v_j1` at the connector."""
    i_div = v_j1 / (R26_OHM + R27_OHM)
    drop = (i_u1 + i_div) * R_SU1_OHM * (1 + R_TOL)
    return min(v_j1 - i_load * (R_PATH_OHM + RON_MAX_OHM), V_CLAMP[0]) - drop


def i_u1_allowed(v_j1: float) -> float:
    """Largest current of U1 (A) for which it still has 4.5 V."""
    return (vdd_u1(v_j1, i_u1=0.0) - U1_VDD_MIN) / (R_SU1_OHM * (1 + R_TOL))


def level_high(r_up: float, i_leak: float, v: float = V33[0]) -> float:
    """High level behind a pull-up as a share of the 3.3 V supply."""
    return (v - r_up * (1 + R_TOL) * i_leak) / v


def cc_low() -> float:
    """Low level at GPIO0 as a share of 3.3 V: R28 to +3V3, R23 to OUT1."""
    v, r28, r23 = V33[0], 100e3 * (1 - R_TOL), 10e3 * (1 + R_TOL)
    return (V_OL + (v - V_OL) * r23 / (r28 + r23)) / v


def threshold_v() -> tuple[float, float, float]:
    """VDD_U1 at which U5 trips: lowest falling, nominal, highest rising with hysteresis."""
    k = R26_OHM / R27_OHM
    lo, hi = k * (1 - R_TOL) / (1 + R_TOL), k * (1 + R_TOL) / (1 - R_TOL)
    leak = U5_I_SENSE_A * R26_OHM
    low = U5_VIT * (1 - U5_VIT_TOL) * (1 + lo) - leak
    high = U5_VIT * (1 + U5_VIT_TOL) * (1 + U5_HYS) * (1 + hi) + leak
    return low, U5_VIT * (1 + k), high


def via_current_a(hole_mm: float = HOLE_MM, internal: bool = True) -> float:
    """IPC-2221 current of one plated hole at a 10 K rise. The inner-layer constant is the safe one."""
    area_mil2 = math.pi * hole_mm * (PLATING_UM / 1000.0) / 0.0254**2
    k = 0.024 if internal else 0.048
    return float(k * RISE_K**0.44 * area_mil2**0.725)


def vias_needed(current_a: float, margin: float = 0.2) -> int:
    return math.ceil(current_a * (1 + margin) / via_current_a())


def enable_pin() -> tuple[float, float]:
    """(lowest voltage at 4.5 V input, highest current in the internal zener at 20 V input)."""
    return 4.5 - I_EN_A * R_EN_OHM * (1 + R_TOL), (V_IN_MAX - V_PIN_MAX) / (R_EN_OHM * (1 - R_TOL))


@dataclass(frozen=True)
class Check:
    name: str
    value: str
    limit: str
    ok: bool


def checks() -> list[Check]:
    lo, hi = window_ma(R_ILIM1_K, RT_CLASS)
    _, hi_leak = window_ma(R_ILIM1_K, RT_CLASS, 0.35e-6)
    th_low, th_nom, th_high = threshold_v()
    hold = level_high(100e3, U5_I_LEAK_A + I_PIN_A)
    fault = level_high(100e3, I_FAULT_LEAK_A + I_PIN_A)
    v475, i475 = vdd_u1(4.75), i_u1_allowed(4.75)
    v_en, _i_en = enable_pin()
    t_valid = T_ON_MAX_S + HOLDOFF_S[1]
    return [
        Check(
            "limit of U7, lowest", f"{lo:.0f} mA", f">= {BRACKET_MA[0]:.0f} mA", lo >= BRACKET_MA[0]
        ),
        Check(
            "limit of U7, highest, no leakage",
            f"{hi:.0f} mA",
            f"<= {BRACKET_MA[1]:.0f} mA",
            hi <= BRACKET_MA[1],
        ),
        Check(
            "limit of U7, highest, 0.35 uA leakage",
            f"{hi_leak:.0f} mA",
            f"<= {BRACKET_MA[1]:.0f} mA",
            hi_leak <= BRACKET_MA[1],
        ),
        Check(
            "limit of U7 above the firmware limit",
            f"{lo - I_LOAD_A * 1000:.0f} mA",
            "> 0 mA",
            lo > I_LOAD_A * 1000,
        ),
        Check("VDD_U1 at 4.75 V and full load", f"{v475:.3f} V", ">= 4.5 V", v475 >= U1_VDD_MIN),
        Check(
            "current of U1 that still gives 4.5 V",
            f"{i475 * 1e6:.0f} uA",
            "> 100 uA (typical)",
            i475 > I_U1_TYP_A,
        ),
        Check(
            "VDD_U1 at the highest clamp",
            f"{V_CLAMP[1]:.2f} V",
            "<= 5.5 V (U1 recommended), 6 V (maximum)",
            V_CLAMP[1] <= U1_VDD_ABS,
        ),
        Check("HOLD_OK high", f"{hold:.2f} x 3.3 V", f">= {VIH} x", hold >= VIH),
        Check("FAULT_IO high", f"{fault:.2f} x 3.3 V", f">= {VIH} x", fault >= VIH),
        Check("CC_IO_N low", f"{cc_low():.2f} x 3.3 V", f"<= {VIL} x", cc_low() <= VIL),
        Check(
            "U5 threshold, highest rising", f"{th_high:.2f} V", "< VDD_U1 at 4.75 V", th_high < v475
        ),
        Check("U5 threshold, highest falling", f"{th_high / (1 + U5_HYS):.2f} V", "record", True),
        Check(
            "U5 threshold, nominal and lowest", f"{th_nom:.2f} and {th_low:.2f} V", "record", True
        ),
        Check(
            "time from plug-in to HOLD_OK",
            f"{t_valid * 1000:.0f} ms",
            "< 2 s less 850 ms and the start",
            t_valid < 1.0,
        ),
        Check("enable pin at 4.5 V input", f"{v_en:.2f} V", f">= {V_EN_ON} V", v_en >= V_EN_ON),
        Check(
            "vias for the limit of U7, 20 % margin",
            f"{vias_needed(BRACKET_MA[1] / 1000)}",
            "record",
            True,
        ),
    ]


def main() -> int:
    print("| Check | Value | Limit | Result |\n|---|---|---|---|")
    result = checks()
    for c in result:
        print(f"| {c.name} | {c.value} | {c.limit} | {'pass' if c.ok else 'FAIL'} |")
    print("\nLimit window (mA) of U7 for 61.9 kohm, and the leakage that the bracket still permits")
    for name, drift in (("RT class (chosen)", RT_CLASS), ("AT class", AT_CLASS)):
        lo, hi = window_ma(R_ILIM1_K, drift)
        print(f"  {name}: {lo:.0f} to {hi:.0f}, {leak_allowed_a(R_ILIM1_K, drift) * 1e6:.2f} uA")
    band = resistor_band_k()
    print(f"R_ILIM1 measured on the board: {band[0]:.1f} to {band[1]:.1f} kohm")
    print("\nVDD_U1 (V) at full load, U1 at 100 uA")
    for v in (4.5, 4.6, 4.75, 5.0, 5.25, 5.5):
        print(f"  {v:.2f} V at J1: {vdd_u1(v):.3f} V, U1 may take {i_u1_allowed(v) * 1e6:.0f} uA")
    print(
        f"\nOne via, hole {HOLE_MM} mm, plating {PLATING_UM:.0f} um: {via_current_a():.2f} A at a {RISE_K:.0f} K rise"
    )
    return 0 if all(c.ok for c in result) else 1


if __name__ == "__main__":
    sys.exit(main())
