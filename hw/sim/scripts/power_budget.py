# SPDX-License-Identifier: Apache-2.0
"""Power budgets of the no-gate design (plan 13 S1; SYS-020, SW-011, HW-020).

Usage:
  python3 power_budget.py            print the tables of the S1 report
  python3 power_budget.py --write    write docs/verification/power-budgets.json (status Proposed;
  only the owner approves)

What it computes, all deterministic, no network, no hardware:
  - the non-LED load (module and CPU at 3.3 V behind the linear regulator) and the LED budget of
  each power level, for the ESP32-C3 and the ESP32-C6 (plan 41: limited and full radio);
  - the limiter model of SW-011 in integer arithmetic (one scale factor in 1/256 steps for all
  channels, floor rounding, the
    estimate of the sent frame at most the available budget) for solid frames, and the hue error
    of a status palette;
  - the dark-current tripwire: the first dark current per LED at which a palette colour is all
  dark or has a hue error above the limit;
  - the U7 (TPS25200) limit bracket from `load_switch.window_ma`, with the margin to both edges
    of the HW-020 bracket, the shift per microampere of ILIM leakage, and the band of R_ILIM1
    that stays inside the bracket.

Source labels: [DS] a datasheet figure read and stored in hw/evidence/parts; [PLAN] a figure of plan
13 or its annex;
[ASSUME] a stated parameter that no source in this repository supports (TC-219 on the first board
replaces it).
Not covered: any measurement; the real LED driver; PWM phase and peak current (an average model);
temperature drift of the
channel current (the datasheet gives none, the spread margin stands in for it); the Wi-Fi transmit
duty of plan 07 (a lever only).
"""

from __future__ import annotations

import colorsys
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import load_switch  # noqa: E402  (the limit model of U7)

JSON_PATH = ROOT / "docs" / "verification" / "power-budgets.json"

# ---- LED ring
N_LED = 36  # [PLAN] SYS-001: 32 ring LEDs and 4 centre LEDs
# [DS] WS2812B-2020-V6.i_channel: 12 mA typical, the only figure (no minimum, no maximum)
I_CH_TYP_UA = 12_000
# [DS] WS2812B-2020-V6.i_quiescent: at most 1 uA, no signal, RGB channels off (not a lit ring)
I_DARK_UNLIT_UA = 1
# [ASSUME] ADR-0004 estimate for a powered LED that holds a frame; the bench (TC-219) decides
I_DARK_BASIS_UA = 1_000
# [ASSUME] margin on the channel and dark current for part spread and temperature; no datasheet
# figure
SPREAD_MARGIN_PERMILLE = 200
SCALE_STEPS = 256  # [PLAN] SW-011 criterion 7: scale granularity 1/256
HUE_LIMIT_DEG = (
    5.0  # [ASSUME] analyst's limit for the hue error of a status colour; the owner sets it
)
PALETTE = {  # [ASSUME] colours of the analysis; the real colours are configurable (SYS-018)
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "amber": (255, 160, 0),
}

# ---- non-LED load and limits
# [DS] ESP32-C3-MINI-1 Table 6-4, Wi-Fi 802.11b 1 Mbps +20.5 dBm, 100 % duty (spike-7-5-power-
# budget-paper.md E1)
I_TX_MA = 350.0
I_CPU_MA = 28.0  # [DS] same report, E6: CPU running, peripherals on
MARGIN_3V3 = 0.20  # [PLAN] A8: 20 % on the 3.3 V sum
# ESP32-C6-MINI-1 (plan 41, SW-045). [DS] ESP32-C6-MINI-1.i_tx_11g: the highest current without the
# 802.11b rates, at 19 dBm; the limit is 18 dBm
C6_TX_LIMITED_MA = 316.0
C6_TX_FULL_MA = 382.0  # [DS] ESP32-C6-MINI-1.i_tx_11b: 802.11b at 20.5 dBm
C6_CPU_MA = 38.0  # [DS] ESP32-C6-MINI-1.i_cpu_160: typical, all peripheral clocks on
DEFAULT_TOTAL_MA = 500.0  # [PLAN] SYS-020 default limit
ADVERTISED_MA = 1500.0  # [PLAN] SYS-020 advertised current
SYS020_MARGIN = 0.10  # [PLAN] SYS-020 margin on the advertised value
# [ASSUME] interim level until TC-213: the lower bound of the old step-2 bracket; no thermal
# result at any level above DEFAULT
HIGH_LOCKED_TOTAL_MA = 850.0
OTHER_3V3_MA = (
    5.0  # [ASSUME] regulator_heat.py I_OTHER; not in the baseline, reported against the margin
)
# [DS] regulator_heat.py I_GND of the TLV757P, typical; not in the baseline, reported against the
# margin
I_LDO_GND_MA = 0.025

