# SPDX-License-Identifier: Apache-2.0
"""Contact discharge on a USB data line: how much current reaches the module pin (HW-003).

Usage: python3 esd_usb.py   (needs ngspice; prints the table of the report of 2026-12-22)

Circuit: ESD gun (current source) at the connector -- array U16 to GND -- trace (L, C) -- series
resistor -- module pin with its internal clamp to GND.

Sources, read:
  Gun: IEC 61000-4-2 contact waveform as two Heidler terms; the parameters are checked in the tests
    against 15 A peak, 8 A at 30 ns and 4 A at 60 ns at 4 kV (secondary sources, standard not read).
  Array: TI TPD4E05U06 data sheet: TLP 10 V at 1 A, 14 V at 5 A, dynamic resistance 0.8 ohm,
    breakdown 6.5 to 8.5 V (hw/evidence/parts/tpd4e05u06.yaml holds the TLP points).
Assumptions (NOT from a data sheet or a measurement):
  The module pin clamp is not published: three cases (start voltage, series resistance).
  Trace 40 mm at 0.35 nH/mm and 0.1 pF/mm; array ground path 0.5 nH.
  One polarity (positive), one line, no board coupling, no USB cable.
"""

from __future__ import annotations

import math
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

GUN_REF_KV = 4.0
# (amplitude A, rise time constant s, decay time constant s), exponent N: the two Heidler terms.
GUN_TERMS = ((16.6, 1.1e-9, 2e-9), (9.3, 12e-9, 37e-9))
GUN_N = 1.8
# (volt, ampere) of the array, I/O to GND, positive polarity.
ARRAY_POINTS = ((0.0, 0.0), (6.5, 0.0), (7.5, 0.001), (10.0, 1.0), (14.0, 5.0), (42.0, 40.0))
TRACE_MM = 40.0
NH_PER_MM = 0.35
PF_PER_MM = 0.1
ARRAY_LG_NH = 0.5
CHIP_CLAMPS = ((5.0, 1.0), (7.0, 2.0), (7.0, 5.0))  # (start V, ohm)
LEVELS_KV = (4.0, 8.0)
SERIES_OHM = (0.0, 22.0, 33.0)


def gun_a(t: float, kv: float) -> float:
    """Gun current in ampere at time t for a contact discharge of kv."""
    total = 0.0
    for amp, t_rise, t_fall in GUN_TERMS:
        k = math.exp(-(t_rise / t_fall) * (GUN_N * t_fall / t_rise) ** (1.0 / GUN_N))
        x = (t / t_rise) ** GUN_N
        total += amp / k * x / (1.0 + x) * math.exp(-t / t_fall)
    return total * kv / GUN_REF_KV


@dataclass(frozen=True)
class Case:
    kv: float
    r_series: float
    v_chip: float = CHIP_CLAMPS[1][0]
    r_chip: float = CHIP_CLAMPS[1][1]
    trace_nh: float = (
        TRACE_MM * NH_PER_MM
    )  # array to module; parasitics.py gives the value of the stored board
    ground_nh: float = ARRAY_LG_NH


@dataclass(frozen=True)
class Result:
    peak_a: float
    at_30ns_a: float
    charge_nc: float


def _gun_expression(kv: float) -> str:
    terms = []
    for amp, t_rise, t_fall in GUN_TERMS:
        k = math.exp(-(t_rise / t_fall) * (GUN_N * t_fall / t_rise) ** (1.0 / GUN_N))
        x = f"pow(max(time,1e-15)/{t_rise},{GUN_N})"
        terms.append(f"{amp / k * kv / GUN_REF_KV}*{x}/(1+{x})*exp(-time/{t_fall})")
    return "+".join(terms)


def netlist(case: Case) -> str:
    array = ", ".join(f"{v},{i}" for v, i in ARRAY_POINTS)
    top = case.v_chip + case.r_chip * 100.0
    chip = f"0,0, {case.v_chip},0, {top},100"
    return f"""* ESD contact discharge on a USB data line
Bgun 0 conn I={_gun_expression(case.kv)}
Barr conn arr_g I=pwl(v(conn)-v(arr_g), {array})
Lg arr_g 0 {case.ground_nh}n
Lt conn mid {case.trace_nh}n
Ct mid 0 {TRACE_MM * PF_PER_MM}p
Rs mid pin {case.r_series + 0.001}
Vprobe pin chip 0
Bchip chip 0 I=pwl(v(chip), {chip})
.tran 10p 100n 0 10p
.measure tran peak max i(Vprobe)
.measure tran at30 find i(Vprobe) at=30n
.measure tran charge integ i(Vprobe) from=0 to=100n
.end
"""


def run(case: Case) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        cir = Path(tmp) / "esd.cir"
        cir.write_text(netlist(case), encoding="utf-8")
        out = subprocess.run(
            ["ngspice", "-b", str(cir)], capture_output=True, text=True, timeout=120, check=False
        )
    found = {}
    for name in ("peak", "at30", "charge"):
        m = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", out.stdout, re.MULTILINE)
        if m is None:
            raise RuntimeError(f"no {name} in ngspice output: " + (out.stdout + out.stderr)[-600:])
        found[name] = float(m.group(1))
    return Result(found["peak"], found["at30"], found["charge"] * 1e9)


def main() -> int:
    print("| Contact kV | Chip clamp (assumed) | Series R | Peak into pin | At 30 ns | Charge |")
    print("|---|---|---|---|---|---|")
    for kv in LEVELS_KV:
        for v_chip, r_chip in CHIP_CLAMPS:
            for r_series in SERIES_OHM:
                res = run(Case(kv, r_series, v_chip, r_chip))
                clamp = f"{v_chip:.0f} V + {r_chip:.0f} ohm"
                row = [f"{kv:.0f}", clamp, f"{r_series:.0f} ohm", f"{res.peak_a:.2f} A"]
                row += [f"{res.at_30ns_a:.2f} A", f"{res.charge_nc:.0f} nC"]
                print("| " + " | ".join(row) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
