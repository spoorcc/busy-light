# SPDX-License-Identifier: Apache-2.0
"""Part temperature ratings against the closed-housing estimate (HW-013).
Analysis, not a measurement.

Usage: python3 part_temperatures.py   (prints the tables of the report of 2026-12-22)

The air and the parts in the housing are at least as warm as the shell, so the mean shell
temperature of thermal_lumped.py (room 35 degC, four cases) is used as the lowest ambient of a part.
Junction temperatures of U7 and U8 come from hw/sim/scripts/u7_thermal.py and regulator_heat.py.

Ratings: hw/evidence/parts/*.yaml where a claim is filed; X5R is the class definition (-55 to
85 degC); the switch figure is from distributor listings found by web search, the maker's data sheet
was not read."""

from __future__ import annotations

import sys
from pathlib import Path

import thermal_lumped as tl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hw" / "sim" / "scripts"))

import regulator_heat as reg  # noqa: E402
import u7_thermal as u7  # noqa: E402

ROOM_C = 35.0
AMBIENT_RATINGS = (
    ("U1 TUSB321 (CC detection)", 70.0, "TUSB321.rec_ta"),
    ("SW1 B3U-1000P (button)", 70.0, "web search, not the maker's sheet"),
    ("D1 to D36 WS2812B-2020", 85.0, "WS2812B-2020-V6.abs_max_topt"),
    ("J1 USB-C receptacle", 85.0, "USB-C-RECEPTACLE.temp_range"),
    ("X5R capacitors (C2, C3, C5 to C7)", 85.0, "class definition"),
    ("U9 ESP32-C3-MINI-1-H4X", 105.0, "esp32-c3-mini-1.yaml, part description"),
)
# U8 3V3 load cases of regulator_heat.SCENARIOS: the second (polling) and the third (download).
REG_CASES = (("U8 polling", 1), ("U8 firmware download", 2))


def shells_c(level: str) -> list[float]:
    """Mean shell temperatures of the four cases of a level at 35 degC, lowest first."""
    return sorted(c.shell_c for c in tl.cases() if c.level == level and c.t_amb == ROOM_C)


def exceeded(rating_c: float, level: str) -> int:
    """In how many of the four cases the shell alone is above the rating."""
    return sum(t > rating_c for t in shells_c(level))


def junctions(level: str) -> dict[str, list[float]]:
    """Junction temperature per case: U7 at the level current, U8 per load case and package data."""
    air = shells_c(level)
    amps = tl.limits_ma()[level] / 1000.0
    out = {"U7": [u7.junction_c(amps, t) for t in air]}
    rth = dict(reg.RTH)
    for name, index in REG_CASES:
        _label, tx, rx = reg.SCENARIOS[index]
        power_w = reg.power(reg.avg_current(tx, rx))
        for board in ("DBV EVM", "DBV JEDEC"):
            out[f"{name}, {board}"] = [t + rth[board] * power_w for t in air]
    return out


def main() -> int:
    levels = list(tl.limits_ma())
    print("| Level | Mean shell, four cases (degC) |")
    print("|---|---|")
    for level in levels:
        print(f"| {level} | {', '.join(f'{t:.0f}' for t in shells_c(level))} |")
    print("\nCases of four in which the shell alone is above the part rating:\n")
    print("| Part | Rating degC | " + " | ".join(levels) + " | Source |")
    print("|---|---|" + "---|" * len(levels) + "---|")
    for part, rating, source in AMBIENT_RATINGS:
        counts = " | ".join(str(exceeded(rating, level)) for level in levels)
        print(f"| {part} | {rating:.0f} | {counts} | {source} |")
    print("\nJunction temperature (degC), lowest and highest case; the limit is 125 degC:\n")
    print("| Part and case | " + " | ".join(levels) + " |")
    print("|---|" + "---|" * len(levels))
    table = {level: junctions(level) for level in levels}
    for name in table[levels[0]]:
        cells = [f"{min(table[lv][name]):.0f} to {max(table[lv][name]):.0f}" for lv in levels]
        print(f"| {name} | " + " | ".join(cells) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
