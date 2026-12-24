#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Supply options for the board change plan (plan 34; HW-010, HW-015, HW-017, HW-020; RISK-046).

Analysis, not a measurement. Three questions:

1. Hot plug. How high does VBUS_IC go for a live plug-in, with and without a damping pair (a resistor
   in series with a capacitor)? ngspice, one RLC loop. TVS1 is left out: its breakdown can be as high as
   9.5 V (pesd5v0s1ba.yaml), so it does not help in the worst case.
   ASSUMPTIONS (not from a datasheet): loop inductance 0.3 to 1.0 uH, loop resistance 0.05 to 0.25 ohm,
   effective capacitance of C2 (4.7 uF nominal) 2.5 to 4.7 uF, an ideal contact, a stiff source.
2. Supply of the CC chip U1 (needs 4.5 V) behind R_SU1 with the zener DZ1. The zener curve goes
   through the two datasheet points of bzx84c5v1.yaml: Vz at 5 mA, and Vz less the voltage of the
   dynamic resistance between 1 and 5 mA. Below 1 mA the current falls by a factor of ten for each
   0.5 V (ASSUMPTION). The fitted part (BZT52C5V1S) has no read datasheet.
3. A loose plug: the contact opens and closes while the switch is on (`recontact`).

Run: python3 -I hw/sim/scripts/board_supply_options.py
"""

from __future__ import annotations

import itertools
import re
import subprocess
import tempfile
from pathlib import Path

LOOP_L = (0.3e-6, 1.0e-6)
LOOP_R = (0.05, 0.25)
C2_EFF = (2.5e-6, 4.7e-6)
V_SOURCE = 5.5
C_5V = (12e-6, 40e-6)  # F, assumed effective capacitance of +5V
R_SWITCH = (0.05, 0.099)  # ohm, 0.05 assumed; 0.099 is the TPS25200 maximum
V_U7_NOW = 7.0  # V, TPS2553 absolute maximum at IN
V_U7_NEW = 20.0  # V, TPS25200 absolute maximum at IN (SLVSCJ0F, 5.1)

I_ZT, I_ZK = 5e-3, 1e-3
KNEE_V_PER_DECADE = 0.5
I_U1 = 100e-6  # A, tusb321.yaml, unattached


def measure(net: str, names: tuple[str, ...]) -> list[float]:
    """Run one netlist in ngspice and return the named measurements."""
    with tempfile.TemporaryDirectory() as d:
        cir = Path(d) / "c.cir"
        cir.write_text(net)
        out = subprocess.run(
            ["ngspice", "-b", str(cir)], capture_output=True, text=True, timeout=60, check=False
        )
    found = [re.search(rf"^{n}\s*=\s*([0-9.eE+-]+)", out.stdout, re.MULTILINE) for n in names]
    values = [float(m.group(1)) for m in found if m]
    if len(values) != len(names):
        raise RuntimeError("no result in ngspice output: " + out.stdout[-400:] + out.stderr[-400:])
    return values


def peak(ind: float, res: float, c2: float, damp: tuple[float, float] | None) -> float:
    """Peak of VBUS_IC (V) after an ideal plug-in; `damp` is (ohm, farad)."""
    extra = f"RD in d {damp[0]}\nCD d 0 {damp[1]}\n" if damp else ""
    net = f"""* live plug-in
VS s 0 PWL(0 0 10n {V_SOURCE} 1 {V_SOURCE})
RS s a {res}
LS a in {ind}
C2 in 0 {c2}
{extra}RB in 0 10k
.tran 20n 60u 0 20n
.meas tran vmax MAX v(in)
.end
"""
    return measure(net, ("vmax",))[0]


def worst_peak(damp: tuple[float, float] | None) -> tuple[float, float]:
    """Lowest and highest peak over the assumed cable and capacitor corners."""
    v = [peak(i, r, c, damp) for i, r, c in itertools.product(LOOP_L, LOOP_R, C2_EFF)]
    return min(v), max(v)


def recontact(ind: float, res: float, c_out: float, r_switch: float, r_u1: float) -> list[float]:
    """Peaks (V) of VBUS_IC, +5V and VDD_U1 when a loose plug makes contact again at 2.5 V.

    The switch is still on. Its clamp and its current limit are left out (no data on their speed),
    so this is an upper bound. VDD_U1 has 70 nF effective behind r_u1.
    """
    v0 = 2.5
    net = f"""* contact again, switch on, no clamp
