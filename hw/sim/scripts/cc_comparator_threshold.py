# SPDX-License-Identifier: Apache-2.0
"""Worst-case threshold of a discrete CC comparator (REJECTED in favour of the ADC, see cc_adc_threshold.py; kept as the record).

Idea (docs/verification/reports/first-principles-fee-free-redesign-2026-12-21.md section 3): Rd 5.1 kohm on each CC
line; one open-drain comparator per line against a reference from 3V3 (R_TOP 33 k, R_BOT 8.2 k); both outputs on one net.
Level wanted (HW-021 criterion 1): CC at 0.55 V reads default, CC at 0.75 V reads 1.5 A or more; 0.61 to 0.70 V free.
Inputs: 3V3 +-3 % (ASSUMED, the TLV75733P accuracy is not in the evidence register), resistors 1 %, comparator offset
9 mV max and input bias 250 nA max (LM393DR2G data as recalled, datasheet NOT read here: verify before use).
Run: python3 -I cc_comparator_threshold.py
"""

R_TOP, R_BOT = 33e3, 8.2e3
V3, V3_TOL, R_TOL = 3.3, 0.03, 0.01
VOS, IBIAS = 9e-3, 250e-9
LOW_EDGE, HIGH_EDGE = 0.61, 0.70


def threshold(v3: float, r_top: float, r_bot: float) -> float:
    return v3 * r_bot / (r_top + r_bot)


def band() -> tuple[float, float]:
    """(lowest, highest) CC voltage at which the output switches, over every corner."""
    z = R_TOP * R_BOT / (R_TOP + R_BOT)
    lo = threshold(V3 * (1 - V3_TOL), R_TOP * (1 + R_TOL), R_BOT * (1 - R_TOL)) - VOS - IBIAS * z
    hi = threshold(V3 * (1 + V3_TOL), R_TOP * (1 - R_TOL), R_BOT * (1 + R_TOL)) + VOS + IBIAS * z
    return lo, hi


def margins() -> tuple[float, float]:
    """(lowest threshold - 0.61 V, 0.70 V - highest threshold); a negative value is a failure."""
    lo, hi = band()
    return lo - LOW_EDGE, HIGH_EDGE - hi


if __name__ == "__main__":
    lo, hi = band()
    m1, m2 = margins()
    print(
        f"nominal {threshold(V3, R_TOP, R_BOT):.4f} V; band {lo:.4f} to {hi:.4f} V; margins {m1 * 1e3:+.1f} mV / {m2 * 1e3:+.1f} mV"
    )
