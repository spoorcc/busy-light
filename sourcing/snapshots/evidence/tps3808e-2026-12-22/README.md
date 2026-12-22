# TI TPS3808E datasheet (non-automotive), read 2026-12-22

- **Part:** TPS3808EG01DBVR (LCSC C33144197, title "TPS3808EG01DBVR", TI). The proposed U5 replacement in ADR-0025.
- **Source:** `https://www.ti.com/lit/ds/symlink/tps3808e.pdf`, 28 pages, document SNVSCE0B, revised January 2024. sha256 in `SHA256SUMS`.
- **Absolute maximum (section 6.1):** VDD, VCT, VRESET, VMR, VSENSE -0.3 to 6.5 V. IRESET +-5 mA.
- **Recommended (section 6.3):** VDD 1.7 to 6 V. VSENSE, VMR, VRESET 0 to 6 V.
- **Confirms:** the ADR-0025 and second-sources report figures for the E part (6.5 V absolute, 6 V recommended).
- **Related:** the automotive `tps3808e-q1.pdf` (SBVS430C, revised August 2025) gives the same absolute 6.5 V and recommended 6 V; it lists TPS3808EG01 and the Q1 variant, not the non-Q1 DBVR.
- **Board part (TPS3808G01):** the family datasheet SBVS050N (revised August 2026, `tps3808.pdf`, sha256 b25476cf…) gives VDD absolute maximum 7 V and recommended 6.5 V. Read on 2026-12-22; not saved here.
