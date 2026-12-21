# SPDX-License-Identifier: Apache-2.0
"""Error budget of reading the CC level with the ESP32-C3 ADC1 instead of a comparator (proposal, analysis only).

Circuit (docs/verification/reports/first-principles-fee-free-redesign-2026-12-21.md section 3): Rd 5.1 k on each CC line;
CC1 to GPIO0 and CC2 to GPIO1 (ADC1_CH0, ADC1_CH1) through R_SER and 100 nF to ground; firmware averages the samples and
compares with one threshold. Level wanted (HW-021 criterion 1): 0.55 V reads default, 0.75 V reads 1.5 A or more;
0.61 to 0.70 V needs no value. Anything above the range of the ADC reads full scale, which is still "1.5 A or more".

Inputs and sources:
  ADC total error after factory calibration: 10 mV in ATTEN0 (0 to 750 mV), ATTEN1 (0 to 1050 mV), ATTEN2 (0 to 1300 mV)
    and 35 mV in ATTEN3 (0 to 2500 mV). Source: ESP32-C3 Series Datasheet v2.5 Table 5-6 (Espressif, 2026-11-11), also v1.5 Table 4-6
    and v1.9, read 2026-12-21. Conditions of Table 4-5: external 100 nF, DC input, 25 degC, Wi-Fi off. The table prints the same number in
    Min and Max; the error is taken as plus and minus. The register's v2.4 file was not available; v2.5 has the same figures.
  GPIO input leakage: not in the evidence register. ASSUMED 1 uA, so R_SER x 1 uA is added.
  Not modelled (no datasheet figure): ADC drift over -40 to 105 degC, noise with Wi-Fi on. Reported as the remaining margin.
Run: python3 -I cc_adc_threshold.py
"""

LOW_EDGE, HIGH_EDGE = 0.61, 0.70
THRESHOLD = (LOW_EDGE + HIGH_EDGE) / 2
ERR = {"ATTEN0": 0.010, "ATTEN1": 0.010, "ATTEN2": 0.010, "ATTEN3": 0.035}
RANGE = {"ATTEN0": 0.750, "ATTEN1": 1.050, "ATTEN2": 1.300, "ATTEN3": 2.500}
I_LEAK = 1e-6  # assumed


def stack(atten: str, r_ser: float) -> float:
    """Total error at the pin (V): ADC total error plus the drop of the assumed leakage in R_SER."""
    return ERR[atten] + I_LEAK * r_ser


def margins(atten: str, r_ser: float) -> tuple[float, float]:
    """(margin to the 0.61 V edge, margin to the 0.70 V edge) for a firmware threshold at THRESHOLD, in V."""
    e = stack(atten, r_ser)
    return (THRESHOLD - e) - LOW_EDGE, HIGH_EDGE - (THRESHOLD + e)


if __name__ == "__main__":
    for a in ("ATTEN1", "ATTEN3"):
        m1, m2 = margins(a, 2.2e3)
        print(
            f"{a} range {RANGE[a] * 1e3:.0f} mV, R_SER 2.2 k: error {stack(a, 2.2e3) * 1e3:.1f} mV, "
            f"margins {m1 * 1e3:+.1f} / {m2 * 1e3:+.1f} mV, threshold {THRESHOLD:.4f} V"
        )
