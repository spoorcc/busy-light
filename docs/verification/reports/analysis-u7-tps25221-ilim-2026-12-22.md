# Analysis: TPS25221 as a second source for U7 (TPS2553DBVR), base limit at R_ILIM1

Status: Draft. Desk calculation from the TI datasheet. Nothing was measured, simulated or built. Nothing here is Approved or Accepted. No record, schematic, ADR or requirement is changed.
Traces: HW-020 (U7 bracket 1.45 A to 1.72 A), HW-010, ADR-0016, ADR-0010. Extends `analysis-ilim-steps.md` (TPS2553 model) and `docs/journal/2026-12-18-datasheet-check-u7-u8.md` (first TPS25221 comparison).
Script: `hw/sim/scripts/tps25221_ilim.py` (run with `python3 -I hw/sim/scripts/tps25221_ilim.py`). Unit tests: `hw/sim/scripts/test_tps25221_ilim.py`, 10 passed on 2026-12-22.
Source: TI SLVSDT3D (January 2018, revised December 2019), sha256 b66c85ce…, saved in `sourcing/snapshots/evidence/tps25221-2026-12-22/`. Pages: RILIM range p. 4; current-limit table p. 5; equation (1) p. 13; Figure 24 p. 14.

## 1. Question

Can TPS25221DBVR replace TPS2553DBVR (U7) at the base current limit, keeping the HW-020 bracket of 1.45 A to 1.72 A?

## 2. Result in short

1. **No plain swap.** At the design resistor (R_ILIM1 = 16.2 kOhm) the TPS25221 limit is about 3.4 A (window 3.18 A to 3.56 A). That is above the 2 A continuous rating of the switch, and 16.2 kOhm is below the 20 kOhm minimum of the datasheet's recommended RILIM range.
2. **A swap needs a different resistor.** With the repo's resistor tolerance (0.65 %), the bracket is met only for R_ILIM about 34.25 kOhm to 34.64 kOhm. Both E96 neighbours fail: 34.0 kOhm (high side 11.9 mA over) and 34.8 kOhm (low side 6.6 mA under). A value of 34.4 kOhm, which is not in E96, fits with margins of 10.7 mA (low) and 7.6 mA (high).
3. **The high side at 34 kOhm is not established.** The TI equation matches the datasheet table at 20 and 30 kOhm. At 80 kOhm, however, the table's −40 °C to 125 °C maximum (790 mA) is 5.3 % above the equation (750 mA) and close to the 25 °C maximum (755 mA). If the 80 kOhm ratio applied at 34.4 kOhm, the high limit would be about 1.80 A, outside the bracket. Figure 24 cannot settle a 7 mA margin: its resolution is about 40 mA, and its legend looks inverted (section 6).
4. **Reference: TPS2553 at 16.2 kOhm** (power_budget model, anchored): 1478 mA to 1687 mA, inside the bracket with margins of 28 mA (low) and 33 mA (high).
5. **Spread, with resistor tolerance (0.65 %).** At 34.4 kOhm the TPS25221 limit spreads by a factor 1.172 (highest/lowest). The bracket spans a factor 1.186, so 1.2 % room remains. The TPS2553 model at 16.2 kOhm spreads by 1.141, leaving 3.9 %. Without resistor tolerance (device spread only) the factors are 1.157 for TPS25221 and 1.127 for TPS2553.

**Recommendation:** keep TPS2553 for U7. Do not record TPS25221 as a verified drop-in. The owner decides whether a second source for U7 is worth the work in section 6. Until then, U7 stays single source, as J1 and U9 were accepted on 2026-12-21.

## 3. Method

- TI equation (1), datasheet section 9.5.1 (current in mA, R in kOhm):
  - IOS min = 56850 / R^1.033
  - IOS nom = 55960 / R^1.004
  - IOS max = 52640 / R^0.97
  - Valid range 20 kOhm to 210 kOhm (equation (1)).
- Resistor worst case: `ilim_steps.tol_eff` with the power_budget AT class (0.1 % tolerance, 50 ppm/K, soldering 0.05 %, life 0.1 %) over −40 °C to 105 °C. Result 0.65 %. The lowest limit is taken at R × 1.0065, the highest at R × 0.9935.
- The TI equations already include temperature and process of the IC (TI, section 9.5.1: Figure 24 includes these). They do not include resistor tolerance, which is applied here.
- Bracket: `power_budget.BRACKET_MA` = (1450, 1720) mA (HW-020).

## 4. Equation (1) against the datasheet table (section 7.6, page 5)

| R (kOhm) | Equation max | Table max, −40 to 125 °C (25 °C) | Equation min | Table min, −40 to 125 °C | Equation nom | Table typ, 25 °C |
|---|---|---|---|---|---|---|
| 20 | 2879.5 | 2880 (2850) | 2574.9 | 2560 | 2764.7 | 2720 |
| 30 | 1943.2 | 1945 (1930) | 1693.8 | 1700 | 1840.1 | 1820 |
| 80 | 750.4 | 790 (755) | 614.9 | 610 | 687.3 | 690 |

