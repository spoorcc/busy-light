# Review Record RV-044

- **Subject:** [plan 34, input protection circuit](../plans/34-input-protection-circuit.md), Draft
- **Type:** Design
- **Date:** 2026-12-24  **Reviewer(s):** seven fresh AI reviewers without knowledge of the discussion (goldfish protocol, `docs/process/planning-egm.md`)  **Independent?** no person reviewed it; the reviewers did not see the discussion, and they saw only the plan and the repository

The reviewers ran no KiCad and no bench test. The first four read the first draft. The others read the rewritten draft.

## Findings
**Pass 1, comprehension.** The reviewer explained the intent, the circuit and the scope correctly. Eleven questions led to changes: the formulas of the cut-off, the meaning of `/FAULT_N`, R21 behind the switch, and two criteria of HW-020 that do not fit the switch.

**Pass 2, critical reviews.** S = safety and electrical, T = tests and requirements, I = integration and manufacture. Findings about the same point stand together. "Checked" means that the author repeated or read the point.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| T1, S14 | Critical | The rail passes 6.0 V at light load and with slower reaction | Checked: 6.06 V with 15 uF, 6.51 V with the real 7 uF. More rail capacitance, wide sweep in Phase A. The earlier report has a correction | Open until A1 |
| S1 | Critical | R34 open is a hidden fault with a cut-off above 6.0 V | Checked: 6.36 V. Section 4.6 corrected, production test added | Closed in the plan |
| S2, T8 | Critical | R30 becomes a lasting heater when C2 is shorted; the fault list is not complete | Two capacitors in series; new fault table | Open until A3 |
| S3 | High | Resistors drift more than the plan says | Checked: `analysis-ilim-drift.md`. Class with 0.40 % | Open until A3 |
| S4 | High | The slew limits of the switch input are missing | Checked in the datasheet. Constraint C3. The limit for the falling input is not met at a hard short | **Open**: maker documents and bench |
| S5 | High | A falling load can trip the cut-off at a legal 5.5 V | Checked: trips with 8 uF; with 40 uF only 7 mV left | Open until A1 |
| S6 | High | The lowest current limit is below 1.42 A | Checked: 1.385 A with 2.10 kohm. New value 2.05 kohm | Open until A2 and G1 |
| S7, S8 | High | Reset and short circuit of the switch are described wrongly | Section 4.6 corrected | Closed in the plan |
| S9, T11 | High | R34 adds to the reverse current; the limit comes from a typical value | O3 proposes [20] uA as an engineering value | Open until G1 |
| S10 | Medium | The supply of U1 is lower than written | 4.52 V to 4.57 V in 4.5, calculation in A2 | Open until A2 |
| S11, T7 | High | Switching on and off again has no test | Section 4.3, new rows in the test plan, O7 | Open until G1 |
| S12 | Medium | The clamp conducts only from about 27.6 V | Section 4.2 says so; A1 uses the model of each maker | Open until A1 |
| S13, I12 | Medium | Start times are only typical | Range 0.3 V/ms to 1.6 V/ms. Trial: the unit starts at both ends | Open until A1 |
| S15, T13 | Medium | 1 ohm 1 % is above the "at most 1 ohm" of HW-015; diode and 50 pF rule missing | O5. The diode and the rule go into the short-circuit study of A1 and into B2 | Open |
| T2 | Critical | The LEDs have a maximum of 5.3 V | The owner accepted this on 2026-11-29 (RISK-056). C6 states it, with a test at 5.6 V | Closed in the plan |
| T3 | Critical | The tracks are too narrow for HW-031 | Checked: 0.70 mm is necessary. B2 asks for 0.75 mm | Open until Phase B |
| T4, T5, I14 | High | HW-021 and SW-009 change more than the plan says | O4 names the criteria. The exact texts follow with the results | Open until G1 |
| T6 | High | The evidence for the decision is not in the repository | Two phases. The owner decides about the circuit only after Phase A | Closed in the plan |
| T9, T10 | High | Wait time and TC-219 do not fit a breaker | A2, O3, test plan | Open until G1 |
| T12 | Medium | HW-014 has no new basis | O5 | Open until G1 |
| T14 | Medium | TP15 is not in the net table | Added; reason given for the other nets | Closed in the plan |
| T15 | Medium | Files are missing in the plan | B5 uses a search and a mark for each file | Closed in the plan |
| I1, I2, I6, I11 | Critical | The hand flow keeps old footprints, old tracks, old pins and old order numbers | Checked in the code. B2 and B3 | Closed in the plan |
| I3, I4 | Critical | Locked files, one waiver and two rules need the owner | Checked for `lumnal.json` and DEV-011. O8 | Open until G1 |
| I5 | High | The checks stay red until the board is stored | B6: merge only after the store | Closed in the plan |
| I7, I8, I9 | High | Pads 5 and 6, the place of TVS1 and the space are not proven | Trial in A4, before the schematic | Open until A4 |
| I10 | High | The order check holds the old resistor | Checked. B2 | Closed in the plan |
| I13 | Medium | Plan 30 changes the same files | O9; the author also found plans 31 to 33 on another branch, section 5 | Open until G1 |
| I15 | Medium | Some parts have no order number, and KiCad is missing here | A3, A4 | Open until Phase A |

No finding was rejected.

**Pass 3, readiness of Phase A.** Three fresh reviewers, one after the other.

| Run | Verdict | Main reasons | Resolution |
|---|---|---|---|
| 1 | NO-GO | Pass values contradicted the sweep; work without a step; no footprint for U7; functions not described; HW-016 missing | Section 5 rewritten, O6 added |
| 2 | NO-GO | No distances for the space trial; no start and end point for the copper test; no inputs for the supply of U1 and the wait time | Tables and inputs added; the change in 1 us is now a question for the owner |
| 3 | **GO** | No blocker. Seven improvements | All added after the verdict; not reviewed again |

Run 1 also found that other branches use the same record numbers. This record therefore has the number RV-044. The author then found plans 31 to 33 and a newer stored board on `claude/quirky-babbage-moz57s`.

## Outcome
Phase A: ready for the decision of the owner. Phase B: **not** ready; it gets its own review at gate G1.

Still open: the numbers in section 4.4 of the plan come from trial scripts outside the repository. They are not evidence.
