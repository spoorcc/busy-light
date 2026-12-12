# Placement result: revision 8 board, profile `r58r8` (plan 11 S4, record written after S6)

- **Date:** 2026-12-06. **Author:** assistant. **Status:** Draft record for the owner.
- **Asked by:** plan 11 step S4 (HW-018, HW-003, HW-016, HW-017; ADR-0028). Gate of the step: 0 overlap and 21 of 21 rules met.
- **What this is:** the placement of the **stored** board `hw/kicad/spike-gate/board-p1/` (placement seed 86, batch e1 run 2), measured again on the stored file on 2026-12-06 with the host KiCad 10.0.8 and `src/pcb_layout_check.py`. The per-seed batch tables of the S4 runs (penalties 3000, 300, 40; batches c1 to c3 with the old button, d1, e1) were **not kept in the repository**; they are not reproduced here and nothing below is taken from memory of them.
- **Not claimed:** the clean placement is one of several runs, not a recipe. The room per rule and per part that S4 should print was not produced again. No thermal figure for U8 next to the module was computed (RV-021 records 0.17 to 0.43 W; TC-213 stays open).

## 1. Placement figures of the stored file
From `board-p1/busy_light_spike.placement.json` (the placer's own record): profile `r58r8`, seed 86, 160 000 annealing iterations, HPWL 786.0 mm, overlap 0.0 mm2, 21 rules resolved, 36 LEDs and 36 caps, board radius 29.25 mm, movable radius 22.72 mm.

## 2. Rules measured on the file (`pcb_layout_check.py`, not the placer's numbers)
21 of 21 rules measured and met, 0 missed, 0 missing. Copper checks 2 of 2: `strip` (limit 3.0 mm, measured 3.8 mm) and `vias` (limit 2, measured 2).

| Part | Partner | Limit (mm) | Measured (mm) |
|---|---|---|---|
| R_ILIM1 | U7 | 15.0 | 4.00 |
| C1 | U5 | 8.0 | 5.10 |
| R26 | U5 | 10.0 | 7.62 |
| R27 | U5 | 10.0 | 3.16 |
| C33 | U5 | 6.0 | 3.61 |
| C34 | U5 | 8.0 | 5.39 |
| C4 | U7 | 7.0 | 3.16 |
| C32 | U7 | 7.0 | 3.16 |
| U8 | U9 +3V3 | 8.0 | 6.66 |
| C6 | U9 +3V3 | 6.0 | 4.24 |
| C55 | U9 +3V3 | 4.0 | 2.28 |
| C56 | U2 | 4.0 | 2.24 |
| C59 | U10 | 4.0 | 3.16 |
| TP11 | R22 | 6.0 | 1.00 |
| TP12 | R22 | 6.0 | 2.00 |
| TVS1 | J1 VBUS | 6.0 | 5.04 |
| U6 | J1 VBUS | 4.0 | 3.57 |
| R22 | J1 VBUS | 8.0 | 6.32 |
| R22 | U7 | 6.0 | 5.83 |
| TVS3 | J1 /CC1 | 6.0 | 3.05 |
| TVS4 | J1 /CC2 | 6.0 | 5.76 |

The tightest margins on the input path are R22 to U7 (0.17 mm), TVS4 (0.24 mm) and U6 (0.43 mm). The limits are the assistant's judgement values, not Approved numbers (F23 of the compliance matrix). The limits of this table were not changed for the stored board.

## 3. Open
- The S4 batch tables and the room figures are missing (section header). A repeat of S4 would produce them; it was not run.
- U8 thermal estimate: not done.
- Review: no goldfish pass on this record.
