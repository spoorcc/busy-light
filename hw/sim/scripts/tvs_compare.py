# SPDX-License-Identifier: Apache-2.0
"""Datasheet comparison of the TVS options for TVS1 (VBUS_IC) under the surge model of surge_supply_pin.py (ADR-0021).

Model (the repo's, `surge_supply_pin.py`): a source of peak V_S behind 0.1 ohm drives the TVS; the TVS clamp
is a straight line through its datasheet points (voltage at a current, 8/20 us). The steady state is the crossing of
the line with the load line I = (V_S - V) / 0.1 ohm. Where a datasheet gives one point only, the clamp is taken as
that voltage for every current up to that point (an upper bound, because a clamp rises with current).
Shapes of surge_supply_pin.py: S1 8/20 us peak 15 V, S2 ring 10 V.
Analysis from datasheet tables, not a measurement. Datasheets (LCSC, read 2026-12-20): see
docs/verification/reports/analysis-order-cost-swaps-2026-12-20.md.
Run: python3 -I tvs_compare.py
"""

R_SOURCE = 0.1
S1_PEAK, S2_PEAK = 15.0, 10.0

# name: (list of (current A, max clamp V) points, rated peak pulse current A, rated peak pulse power W)
TVS1 = {
    "PESD5V0S1BA (stored, C19224)": ([(1.0, 10.0), (12.0, 14.0)], 12.0, 130.0),
    "H5VHD3BC (C20615804)": ([(20.0, 14.0), (25.0, 16.0)], 25.0, 400.0),
    "H5VLD3B (C20615805)": ([(1.0, 8.0), (8.0, 12.0)], 8.0, 95.0),
    "H5VSD3B (C20615806)": ([(1.0, 10.5), (25.0, 20.0)], 25.0, 500.0),
}
TVS2 = {
    "PESD3V3L1BA (stored, C51450)": ([(1.0, 8.0), (18.0, 26.0)], 18.0, 500.0),
    "H3V3SD3B (C20615802)": ([(1.0, 9.5), (20.0, 19.0)], 20.0, 380.0),
    "H3V3HD3B (C20617915)": ([(1.0, 10.0), (25.0, 17.0)], 25.0, 375.0),
    "H3V3HD3U (C20615801, unidirectional)": ([(1.0, 8.0), (20.0, 14.0)], 20.0, 300.0),
}


def clamp(points: list[tuple[float, float]], i: float) -> float:
    """Clamp voltage (V) at current i (A): a straight line through the first and the last point; flat at the first
    voltage below the first current (an upper bound). A single point is an upper bound at every current."""
    pts = sorted(points)
    if len(pts) == 1 or i <= pts[0][0]:
        return pts[0][1]
    (i0, v0), (i1, v1) = pts[0], pts[-1]
    return v0 + (v1 - v0) * (i - i0) / (i1 - i0)


def operating_point(points: list[tuple[float, float]], v_source: float) -> tuple[float, float]:
    """(current A, clamp V) where the load line (v_source - V) / R_SOURCE meets the clamp line."""
    lo, hi = 0.0, v_source / R_SOURCE
    for _ in range(80):
        mid = (lo + hi) / 2
        if clamp(points, mid) + R_SOURCE * mid > v_source:
            hi = mid
        else:
            lo = mid
    return hi, min(clamp(points, hi), v_source)


def main() -> None:
    for title, group in (("TVS1 on VBUS_IC", TVS1), ("TVS2 on the button pin", TVS2)):
        print(title)
        for name, (pts, ipp, ppp) in group.items():
            i1, v1 = operating_point(pts, S1_PEAK)
            i2, v2 = operating_point(pts, S2_PEAK)
            print(
                f"  {name}: S1 {i1:.1f} A ({i1 / ipp * 100:.0f} % of {ipp:.0f} A) clamp {v1:.1f} V, {i1 * v1:.0f} W"
                f" of {ppp:.0f} W; S2 {i2:.1f} A peak {v2:.1f} V"
            )


if __name__ == "__main__":
    main()
