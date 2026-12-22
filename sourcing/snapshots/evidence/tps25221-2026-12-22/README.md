# TI TPS25221 datasheet SLVSDT3D (January 2018, revised December 2019), read 2026-12-22

- **Part:** TPS25221DBVR, 2 A current-limited switch, SOT-23-6, candidate second source for U7 (TPS2553DBVR).
- **Source:** `https://www.ti.com/lit/ds/symlink/tps25221.pdf`, 36 pages. sha256 in `SHA256SUMS`, same as `hw/evidence/parts/tps25221.yaml`.
- **Pages used:** RILIM range 20 to 210 kOhm (section 7.3, p. 4); current-limit table with 20, 30 and 80 kOhm rows (section 7.6, p. 5); equation (1) (section 9.5.1, p. 13); Figure 24, current-limit threshold against RILIM (p. 14).
- **Figure 24 legend:** the legend labels the black curve IOS(max) and the grey curve IOS(min). At 20 kOhm the black curve is the lowest (about 2500 mA) and the grey the highest (about 2800 mA), and the table maximum (2880 mA) matches the grey curve. The legend appears inverted. Not resolved; ask TI.
- **Analysis:** `docs/verification/reports/analysis-u7-tps25221-ilim-2026-12-22.md`.