# ---- U7 bracket and resistor
BRACKET_MA = load_switch.BRACKET_MA  # HW-020: at least [1.39] A and at most [1.76] A
T_RANGE_C = load_switch.T_RANGE_C  # HW-020: temperature of U7 and of the set resistor
R_ILIM1_K = load_switch.R_ILIM1_K
RT_CLASS = load_switch.RT_CLASS  # tolerance, ppm/K, soldering, life of the chosen part
AT_CLASS = (
    0.001,
    50.0,
    0.0005,
    0.001,
)  # tolerance, ppm/K, soldering, life: AT or MCT class with a 50 ppm/K part (annex A.4 (1))
DRIFT_CLASSES = {
    "Yageo RT, 0.1 %, 50 ppm/K, 1.0 % drift (chosen)": RT_CLASS,
    "AT or MCT, 0.1 %, 50 ppm/K": AT_CLASS,
    "0.1 %, 50 ppm/K, no drift": (0.001, 50.0, 0.0, 0.0),
    "1 %, 100 ppm/K": (0.01, 100.0, 0.0, 0.0),
}


# ---- budgets
def non_led_load_ua(
    i_tx_ma: float = I_TX_MA,
    i_cpu_ma: float = I_CPU_MA,
    margin: float = MARGIN_3V3,
    tx_duty: float = 1.0,
) -> int:
    """Non-LED current on the 5 V side in uA: ((TX peak x duty + CPU) x (1 + margin)); the
    linear regulator passes the 3.3 V current."""
    return round((i_tx_ma * tx_duty + i_cpu_ma) * (1.0 + margin) * 1000.0)


def non_led_margin_ua() -> int:
    """The 20 % margin of the non-LED load in uA: the part of the 5 V budget that no LED model
    may count on twice."""
    return round((I_TX_MA + I_CPU_MA) * MARGIN_3V3 * 1000.0)


def dark_margin_share(i_dark_ua_per_led: float, n: int = N_LED) -> float:
    """Dark current of all LEDs as a share of the non-LED margin (1.0: the whole margin)."""
    return n * i_dark_ua_per_led / non_led_margin_ua()


def other_loads_margin_share() -> float:
    """The other 3V3 loads (5 mA assumed) and the regulator ground current as a share of the
    non-LED margin."""
    return (OTHER_3V3_MA + I_LDO_GND_MA) * 1000.0 / non_led_margin_ua()


def total_limits_ma() -> dict:
    return {
        "DEFAULT": DEFAULT_TOTAL_MA,
        "HIGH_LOCKED": HIGH_LOCKED_TOTAL_MA,
        "HIGH": round(ADVERTISED_MA * (1.0 - SYS020_MARGIN), 3),
    }


def led_budgets_ua(tx_duty: float = 1.0) -> dict:
    """LED budget per power level in uA: the total limit minus the non-LED load."""
    load = non_led_load_ua(tx_duty=tx_duty)
    return {k: round(v * 1000.0) - load for k, v in total_limits_ma().items()}


def c6_loads_ua() -> dict:
    """Non-LED current of the ESP32-C6 in uA, for each mode of the radio (SW-045)."""
    return {
        "limited": non_led_load_ua(C6_TX_LIMITED_MA, C6_CPU_MA),
        "full": non_led_load_ua(C6_TX_FULL_MA, C6_CPU_MA),
    }


def c6_budgets_ua() -> dict:
    """LED budget per power level in uA for the ESP32-C6. DEFAULT takes the limited radio: with the
    full radio the source gives at least 1.5 A, or the firmware sends dark frames. The higher levels
    take the full radio."""
    load = c6_loads_ua()
    mode = {"DEFAULT": "limited", "HIGH_LOCKED": "full", "HIGH": "full"}
    return {k: round(v * 1000.0) - load[mode[k]] for k, v in total_limits_ma().items()}


