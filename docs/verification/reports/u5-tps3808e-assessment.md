# U5 stock fallback: assessment of the TPS3808EG01DBVR, 2026-12-07

- **Date:** 2026-12-07. **Author:** assistant. **Status:** Draft result for the owner. No board, schematic or BOM file changed.
- **Asked by:** hand-off `docs/journal/2026-12-07-handoff-legibility-readme.md`, next item 1 (U5 route). Traces to HW-021 (Approved, criterion 3: hold-off [200] to [600] ms) and ADR-0025 (Accepted, option B).
- **Correction (same day):** the first version used the 931 k divider of ADR-0025 option B for the release threshold; the board has 910 k (amendment of 2026-11-24). Fixed in section 2 with the threshold model, and the power-on-reset row added.
- **Method:** `scripts/sourcing_check.py --boards 2` on a four-line BOM of candidates (network, 2026-12-07); the TI datasheet SNVSCE0B read with `pdftotext` and stored as claims in `hw/evidence/parts/tps3808e.yaml` (`check_part_evidence.py`: 0 findings for that file; the claims are AI-extracted and `unverified` until a second reader checks them); two analysis functions with tests: `sim/holdoff_cap.py` (`tps3808e_window`) and `sim/vdd_u1_clamp.py`.
- **Not claimed:** no stock number is a reservation. The delay spread at 68 nF is an assumption. The DZ1 part on the board (BZT52C5V1S) has no read datasheet. The TVS1 clamp level is not measured (ADR-0021).

## 1. Stock on 2026-12-07 (2 boards)

| Part | LCSC | JLCPCB stock | LCSC stock | USD each | State |
|---|---|---|---|---|---|
| TPS3808G01DBVR (on the board) | C19653 | 0 | 0 | 1.78 | blocker |
| TPS3808G01QDBVRQ1 (Q1 variant) | C130062 | 0 | 0 | 3.30 | blocker |
| **TPS3808EG01DBVR** | C33144197 | **209** | **209** | 1.64 | ok (extended) |

The Q1 variant is now also out of stock. Its open question (does the longer delay still matter after HW-010 was superseded?) has an answer anyway: **yes**. HW-021 criterion 3 keeps the [200] to [600] ms window, so the 2026-11-29 reason against the Q1 holds.

## 2. TPS3808EG01 against the TPS3808G01 (ADR-0025 option B)

| Item | TPS3808G01 (SBVS050N) | TPS3808EG01 (SNVSCE0B) | Effect on U5 |
|---|---|---|---|
| Package and pins | SOT-23-6 DBV: 1 RESET, 2 GND, 3 MR, 4 CT, 5 SENSE, 6 VDD | the same | same footprint, no re-route |
| RESET output | open-drain | open-drain, pull-up 10 k to 1 M | R6 (100 k) is in range |
| SENSE threshold | 0.405 V, +-2 % | 0.405 V, +-2 % (conservative reading; see note 1) | divider 910 k / 100 k (as built, ADR-0025 amendment of 2026-11-24) unchanged: falling 3.915 to 4.271 V |
| Hysteresis (max) | 3 % | 2.5 % | release maximum 4.378 V instead of 4.399 V (`sim/supervisor_options.py`; lower is better for M4) |
| SENSE current | +-25 nA | +-25 nA | unchanged |
| RESET leakage | 300 nA | 300 nA | HOLD_OK high level unchanged |
| Power-on reset | VPOR 0.8 V at 15 uA, VOL 0.2 V | VPOR 1 V at 15 uA, VOL 0.25 V | smallest R6 for a valid low 50 kohm instead of 40 kohm; R6 is 100 kohm |
| Delay equation | CT (nF) / 175 + 0.5 ms | the same | the 68 nF C0G stays |
| Toleranced delay row | 180 nF: 0.62 / 1.03 / 1.44 s | 130 pF: 0.75 / 1.25 / 1.75 ms (+-40 %) | see section 3 |
| **Absolute maximum, all pins** | **7 V** | **6.5 V** | see section 4 |
| Recommended VDD | 1.7 to 6.5 V | 1.7 to 6 V | see section 4 |

Note 1: the datasheet row labelled "Fixed threshold TPS3808EG01" gives +-2 %; an unlabelled second row gives +-1.5 %. The +-2 % reading is used.

## 3. Hold-off with the same 68 nF (HW-021 criterion 3)
`tps3808e_window(68, 0.05)`: **221.1 to 573.5 ms** (C0G 5 % plus 0.3 % temperature), inside [200] to [600] ms. The G01 value is 221.8 to 572.7 ms. 56 nF is too short and 82 nF too long (tested). The assumption is the same kind as for the G01: the ratios of the only toleranced row (130 pF) also hold at 68 nF. The datasheet gives only a typical value at 150 nF (0.83 s; the equation gives 0.858 s).

## 4. VDD_U1 at the hot-plug clamp (the one real difference)
VDD and the R6 pull-up of U5 sit on VDD_U1 (VBUS_IC behind R_SU1 470 ohm and the 5.1 V zener DZ1). `vdd_u1_clamp.py` with the BZX84-C5V1 rows (5.4 V and 60 ohm at 5 mA, the only zener with read evidence):

| VBUS_IC (TVS1 clamp) | VDD_U1 | Margin to 7 V (G01) | Margin to 6.5 V (E) | Against 6 V recommended (E) |
|---|---|---|---|---|
| 8 V | 5.43 V | 1.57 V | 1.07 V | 0.57 V below |
| 11 V | 5.77 V | 1.23 V | 0.73 V | 0.23 V below |
| 14 V | 6.11 V | 0.89 V | **0.39 V** | **0.11 V above** |

At the top of the ADR-0021 clamp range the TPS3808E stays below its absolute maximum, with half the margin of the G01, and is briefly above its recommended VDD row. The estimate neglects the load current (the safe direction) and uses a zener that is not the stored DZ1 (BZT52C5V1S, rdif not read).

## 5. Conclusion and open items
- The TPS3808EG01DBVR is a **pin- and value-compatible substitute** for U5 by the datasheet: same footprint, divider, CT and pull-up. The only change on the board files would be the BOM line (MPN, LCSC number) and `src/sourcing.py`.
- The margin at the hot-plug clamp is smaller (0.39 V instead of 0.89 V at 14 V). The bring-up measurement of the TVS1 clamp (ADR-0021) and the VDD_U1 peak decide whether it holds.
- Open before use: owner decision (an amendment of ADR-0025); a second reader for the `tps3808e.yaml` claims; the BZT52C5V1S rdif; stock on the order day.
