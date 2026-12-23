# SPDX-License-Identifier: Apache-2.0
"""R6 / R29 pairs of the HOLD_OK divider with a 0.1 V margin at both limits (ADR-0036 revisit rule).

Uses the model of hold_ok_divider.py (same inputs, same worst corners). Only R6 changes per pair; the model's
R6 is set for each call and restored afterwards. Analysis, not a measurement, and no board change.

Metric, in volts:
  low  - GPIO6 level minus VIH (worst corners) at VBUS_IC 4.5 V, U5 released (must be at least 0.1 V)
  high - VDD33 minimum + 0.3 V minus the GPIO6 level with VDD_U1 held at the 5.4 V zener maximum (the ADR-0036
         bound, at least 0.1 V); the zener-current model at 5.5 V is printed for reference only.
Run: python3 -I hold_ok_pairs.py   (from this folder; prints the stored pair and the passing pairs)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hold_ok_divider as hod  # noqa: E402

MARGIN_MIN = 0.100  # V, ADR-0036 revisit rule
VBUS_IC_LOW = 4.5  # V, sag floor of the project

# IEC 60063 E96 mantissas; 1 % resistors.
E96 = (
    1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50,
    1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
    2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57,
    3.65, 3.74, 3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
    5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45,
    8.66, 8.87, 9.09, 9.31, 9.53, 9.76,
)  # fmt: skip
CANDIDATES = tuple(sorted({round(m * d) for m in E96 for d in (1e4, 1e5)}))


def margins(r6: float, r29: float) -> dict[str, float]:
    """Margins in V for one pair. R6 is restored afterwards."""
    saved = hod.R6
    hod.R6 = r6
    try:
        return {
            "low": hod.low_margin(r29, VBUS_IC_LOW),
            "high": hod.high_margin_flat(r29),
            "high_zener": hod.high_margin(r29, 5.5),
        }
    finally:
        hod.R6 = saved


def passing_pairs() -> list[tuple[float, float, dict[str, float]]]:
    """Pairs (R6, R29) from E96 values with at least MARGIN_MIN at both limits, sorted by R6 then R29."""
    out = []
    for r6 in CANDIDATES:
        if not 40e3 <= r6 <= 200e3:
            continue
        for r29 in CANDIDATES:
            if not 50e3 <= r29 <= 300e3:
                continue
            m = margins(r6, r29)
            if m["low"] >= MARGIN_MIN and m["high"] >= MARGIN_MIN:
                out.append((r6, r29, m))
    return out


def main() -> None:
    print("R6 | R29 | ratio | low at 4.5 V | high (flat 5.4 V) | high (zener model, 5.5 V)")
    for r6, r29 in (
        (100e3, 150e3),
        (100e3, 165e3),
        (100e3, 180e3),
        (47.5e3, 76.8e3),
        (51.1e3, 82.5e3),
    ):
        m = margins(r6, r29)
        print(
            f"{r6 / 1e3:.1f}k | {r29 / 1e3:.1f}k | {r29 / (r6 + r29):.4f} | {m['low'] * 1e3:+.0f} mV"
            f" | {m['high'] * 1e3:+.0f} mV | {m['high_zener'] * 1e3:+.0f} mV"
        )
    pairs = passing_pairs()
    print(f"E96 pairs with at least {MARGIN_MIN * 1e3:.0f} mV on both limits: {len(pairs)}")
    ratios = [r29 / (r6 + r29) for r6, r29, _ in pairs]
    if ratios:
        print(f"ratio window: {min(ratios):.4f} to {max(ratios):.4f}")


if __name__ == "__main__":
    main()