def channel_current_ua(margin_permille: int = SPREAD_MARGIN_PERMILLE) -> int:
    return -(-I_CH_TYP_UA * (1000 + margin_permille) // 1000)


def dark_current_ua(i_dark_ua: int, margin_permille: int = SPREAD_MARGIN_PERMILLE) -> int:
    """Dark current per LED with the spread margin, rounded up."""
    return -(-i_dark_ua * (1000 + margin_permille) // 1000)


def avail_ua(budget_ua: int, dark_per_led_ua: int, n: int = N_LED) -> int:
    """Budget left for the lit channels after the dark current of all LEDs (zero or below: no
    budget)."""
    return budget_ua - n * dark_per_led_ua


# ---- limiter model (integer rules; the firmware module of S2 follows the same rules and its
# tests reproduce them)
def estimate_times_255(frame, i_ch) -> int:
    """255 x the estimated lit-channel current in uA of a frame of (r, g, b) tuples: sum of out
    value x channel current."""
    return sum(px[0] * i_ch[0] + px[1] * i_ch[1] + px[2] * i_ch[2] for px in frame)


def scaled(frame, s: int):
    return [
        (px[0] * s // SCALE_STEPS, px[1] * s // SCALE_STEPS, px[2] * s // SCALE_STEPS)
        for px in frame
    ]


def limit_frame(frame, avail: int, i_ch):
    """(scale in 1/256, sent frame): the largest scale 0..256 for which the sent frame fits
    `avail` (uA). The estimate is exact
    (no rounding of the estimate); a frame that fits is returned unchanged (scale 256); no
    budget gives scale 0 and all dark."""
    if avail <= 0:
        return 0, [(0, 0, 0)] * len(frame)
    if estimate_times_255(frame, i_ch) <= avail * 255:
        return SCALE_STEPS, list(frame)
    lo, hi = 0, SCALE_STEPS - 1  # scale 0 always fits (estimate 0); 256 does not
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if estimate_times_255(scaled(frame, mid), i_ch) <= avail * 255:
            lo = mid
        else:
            hi = mid - 1
    return lo, scaled(frame, lo)


def hue_deg(rgb):
    """Hue in degrees, or None for a colour with no hue (all dark or grey)."""
    r, g, b = rgb
    if r == g == b:
        return None
    return colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)[0] * 360.0


def hue_error_deg(wanted, sent):
    """Smallest angle between the hues of the wanted and the sent colour, or None when either
    has no hue."""
    a, b = hue_deg(wanted), hue_deg(sent)
    if a is None or b is None:
        return None
    d = abs(a - b)
    return min(d, 360.0 - d)


def palette_report(avail: int, i_ch, colours=None) -> dict:
    """Per palette colour, as a solid frame of N_LED LEDs: scale, sent value, hue error, dark,
    and whether the colour fails."""
    out = {}
    for name, rgb in (colours or PALETTE).items():
        s, sent = limit_frame([rgb] * N_LED, avail, i_ch)
        px = sent[0]
        dark = px == (0, 0, 0)
        err = hue_error_deg(rgb, px)
        out[name] = {
            "scale_q8": s,
            "sent": list(px),
            "max_channel": max(px),
            "hue_error_deg": None if err is None else round(err, 2),
            "dark": dark,
            "fails": dark or (err is not None and err > HUE_LIMIT_DEG),
        }
    return out


def first_dark_ua(
    level: str,
    colour: str,
    margin_permille: int = SPREAD_MARGIN_PERMILLE,
    limit_ua: int = 1500,
    tx_duty: float = 1.0,
):
    """First dark current per LED (uA, before the margin) at which `colour` fails (all dark or
    hue error above the limit) at `level`,
    or None when it does not fail up to `limit_ua`. A scan, not a bisection: the hue error is
    not monotone in the scale."""
    i_ch = (channel_current_ua(margin_permille),) * 3
    budget = led_budgets_ua(tx_duty)[level]
    for d in range(limit_ua + 1):
        av = avail_ua(budget, dark_current_ua(d, margin_permille))
        if palette_report(av, i_ch, {colour: PALETTE[colour]})[colour]["fails"]:
            return d
    return None


# ---- U7 limit
def _te(drift, t_range):
    return load_switch.tol_eff(drift, t_range)


def u7_bracket(r_k: float, drift=RT_CLASS, t_range=T_RANGE_C):
    """(minimum, maximum) limit in mA of U7 for a set resistor of `r_k` kohm."""
    return load_switch.window_ma(r_k, drift, t_range=t_range)


def within_bracket(r_k: float, drift=RT_CLASS, t_range=T_RANGE_C) -> bool:
    lo, hi = u7_bracket(r_k, drift, t_range)
    return BRACKET_MA[0] <= lo and hi <= BRACKET_MA[1]


def bracket_margins(r_k: float, drift=RT_CLASS, t_range=T_RANGE_C) -> dict:
    lo, hi = u7_bracket(r_k, drift, t_range)
    return {
        "min_ma": lo,
        "max_ma": hi,
        "min_margin_ma": lo - BRACKET_MA[0],
        "max_margin_ma": BRACKET_MA[1] - hi,
    }


def leakage_shift_ma_per_ua(r_k: float, drift=RT_CLASS, t_range=T_RANGE_C) -> float:
    """Rise of the maximum limit per microampere of leakage from the ILIM node to ground (V_ILIM
    1.0 V is [ASSUME], load_switch.V_ILIM_V)."""
    leaky = load_switch.window_ma(r_k, drift, 1e-6, t_range)[1]
    return leaky - load_switch.window_ma(r_k, drift, t_range=t_range)[1]


def resistor_band_k(drift=RT_CLASS, t_range=T_RANGE_C):
    """(r_min, r_max) in kohm: the set resistor band for which the limit model stays inside the
    bracket (bisection of `u7_bracket`)."""

    def solve(f, target, a=40.0, b=90.0):
        for _ in range(80):
            m = 0.5 * (a + b)
            if (f(m) - target) * (f(a) - target) > 0:
                a = m
            else:
                b = m
        return 0.5 * (a + b)

    r_min = solve(
        lambda r: u7_bracket(r, drift, t_range)[1], BRACKET_MA[1]
    )  # the maximum limit falls with R
    r_max = solve(
        lambda r: u7_bracket(r, drift, t_range)[0], BRACKET_MA[0]
    )  # the minimum limit falls with R
    return r_min, r_max


# ---- the stored table
def budget_table() -> dict:
    m = SPREAD_MARGIN_PERMILLE
    lo, hi = u7_bracket(R_ILIM1_K, RT_CLASS, T_RANGE_C)
    return {
        "schema": 2,
        "status": (
            "Approved (owner, Ben Spoor, 2026-12-05, "
            "docs/journal/2026-12-05-owner-approval-s1.md; recorded by the assistant). "
            "HIGH_LOCKED, the dark current and the channel maximum stay assumptions "
            "until TC-213 and TC-219. The block u7 follows HW-020 as amended on 2026-12-24 "
            "(docs/journal/2026-12-24-board-plan-approval.md)."
        ),
        "traces": [
            "SYS-020",
            "SW-011",
            "SW-045",
            "HW-020",
            "ADR-0043",
            "ADR-0053",
            "plan 13 S1",
            "plan 34",
            "plan 41",
        ],
        "generated_by": "hw/sim/scripts/power_budget.py --write",
        "total_limit_ma": total_limits_ma(),
        "chips": {
            "esp32c3": {
                "status": (
                    "Approved (owner, Ben Spoor, 2026-12-05, "
                    "docs/journal/2026-12-05-owner-approval-s1.md; recorded by the assistant)"
                ),
                "non_led_load_ua": {"full": non_led_load_ua()},
                "budget_ua": led_budgets_ua(),
            },
            "esp32c6": {
                "status": (
                    "Approved (owner, Ben Spoor, 2027-01-01, D140 and D145, "
                    "docs/journal/2027-01-01-owner-approval-plan-41.md; recorded by the assistant). "
                    "Calculated, not measured"
                ),
                "non_led_load_ua": c6_loads_ua(),
                "budget_ua": c6_budgets_ua(),
            },
        },
        "led_model": {
            "n_led": N_LED,
            "i_ch_ua": [channel_current_ua(m)] * 3,
            "i_dark_ua": dark_current_ua(I_DARK_BASIS_UA, m),
            "spread_margin_permille": m,
            "scale_steps": SCALE_STEPS,
            "hue_limit_deg": HUE_LIMIT_DEG,
        },
        "u7": {
            "r_ilim1_kohm": R_ILIM1_K,
            "drift_class": "Yageo RT, 0.1 %, 50 ppm/K, 1.0 % drift",
            "t_range_c": list(T_RANGE_C),
            "min_ma": round(lo, 1),
            "max_ma": round(hi, 1),
            "bracket_ma": list(BRACKET_MA),
        },
        "sources": {
            "i_ch_ua": "DS: 12 mA typical per channel (WS2812B-2020-V6.i_channel); ASSUME: margin",
            "i_dark_ua": "ASSUME: 1 mA per LED (ADR-0004) with margin; DS: 1 uA max, unlit only",
            "HIGH_LOCKED": "ASSUME: 850 mA total (old step-2 lower bound) until TC-213",
            "esp32c3": "PLAN A8: (350 + 28) mA x 1.2",
            "esp32c6": "DS: limited (316 + 38) mA x 1.2, full (382 + 38) mA x 1.2; "
            "DEFAULT takes limited, the higher levels take full",
        },
    }


def report_lines() -> list[str]:
    """The tables of the S1 report as text lines."""
    m = SPREAD_MARGIN_PERMILLE
    margin_ma = (I_TX_MA + I_CPU_MA) * MARGIN_3V3
    other_ma = OTHER_3V3_MA + I_LDO_GND_MA
    out = [
        f"== non-LED load: {non_led_load_ua()} uA ({non_led_load_ua() / 1000:.1f} mA); "
        f"other 3V3 loads {other_ma:.3f} mA are {100 * other_ma / margin_ma:.1f} % "
        f"of the {margin_ma:.1f} mA margin",
        "   dark current of all LEDs as a share of that margin: "
        f"1 uA {dark_margin_share(1):.4f}, 500 uA {dark_margin_share(500):.2f}, "
        f"1000 uA {dark_margin_share(1000):.2f}, "
        f"whole margin at {non_led_margin_ua() // N_LED} uA per LED",
        f"== total limits mA: {total_limits_ma()}  LED budgets uA: {led_budgets_ua()}",
    ]
    out.append(f"== ESP32-C6: non-LED loads uA {c6_loads_ua()}  LED budgets uA: {c6_budgets_ua()}")
    for duty in (1.0, 0.5, 0.25, 0.1):
        load = non_led_load_ua(tx_duty=duty) / 1000
        out.append(
            f"   tx duty {duty:.2f}: non-LED {load:.1f} mA, "
            f"DEFAULT LED budget {led_budgets_ua(duty)['DEFAULT'] / 1000:.1f} mA"
        )
    out.append(
        f"== palette, margin {m} permille (i_ch {channel_current_ua(m)} uA), "
        "per LED dark current basis (before margin) in uA"
    )
    i_ch = (channel_current_ua(m),) * 3
    for dark in (1, 500, 1000):
        for level, budget in led_budgets_ua().items():
            av = avail_ua(budget, dark_current_ua(dark, m))
            rep = palette_report(av, i_ch)
            wh = limit_frame([(255, 255, 255)] * N_LED, av, i_ch)
            colours = "  ".join(
                f"{n} s={r['scale_q8']} max={r['max_channel']} hue={r['hue_error_deg']}"
                f"{' FAIL' if r['fails'] else ''}"
                for n, r in rep.items()
            )
            out.append(
                f"dark {dark:4d} {level:<11} avail {av:8d} uA  white s={wh[0]:3d} "
                f"max={max(wh[1][0]):3d}  | {colours}"
            )
    out.append(
        "== tripwire: first dark current per LED (uA, before margin) at which a colour fails"
    )
    for margin in (0, 100, m, 300):
        for level in ("DEFAULT", "HIGH_LOCKED"):
            first = {c: first_dark_ua(level, c, margin) for c in PALETTE}
            out.append(f"   margin {margin:3d} permille {level:<11} {first}")
    out.append(f"== U7 bracket {BRACKET_MA} mA over {T_RANGE_C} degC, R_ILIM1 {R_ILIM1_K:.1f} kohm")
    for name, drift in DRIFT_CLASSES.items():
        mg = bracket_margins(R_ILIM1_K, drift)
        out.append(
            f"   {name:<42} {mg['min_ma']:.0f} to {mg['max_ma']:.0f} mA, margins "
            f"{mg['min_margin_ma']:.1f} and {mg['max_margin_ma']:.1f} mA, "
            f"tol_eff {100 * _te(drift, T_RANGE_C):.3f} %"
        )
    out.append(
        f"   leakage shift of the maximum: {leakage_shift_ma_per_ua(R_ILIM1_K):.1f} mA per uA"
    )
    r_min, r_max = resistor_band_k()
    out.append(f"   R_ILIM1 band for the design basis: {r_min:.3f} to {r_max:.3f} kohm")
    above = u7_bracket(R_ILIM1_K)[0] - total_limits_ma()["HIGH"]
    out.append(f"   U7 minimum above the HIGH total limit by {above:.1f} mA")
    return out


def main(argv) -> int:
    if "--write" in argv:
        JSON_PATH.write_text(json.dumps(budget_table(), indent=2) + "\n")
        print("wrote", JSON_PATH)
        return 0
    print("\n".join(report_lines()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
