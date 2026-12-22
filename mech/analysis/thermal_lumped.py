# SPDX-License-Identifier: Apache-2.0
"""Closed-housing temperature estimate (MECH-005, HW-013, SYS-020; review RV-027 finding A3).
Analysis, not a measurement.

Usage: python3 thermal_lumped.py   (prints the tables of the report of 2026-12-22)

Model: the whole input power leaves through one isothermal shell by convection and radiation,
P = (h_conv + h_rad) x A x dT. Housing size from housing_params.py, current limits from
docs/verification/power-budgets.json.

Assumptions (stated, not measured): 5.0 V input; emissivity 0.9; h_conv 10 or 5 W/(m2 K); all
power becomes heat in the shell (the light that leaves makes the real value lower); both faces and
the side exchange heat (faces=2: upright or on feet with an open gap) or the bottom face does not
(faces=1: flat on a desk). The model gives a mean shell temperature. The lid above the LEDs and
the inside of
the housing are hotter than that, so a result inside a limit does not show that a part is
inside it."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import housing_params as hp

SIGMA = 5.670374e-8
EPS = 0.9
VBUS_V = 5.0
T_AMB_C = (35.0, 25.0)  # 35: the ambient of HW-013
H_CONV = (10.0, 5.0)
# MECH-005: the margin of [15] K below the heat deflection temperature (HDT) of the material.
# HDT: PETG 69 to 78 degC (ADR-0011 E2), ASA 103 degC.
TOLERANCE_K = 1e-9
MARGIN_K = 15.0
HDT_C = {"PETG low": 69.0, "PETG high": 78.0, "ASA": 103.0}
BUDGETS = Path(__file__).resolve().parents[2] / "docs" / "verification" / "power-budgets.json"


def area_m2(d_mm: float, h_mm: float, faces: int) -> float:
    """Side plus `faces` end faces of a cylinder."""
    d, h = d_mm / 1000.0, h_mm / 1000.0
    return math.pi * d * h + faces * math.pi * d * d / 4.0


def h_rad(t_surf_c: float, t_amb_c: float, eps: float) -> float:
    """Radiative coefficient between the shell and surroundings at the ambient temperature."""
    ts, ta = t_surf_c + 273.15, t_amb_c + 273.15
    return eps * SIGMA * (ts**2 + ta**2) * (ts + ta)


def rise_k(p_w: float, area: float, h_conv: float, eps: float, t_amb: float) -> float:
    """Temperature rise of the shell for a power in watts (damped fixed-point iteration)."""
    dt = 10.0
    for _ in range(500):
        new = p_w / ((h_conv + h_rad(t_amb + dt, t_amb, eps)) * area)
        if abs(new - dt) < TOLERANCE_K:
            break
        dt = 0.5 * (dt + new)
    return dt


def allowed_w(dt_k: float, area: float, h_conv: float, eps: float, t_amb: float) -> float:
    """Power that gives the rise `dt_k`."""
    return (h_conv + h_rad(t_amb + dt_k, t_amb, eps)) * area * dt_k


def housing_size_mm() -> tuple[float, float]:
    return hp.D_OUT, hp.Z_LID_TOP


def limits_ma() -> dict[str, float]:
    return json.loads(BUDGETS.read_text(encoding="utf-8"))["total_limit_ma"]


@dataclass(frozen=True)
class Case:
    level: str
    current_ma: float
    faces: int
    h_conv: float
    t_amb: float
    power_w: float
    shell_c: float


def cases() -> list[Case]:
    d, h = housing_size_mm()
    out = []
    for level, ma in limits_ma().items():
        p = VBUS_V * ma / 1000.0
        for faces in (2, 1):
            for hc in H_CONV:
                for ta in T_AMB_C:
                    shell = ta + rise_k(p, area_m2(d, h, faces), hc, EPS, ta)
                    out.append(Case(level, ma, faces, hc, ta, p, shell))
    return out


def main() -> int:
    d, h = housing_size_mm()
    both, desk = area_m2(d, h, 2) * 1e4, area_m2(d, h, 1) * 1e4
    print(f"Housing D {d} mm x H {h} mm; area {both:.1f} cm2, bottom excluded {desk:.1f} cm2")
    print("\n| Level | mA | W | faces | h_conv | room degC | mean shell degC |")
    print("|---|---|---|---|---|---|---|")
    for c in cases():
        row = [c.level, f"{c.current_ma:.0f}", f"{c.power_w:.2f}", str(c.faces)]
        row += [f"{c.h_conv:.0f}", f"{c.t_amb:.0f}", f"{c.shell_c:.0f}"]
        print("| " + " | ".join(row) + " |")
    print("\nPower and current that keep the mean shell at HDT - 15 K, room 35 degC, h_conv 10:")
    print("\n| Material | limit degC | faces | W | mA at 5 V |")
    print("|---|---|---|---|---|")
    for name, hdt in HDT_C.items():
        for faces in (2, 1):
            p = allowed_w(hdt - MARGIN_K - 35.0, area_m2(d, h, faces), 10.0, EPS, 35.0)
            limit, ma = hdt - MARGIN_K, p / VBUS_V * 1000.0
            print(f"| {name} | {limit:.0f} | {faces} | {p:.2f} | {ma:.0f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
