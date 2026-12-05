#!/usr/bin/env python3
"""Effective capacitance of the spike-board capacitors under DC bias (HW-014, HW-015).

Retention = 1 + dC/100 from the Samsung Electro-Mechanics Component Library (weblib.samsungsem.com,
DC Bias graph, "DC Bias, dC, 25degC, AC1Vrms, 1kHz"), read from the chart data of the page on
2026-11-09 for each chosen part, at the first listed bias point at or above the check voltage:
  C2 CL10A475KO8NNNC at 5.36 V: 2.008 uF of 4.268 uF at 0 V        -> 0.4705
  C3 CL21A106KAYNNNE at 5.48 V: dC -54.613 %                       -> 0.4539
  C5 CL10A225KO8NNNC at 5.48 V: dC -59.973 %                       -> 0.4003
  C6 CL10A106KP8NNNC at 3.34 V: dC -56.229 %                       -> 0.4377
  100n CL10B104KB8NNN (X7R 50 V) at 5.61 V: 0.10187 uF of 0.10204 uF -> 0.9983 (at 5.12 V: 1.0016)
The curves are typical values of the maker at 25 degC, not guaranteed limits. The retention is
applied to
the NOMINAL value, then the tolerance (-10 %) and the X5R temperature spread (-15 %, Samsung
reference
specification) are applied on top. This is conservative where the maker's 0 V reading is above
nominal
(C5: 2.385 uF against 2.2 uF), and it counts the temperature spread twice in part (the curve is at
25 degC
only; the spread is for the zero-bias value). The Samsung curve is the maker's data but is still
not a
guaranteed limit: the bench measurement (HW-014 / HW-015 criterion 2) stays open."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kicad" / "spike-gate" / "src"))
import bulk_cap_bounds as bcb  # noqa: E402
import led_cells  # noqa: E402  (hw/kicad/spike-gate/src: the LED references of both profiles)

TOL = 0.10  # K grade
TEMP = 0.15  # X5R and X7R spread
LOW = (1 - TOL) * (1 - TEMP)  # worst case low
HIGH = (1 + TOL) * (1 + TEMP)  # worst case high (taken at 0 V bias: no loss)
RETENTION = {
    "C2": 0.4705,
    "C3": 0.4539,
    "C5": 0.4003,
    "C6": 0.4377,
}  # Samsung curves, see the header

# ref: (net, nominal F, MPN, bias V at the check). Prices of detail: docs/verification/reports.
CAPS = {
    "C2": ("VBUS_IC", 4.7e-6, "CL10A475KO8NNNC", 5.25),
    "C3": ("+5V", 10e-6, "CL21A106KAYNNNE", 5.5),
    "C5": ("+5V", 2.2e-6, "CL10A225KO8NNNC", 5.5),
    "C6": ("+3V3", 10e-6, "CL10A106KP8NNNC", 3.3),
}
C_100N = 0.1e-6  # CL10B104KB8NNNC X7R, 50 V
RETENTION_100N = 0.9983  # Samsung curve at 5.61 V (first point at or above 5.5 V), see the header


def led_cap_count(profile: str | None = None) -> int:
    """LED bypass capacitors on +5V of a profile (None: the active one): 36 on r58."""
    return len(led_cells.cell_refs(profile))


N_LED_CAPS = led_cap_count()  # C8 to C23, C35 to C50 and C51 to C54 on +5V: 36 capacitors
# stored board: C24, C25, C26 behind series resistors (HW-015 criterion 1); C24 and C25 go with
# U14 and U15
N_VBUS_BEHIND_R_R58 = 3
N_VBUS_BEHIND_R = 1  # no-gate design (plan 13 S4): C26 only, behind R_SU1 and DZ1 at U1
USB_MIN, USB_MAX = 1.0e-6, 10.0e-6  # HW-015
HW014_MAX = 100e-6
LDO_NOMINAL_MIN, LDO_EFFECTIVE_MIN = bcb.C_MIN_LDO_NOMINAL, bcb.C_MIN_LDO_EFFECTIVE


def c_low(nominal: float, retention: float) -> float:
    """Effective capacitance at bias, tolerance and temperature at the low end."""
    return nominal * retention * LOW


def c_high(nominal: float) -> float:
    """Highest capacitance at 0 V bias (no loss), tolerance and temperature at the high end."""
    return nominal * HIGH


def break_even(nominal: float, required: float) -> float:
    """Retention at which c_low equals the required value."""
    return required / (nominal * LOW)


def hw015_low(retention: float = RETENTION["C2"]) -> float:
    """VBUS_IC at 5.25 V, only the capacitors on the net itself (C2)."""
    return c_low(CAPS["C2"][1], retention)


def hw015_high(n_behind_r: int = N_VBUS_BEHIND_R) -> float:
    """VBUS_IC at 0 V: C2 plus the 100 nF capacitors behind resistors, without protection parts."""
    return c_high(CAPS["C2"][1]) + n_behind_r * c_high(C_100N)


def hw014_ldo_input(retention: float = RETENTION["C5"]) -> float:
    """TLV757P input capacitor C5 only (C3 and the 100 nF are not counted)."""
    return c_low(CAPS["C5"][1], retention)


def hw014_sum_at_0v(profile: str | None = None) -> float:
    """All populated +5V capacitors at 0 V bias, spares not included."""
    n_led = led_cap_count(profile)
    return c_high(CAPS["C3"][1]) + c_high(CAPS["C5"][1]) + n_led * c_high(C_100N)


def spare_headroom(profile: str | None = None) -> float:
    return HW014_MAX - hw014_sum_at_0v(profile)


def c_100n_low_5v() -> float:
    """One 100 nF X7R capacitor at 5.5 V, bias, tolerance and temperature at the low end (X7R
    spread 15 %)."""
    return c_low(C_100N, RETENTION_100N)


def spare_nominal_max_at_0v() -> float:
    """Largest total nominal value of the spares C4 and C32 that keeps the populated sum
    within HW014_MAX,
    counting the spares at 0 V bias with the high factor (no bias loss)."""
    return spare_headroom() / HIGH


# Protection parts on VBUS_IC, upper bounds in F (web search snippets of 2026-11-09, datasheet
# PDFs not opened):
# BZX84-C5V1 (DZ1, DZ14, DZ15): 300 pF maximum in distributor listings, test condition not stated;
# USBLC6-2P6 (U6): ST lists 3.5 pF maximum I/O to GND, no figure for the VBUS pin (assumed not
# above the I/O value
# times 10: ASSUMPTION); TVS1: PESD5V0S1BA (owner choice 2026-11-09,
# surge option S1), 45 pF maximum (datasheet text via search).
PROTECTION_R58 = {
    "DZ1": 300e-12,
    "DZ14": 300e-12,
    "DZ15": 300e-12,
    "U6": 35e-12,
    "TVS1": 45e-12,
}  # the stored board
PROTECTION = {
    "DZ1": 300e-12,
    "U6": 35e-12,
    "TVS1": 45e-12,
}  # no-gate design: DZ14 and DZ15 go with U14 and U15 (plan 13 S4)


def protection_total(parts: dict[str, float] | None = None) -> float:
    return sum((PROTECTION if parts is None else parts).values())


def hw015_high_with_protection(
    n_behind_r: int = N_VBUS_BEHIND_R, parts: dict[str, float] | None = None
) -> float:
    return hw015_high(n_behind_r) + protection_total(parts)


def u6_vbus_break_even(
    n_behind_r: int = N_VBUS_BEHIND_R, parts: dict[str, float] | None = None
) -> float:
    """Capacitance of the USBLC6-2P6 VBUS pin that would use up the whole room on VBUS_IC at 0
    V (HW-015).
    The datasheet gives no VBUS-pin value (claim USBLC6-2P6.c_vbus is source-missing); this is
    the sensitivity."""
    return USB_MAX - hw015_high(n_behind_r) - (protection_total(parts) - PROTECTION["U6"])


def start_up_bound() -> float:
    """HW-014 upper bound from bulk_cap_bounds with C6 at its high value (module not counted)."""
    return bcb.c_max(c_3v3=c_high(CAPS["C6"][1]))


def main() -> None:
    u = 1e6  # F to uF
    c2, c5 = hw015_low() * u, hw014_ldo_input() * u
    high = hw015_high() * u
    print(f"retention {RETENTION}; low factor {LOW:.3f}; high factor {HIGH:.3f}")
    print(f"HW-015 C2 at 5.25 V: {c2:.2f} uF (need >= {USB_MIN * u:.1f});")
    print(f"  break-even retention {break_even(CAPS['C2'][1], USB_MIN):.2f}")
    print(f"HW-015 VBUS_IC at 0 V: {high:.2f} uF (need <= {USB_MAX * u:.1f}),")
    print("  protection parts not counted;")
    print(f"  room {(USB_MAX - hw015_high()) * u:.2f} uF")
    print(f"HW-015 protection parts bound {protection_total() * 1e9:.2f} nF;")
    with_prot = hw015_high_with_protection() * u
    print(f"  VBUS_IC at 0 V with them {with_prot:.3f} uF (need <= {USB_MAX * u:.1f})")
    print(f"HW-015 USBLC6-2P6 VBUS pin could be up to {u6_vbus_break_even() * u:.2f} uF")
    print(f"  before the 10 uF limit (assumed {PROTECTION['U6'] * 1e12:.0f} pF)")
    print(f"HW-014 C5 effective at 5.5 V: {c5:.2f} uF (need > {LDO_EFFECTIVE_MIN * u:.2f});")
    print(f"  break-even retention {break_even(CAPS['C5'][1], LDO_EFFECTIVE_MIN):.2f}")
    print(f"HW-014 populated sum at 0 V: {hw014_sum_at_0v() * u:.1f} uF;")
    print(f"  room for spares {spare_headroom() * u:.1f} uF")
    print(f"HW-014 start-up bound with C6 high: {start_up_bound() * u:.1f} uF")
    print("  (module capacitance not counted)")
    low_nf = c_100n_low_5v() * u * 1000
    print(f"100 nF X7R at 5.5 V: {low_nf:.1f} nF low case (retention {RETENTION_100N});")
    print(f"  spares C4 + C32 together at most {spare_nominal_max_at_0v() * u:.0f} uF nominal")
    c3 = c_low(CAPS["C3"][1], RETENTION["C3"]) * u
    c6 = c_low(CAPS["C6"][1], RETENTION["C6"]) * u
    print(f"C3 effective at 5.5 V (not a requirement): {c3:.2f} uF;")
    print(f"  C6 effective at 3.3 V: {c6:.2f} uF")


if __name__ == "__main__":
    main()