VS s 0 PWL(0 {v0} 1u {v0} 1.01u {V_SOURCE} 1 {V_SOURCE})
RS s a {res}
LS a in {ind}
C2 in 0 {C2_EFF[0]} IC={v0}
RSW in o {r_switch}
CO o 0 {c_out} IC={v0}
RL o 0 20
RF o u {r_u1}
CF u 0 70n IC={v0}
.tran 50n 100u 0 50n UIC
.meas tran vin MAX v(in)
.meas tran vout MAX v(o)
.meas tran vu MAX v(u)
.end
"""
    return measure(net, ("vin", "vout", "vu"))


def zener_current(v: float, vz: float, z_knee: float) -> float:
    """Zener current (A) at `v`. `z_knee` is the mean dynamic resistance between 1 and 5 mA."""
    span = z_knee * (I_ZT - I_ZK)
    v_knee = vz - span
    if v >= v_knee:
        return I_ZK + (v - v_knee) / z_knee
    return float(I_ZK * 10 ** ((v - v_knee) / KNEE_V_PER_DECADE))


def u1_supply(vbus: float, vz: float, z_knee: float, r_series: float = 470.0) -> float:
    """VDD_U1 (V) for VBUS_IC = `vbus`, by bisection."""
    lo, hi = 0.0, vbus
    for _ in range(60):
        mid = (lo + hi) / 2
        if (vbus - mid) / r_series > zener_current(mid, vz, z_knee) + I_U1:
            lo = mid
        else:
            hi = mid
    return lo


def main() -> None:
    print("Hot plug, highest VBUS_IC (V) over the assumed corners, source 5.5 V")
    print(f"limit now {V_U7_NOW} V (TPS2553), limit with TPS25200 {V_U7_NEW} V")
    print("| Damping | lowest peak | highest peak |\n|---|---|---|")
    cases: list[tuple[str, tuple[float, float] | None]] = [("none", None)]
    for c in (2.5e-6, 5e-6, 10e-6, 22e-6):
        cases += [(f"{r} ohm + {c * 1e6:.1f} uF effective", (r, c)) for r in (0.33, 0.68, 1.0)]
    for name, damp in cases:
        lo, hi = worst_peak(damp)
        print(f"| {name} | {lo:.2f} | {hi:.2f} |")
    print("\nContact again with the switch on, highest peak (V), clamp and limit left out")
    print("| Series resistor of U1 | VBUS_IC | +5V | VDD_U1 |\n|---|---|---|---|")
    for r_u1 in (1.0, 100.0, 220.0, 470.0):
        rows = [
            recontact(i, r, c, sw, r_u1)
            for i, r, c, sw in itertools.product(LOOP_L, LOOP_R, C_5V, R_SWITCH)
        ]
        top = [max(col) for col in zip(*rows, strict=True)]
        print(f"| {r_u1:.0f} ohm | " + " | ".join(f"{x:.2f}" for x in top) + " |")
    print("\nVDD_U1 (V) behind 470 ohm and the zener; U1 needs 4.5 V")
    print("| VBUS_IC | Vz 4.8 V, 60 ohm | Vz 4.8 V, 200 ohm | Vz 5.1 V, 200 ohm | Vz 5.4 V |")
    print("|---|---|---|---|---|")
    for vbus in (4.5, 4.75, 5.0, 5.25, 5.5):
        v = [u1_supply(vbus, *z) for z in ((4.8, 60.0), (4.8, 200.0), (5.1, 200.0), (5.4, 60.0))]
        print(f"| {vbus} | " + " | ".join(f"{x:.2f}" for x in v) + " |")


if __name__ == "__main__":
    main()
