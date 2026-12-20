# SPDX-License-Identifier: Apache-2.0
"""Worst case of the HOLD_OK divider R6 / R29 at GPIO6 (ADR-0036, HW-008, HW-026). Analysis, not a measurement.

HOLD_OK is the open-drain RESET of U5, pulled up by R6 (100 kohm) to VDD_U1 and divided by R29 to ground; the node
goes to GPIO6 of the module (3V3). VDD_U1 is VBUS_IC behind R_SU1 (470 ohm) and the zener DZ1 (ADR-0025).

Question of 2026-12-20: may R29 move from 180 kohm (extended part) to a part that costs no feeder-loading fee in
Economic PCBA: 200 kohm (basic, C25764) or 150 kohm (promotional extended, C25755)?

Two limits at GPIO6:
  low side  - the node must read high (VIH = 0.75 x VDD33, module datasheet Table 6-3) when U5 has released and the
              supply is valid; VBUS_IC is taken at the 4.5 V sag floor of the project (analysis-supply-pin-surge.md).
  high side - the node must not exceed VDD33 + 0.3 V (VIH maximum of Table 6-3; the module datasheet gives no
              separate absolute maximum for a GPIO pin, evidence ESP32-C3-MINI-1.abs_max_gpio_voltage, source-missing).
Inputs and their sources:
  R6 100 kohm and R29 1 % (resistors of the schematic, UNI-ROYAL 0402WGF series, 1 %); R_SU1 470 ohm 1 %;
  DZ1 zener 5.4 V at 5 mA with 60 ohm (the BZX84-C5V1 rows, hw/evidence/parts/bzx84c5v1.yaml; the BZT52C5V1S rows of
    the two makers show 4.8 to 5.4 V and 60 ohm in their shop listings, datasheets not read);
  U5 RESET leakage 300 nA max at 6.5 V (tps3808g01.yaml, IOH);
  GPIO input leakage: not in the evidence register (ESP32-C3-MINI-1 leakage claim is missing). ASSUMED +-1 uA;
  VDD33 3.3 V +-3 % (ASSUMED envelope; the TLV75733P accuracy is not in the evidence register);
  U1 (TUSB321) 100 uA max, U5 supply 10 uA (ASSUMED, datasheet typical 2.4 uA).
Run: python3 -I hold_ok_divider.py
"""

R6 = 100e3
R_SU1 = 470.0
TOL = 0.01
VZ_MAX, VZ_MIN, IZ_TEST, RDIF = 5.4, 4.8, 5e-3, 60.0
I_RESET_LEAK = 300e-9
I_GPIO_LEAK = 1e-6  # assumed
VDD33_NOM, VDD33_TOL = 3.3, 0.03  # assumed envelope
VIH_FACTOR = 0.75
VIH_MAX_ABOVE_VDD = 0.3
I_U1, I_U5 = 100e-6, 10e-6
VBUS_IC_FLOOR = 4.5  # V, sag floor of the project


def node(v1: float, r29: float, *, ratio_low: bool, leak: float) -> float:
    """GPIO6 level for VDD_U1 = v1. ratio_low picks the resistor corners that give the lowest ratio (else the
    highest). leak is a current out of the node (A, positive pulls the node down)."""
    a = (1 + TOL) if ratio_low else (1 - TOL)
    b = (1 - TOL) if ratio_low else (1 + TOL)
    r6, r29c = R6 * a, r29 * b
    return (v1 / r6 - leak) / (1 / r6 + 1 / r29c)


def vdd_u1_low(vbus_ic: float, r29: float) -> float:
    """VDD_U1 at the low end: VBUS_IC minus the drop of R_SU1 (high corner) at the load of U1, U5 and the divider."""
    v = vbus_ic
    for _ in range(30):
        i = I_U1 + I_U5 + v / (R6 * (1 - TOL) + r29 * (1 - TOL))
        v = vbus_ic - R_SU1 * (1 + TOL) * i
    return v


def vdd_u1_high(vbus_ic: float) -> float:
    """VDD_U1 at the high end: the zener clamp at its 5.4 V maximum (model of hw/kicad/sim/vdd_u1_clamp.py)."""
    if vbus_ic <= VZ_MAX:
        return vbus_ic
    return (VZ_MAX + RDIF * vbus_ic / R_SU1 - RDIF * IZ_TEST) / (1.0 + RDIF / R_SU1)


def vih_max_corner() -> float:
    return VIH_FACTOR * VDD33_NOM * (1 + VDD33_TOL)


def limit_high() -> float:
    return VDD33_NOM * (1 - VDD33_TOL) + VIH_MAX_ABOVE_VDD


def low_margin(r29: float, vbus_ic: float = VBUS_IC_FLOOR) -> float:
    """Level at GPIO6 minus VIH (worst corners) at the given VBUS_IC, in V. Negative: reads low."""
    v1 = vdd_u1_low(vbus_ic, r29)
    return node(v1, r29, ratio_low=True, leak=I_RESET_LEAK + I_GPIO_LEAK) - vih_max_corner()


def high_margin(r29: float, vbus_ic: float = 5.5) -> float:
    """VDD33 + 0.3 V (worst) minus the level at GPIO6 (worst corners), in V. Negative: above the limit."""
    v1 = vdd_u1_high(vbus_ic)
    return limit_high() - node(v1, r29, ratio_low=False, leak=0.0)


def high_margin_flat(r29: float) -> float:
    """Same as high_margin, but VDD_U1 held at the 5.4 V zener maximum (the bound of the ADR-0036 text: no current
    dependence of the zener voltage). Used because the datasheet of the zener is not read."""
    return limit_high() - node(VZ_MAX, r29, ratio_low=False, leak=0.0)


def read_high_threshold(r29: float) -> float:
    """Lowest VBUS_IC at which the node reads high with the worst corners (bisection)."""
    lo, hi = 3.0, 5.5
    for _ in range(60):
        mid = (lo + hi) / 2
        if low_margin(r29, mid) >= 0:
            hi = mid
        else:
            lo = mid
    return hi


def main() -> None:
    print(
        "R29 | nominal ratio | GPIO6 nominal at VDD_U1 5.4 V | low margin at VBUS_IC 4.5 V | at 4.75 V | read-high"
        " threshold VBUS_IC | high margin at 5.5 V (zener model) | high margin, VDD_U1 flat 5.4 V | GPIO6 at the 14 V TVS"
        " clamp (nominal)"
    )
    for r29 in (150e3, 180e3, 200e3):
        print(
            f"{r29 / 1e3:.0f} k | {r29 / (R6 + r29):.4f} | {5.4 * r29 / (R6 + r29):.3f} V | {low_margin(r29) * 1e3:+.0f} mV"
            f" | {low_margin(r29, 4.75) * 1e3:+.0f} mV | {read_high_threshold(r29):.2f} V | {high_margin(r29) * 1e3:+.0f} mV"
            f" | {high_margin_flat(r29) * 1e3:+.0f} mV | "
            f"{vdd_u1_high(14.0) * r29 / (R6 + r29):.2f} V"
        )
    print(f"VIH worst {vih_max_corner():.3f} V; limit worst VDD33_min + 0.3 = {limit_high():.3f} V")


if __name__ == "__main__":
    main()