Observations:
- The equation minimum is within 0.8 % of the table minimum at all three points.
- The equation maximum matches the temperature-range maximum at 20 and 30 kOhm, but at 80 kOhm it is 750 mA, 5.0 % below the temperature-range maximum of 790 mA (the 790 mA figure is 5.3 % above the equation). At 80 kOhm the equation does not bound the temperature-range maximum. Between 30 and 80 kOhm the table gives no point, so the high limit at 34 kOhm depends on which behaviour applies there.
- At 210 kOhm the equation maximum (about 295 mA) is below the table's 25 °C maximum (330 mA). The equation is not used above 80 kOhm.

## 5. Window and margins

Window in mA at the worst-case resistor tolerance (script output):

| R (kOhm) | Low limit | High limit | Margin low | Margin high | Fits 1450 to 1720 |
|---|---|---|---|---|---|
| 16.2 (TPS25221, plain swap) | 3180 | 3555 | −1730 | −1835 | no |
| 33.2 | 1515.3 | 1772.4 | 65.3 | −52.4 | no |
| 34.0 (E96) | 1478.4 | 1731.9 | 28.4 | −11.9 | no |
| 34.4 (not E96) | 1460.7 | 1712.4 | 10.7 | 7.6 | yes |
| 34.8 (E96) | 1443.4 | 1693.3 | −6.6 | 26.7 | no |

- Resistor window that fits: **34.25 kOhm to 34.64 kOhm** (0.01 kOhm steps).
- Pessimistic high-side check at 34.4 kOhm: 1712.4 mA × 1.053 (the 80 kOhm table ratio) = 1802.6 mA, outside the bracket. This is a bound from a different resistance, not a datasheet value at 34 kOhm.
- TPS2553 reference at 16.2 kOhm: 1478 mA to 1687 mA (power_budget model), margins 28 mA and 33 mA.

## 6. Figure 24 and the owner's options

Figure 24 (page 14) plots three curves against R_ILIM from 20 to 235 kOhm.

- Visual reading at 300 dpi: 1 pixel ≈ 4 mA. The reading accuracy is about ±40 mA, so the figure cannot settle the 7 mA margin at 34 kOhm. At 34 kOhm the grey curve reads about 1.7 A to 1.8 A.
- **Legend:** black is labelled IOS(max), grey IOS(min). The curves show black as the lowest and grey as the highest. At 20 kOhm the table maximum (2880 mA) matches the grey curve. The legend appears inverted. Not resolved; ask TI.

Options for the owner:
- **A. Keep TPS2553 (recommended).** The design meets HW-020 in the model. No change.
- **B. Pursue TPS25221.** Needs, in order: (1) TI to confirm the Figure 24 legend and the 34 kOhm high limit over temperature; (2) a bench measurement of the limit at 34.4 kOhm over temperature; (3) a non-E96 0.1 % resistor value in the window (34.25 kOhm to 34.64 kOhm) with its own AVL record (rule 15); (4) the stepped limits (section 7) redone; (5) an ADR-0016 amendment for the part change (rule 2).
- **C. Accept single source for U7** (as J1 and U9 on 2026-12-21).

## 7. Not done

- **Stepped limits (ADR-0010 steps 1 to 3)** are not computed for TPS25221. They depend on the branch resistors R_ILIM2 and R_ILIM3 and on the Q2/Q3 switch model. A swap changes all of them.
- **Rds(on), thermal and fault behaviour** of TPS25221 against the design (its thermal model, `hw/sim/scripts/u7_thermal.py`, is for TPS2553). The datasheet comparison table gives no latch-off for TPS25221 (constant current, no latch), so the fault response differs from TPS2553, as recorded on 2026-12-18.
- **Evidence status.** `hw/evidence/parts/tps25221.yaml` is a candidate file with unverified claims. It holds the 20 kOhm and 210 kOhm table rows and the nominal equation, but not the 30 kOhm or 80 kOhm rows used here. Its pin 1 and pin 5 type entries are marked disputed. This report does not change that file's status.
- **Stock, JLCPCB class and price** of TPS25221DBVR: not read on 2026-12-22.
- **Bench and SPICE:** none run.

## 8. Notes for the reviewer

- The equation and the table disagree by up to 5 % at 80 kOhm. The equation agrees with the table at 20 and 30 kOhm. At 34 kOhm it is not verified against the table, so the high limit there needs a figure value or a bench measurement.
- The bracket is tight for this part: the window is 0.4 kOhm wide, and with resistor tolerance the spread of 1.172 leaves 1.2 % room against the bracket's 1.186 (TPS2553 model: 3.9 %).
