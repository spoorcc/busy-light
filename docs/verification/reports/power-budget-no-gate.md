# Analysis: power budgets of the no-gate design (plan 13 S1; HW-020, HW-014, HW-015, SW-011, SYS-020)

- **Date:** 2026-12-05. **Author:** assistant. **Status:** Draft analysis. Nothing measured, nothing Approved changed, no requirement status set. The values in `docs/verification/power-budgets.json` are **Proposed**: the owner approves them (they are the bracketed values of SW-011), or changes them.
- **Dated note (2026-12-05):** the owner approved the table as stored, accepted the U7 excursion (12-OB-4) and chose to widen the VBUS and VBUS_IC tracks in the plan 11 or 14 redraft (D0 to D4 of section 1; `docs/journal/2026-12-05-owner-approval-s1.md`). The SHA-256 values in that note are of the committed text at `9e47057`; this note and the `status` line of the JSON came after.
- **Scripts and tests (all run in this session, `python3 -m pytest hw/sim/scripts`: 120 passed):** `hw/sim/scripts/power_budget.py` (35 tests), `u7_thermal.py` (11), `ampacity.py` (12), `bulk_cap_bounds.py` (changed, 12), `dc_bias_caps.py` (changed). Table: `python3 hw/sim/scripts/power_budget.py --write`; a test fails if the stored JSON differs from the model.
- **Source labels:** DS datasheet figure in `hw/evidence/parts`; F17 and F18 compliance-matrix findings (datasheet copy with a different SHA-256, unverified); PLAN plan 13 or annex; ASSUME stated parameter that no source supports. Section 9 lists what was not run.

## 1. For the owner (decisions and approvals)
| # | Item | Proposal and reason |
|---|------|---------------------|
| D0 | Approve the budget table | LED budgets DEFAULT 46 400, HIGH_LOCKED 396 400, HIGH 896 400 uA. They are total limit (500, 850, 1350 mA) minus the non-LED load of 453 600 uA, so they do not depend on D1 and D2. HIGH_LOCKED is an assumed level (no thermal result at any level above DEFAULT) |
| D1 | Dark current per LED in the model | The datasheet gives at most 1 uA for an LED with no signal and all channels off, and nothing for a lit ring (section 3). The table holds **1 mA with the margin (1200 uA)**, the ADR-0004 value. Effect: on a default source the status palette is at the tripwire (amber all dark, red, green and blue at 1 of 255); on HIGH_LOCKED and HIGH nothing changes much. The alternative is the 1 uA row: the default ring then shows a solid colour at about 9 % of full. The dark current of all 36 LEDs at 1 mA is 48 % of the 75.6 mA margin of the non-LED load, and the whole margin is used at 2.1 mA per LED, so a low value is not unsafe on paper, only unproven. **Recommendation: keep 1 mA until the TC-219 dark-current row replaces it** (one inline-meter reading on the first board). The firmware tests of S2 do not depend on the value |
| D2 | Spread margin 20 % on channel and dark current, hue limit 5 degrees, HIGH_LOCKED at 850 mA total | All three are ASSUME. The datasheet has no spread or temperature figure for the channel current |
| D3 | U7 at the bracket maximum is above its shutdown rule at 70 degC ambient (section 5) | Open item 12-OB-4: accept the excursion for the fault case, or return to option F. At the bracket maximum the 10 K rule holds up to 52 degC ambient (55 degC at 1687 mA); at the bracket minimum up to 71 degC; at the firmware maximum of 1.35 A up to 80 degC |
| D4 | Tracks of VBUS and VBUS_IC at 1.72 A (section 6) | The 0.6 mm main path is 0.035 mm under the IPC-2221 width for a 10 K rise (11.0 K at 1.72 A). The plan says a failure is a copper change in plan 11 or plan 14, so this report does not relax the criterion and does not change `pcb_rules.NET_WIDTH` |

## 2. Budgets (`power_budget.py`)
Non-LED load: (350 mA Wi-Fi transmit peak, DS, plus 28 mA CPU, DS) x 1.2 = **453.6 mA** (PLAN A8; reproduced by `non_led_load_ua()`). The other 3V3 loads (5 mA assumed, 25 uA regulator ground current) are 6.6 % of the 75.6 mA margin and are not added. The linear regulator passes the 3.3 V current to the 5 V side.

| Level | Total limit | LED budget | Basis |
|-------|-------------|------------|-------|
| DEFAULT | 500 mA | 46 400 uA | SYS-020 default |
| HIGH_LOCKED | 850 mA | 396 400 uA | ASSUME: lower bound of the old step-2 bracket, until TC-213 |
| HIGH | 1350 mA | 896 400 uA | 1.5 A advertised minus 10 % |

U7 minimum limit 1478 mA is 128.4 mA (9.5 %) above the HIGH total limit. Plan 07's transmit-duty lever (not a requirement, not implemented): 50 % duty gives a DEFAULT LED budget of 256.4 mA, 25 % gives 361.4 mA, 10 % gives 424.4 mA.

## 3. Limiter model and the dark-current tripwire
Rules (integer, as the S2 module will follow them): one scale factor in 1/256 steps for all channels, `out = floor(value x scale / 256)`, the estimate of the **sent** frame at most the available budget (budget minus the dark current of 36 LEDs, both with the margin), the largest scale that fits, no rounding of the estimate. Margin 20 %: channel current 14 400 uA, dark current 1200 uA per LED at the D1 basis. Solid frames of 36 LEDs; "scale, max" is the scale in 1/256 and the highest sent channel value of 255.

| Dark current per LED (before margin) | Level | White | Red, green, blue | Amber 255/160/0 (hue error) |
|---|---|---|---|---|
| 1 uA (datasheet row) | DEFAULT | 8, 7 | 23, 22 | 14, 13 (0.7 deg) |
| | HIGH_LOCKED | 65, 64 | 195, 194 | 120, 119 (0.2 deg) |
| | HIGH | 147, 146 | 256 (not limited), 255 | 256, 255 |
| 500 uA | DEFAULT | 5, 4 | 13, 12 | 8, 7 (**5.2 deg, over the limit**) |
| | HIGH_LOCKED | 62, 61 | 185, 184 | 114, 113 |
| | HIGH | 144, 143 | not limited | not limited |
| 1000 uA (D1 basis) | DEFAULT | 1, 0 (**dark**) | 2, 1 | 1, 0 (**dark**) |
| | HIGH_LOCKED | 58, 57 | 174, 173 | 107, 106 |
| | HIGH | 140, 139 | not limited | not limited |

**Tripwire** (first dark current per LED at which a palette colour is all dark or has a hue error above 5 degrees; a scan, because the hue error is not monotone):

| Spread margin | DEFAULT amber | DEFAULT red, green, blue | HIGH_LOCKED, HIGH |
|---|---|---|---|
| 0 | 678 uA | 1242 uA | none up to 1500 uA |
| 10 % | 560 uA | 1125 uA | none |
| **20 %** | **462 uA** | **1027 uA** | none |
| 30 % | 380 uA | 944 uA | none |

**Verdict.** The datasheet figure (1 uA) is 462 times below the first tripwire, but it is for an LED with no data, so it says nothing about a lit ring (`WS2812B-2020-V6.i_quiescent`). The tripwire cannot be closed before a board exists: **TC-219 decides**. If the lit-ring value is above about 460 uA per LED (amber) or 1.0 mA per LED (the primaries), the default-source ring loses amber or goes dark, and the question returns to the owner; the transmit-duty lever above is the way to a brighter default ring. HIGH_LOCKED and HIGH never reach the tripwire in the range tested.

## 4. U7 limit bracket (HW-020 criterion 1)
`ilim_steps.limits(..., anchored=True)` with `tol_eff` over -40 to 105 degC, R_ILIM1 16.2 kohm; bracket [1450, 1720] mA (owner answer Q12, W).

| Resistor class | Limit | Margin to 1450 / 1720 mA | tol_eff |
|---|---|---|---|
| **AT or MCT, 0.1 %, 50 ppm/K, 0.15 % drift (design basis)** | **1478 to 1687 mA** | **28.4 / 33.2 mA** | 0.65 % |
| 0.1 %, 50 ppm/K, no drift | 1481 to 1684 mA | 30.7 / 35.6 mA | 0.50 % |
| 1 %, 100 ppm/K | 1461 to 1705 mA | 11.4 / 14.6 mA | 1.80 % |
| Yageo RT, 0.1 %, 50 ppm/K, 1.0 % drift | 1466 to 1700.5 mA (the annex quotes 1701) | 15.8 / 19.5 mA | 1.50 % |

All four are inside the bracket, so S1 is not stopped. The figures equal the annex A.4 (1) figures. Shift of the maximum limit per microampere of leakage into the ILIM node: 25.5 mA (V_ILIM 1.0 V is ASSUME in `ilim_steps.py`); 0.35 uA gives 8.9 mA. **Resistor band** for the design basis (HW-020 criterion 2, post-reflow measurement): **15.868 to 16.511 kohm** (`resistor_band_k`).

## 5. U7 thermal (HW-020 criteria 5 and 6; `u7_thermal.py`)
Model: TJ = ambient + R_thJA x I^2 x RON(TJ). R_thJA 182.6 K/W (F17: DBV package, JEDEC board; this board's value is unknown), RON 95 mohm maximum at 25 degC rising in a straight line to 135 mohm at 125 degC (DS rows; the line is ASSUME), shutdown 135 degC (F17, not in the evidence file), pass at most 10 K below shutdown (125 degC). The absolute-maximum junction rating is not in the evidence file; the shutdown rule is the stricter one here, so it is not evaluated separately.

| Current | TJ at -40 degC | 35 degC | 55 degC | 70 degC | Highest ambient that passes |
|---|---|---|---|---|---|
| 1.350 A (firmware maximum) | -8.4 | 73.0 | 96.1 | 113.4 | 80.1 degC |
| 1.478 A (limit minimum) | -2.1 | 82.0 | 105.8 | 123.6 | 71.2 degC |
| 1.687 A (limit maximum) | 9.4 | 99.9 | 125.2 (**no**) | 144.1 (**no**) | 54.8 degC |
| 1.720 A (bracket maximum) | 11.3 | 103.2 | 128.7 (**no**) | 147.9 (**no**) | 52.1 degC |

At 35 degC and 1.72 A the model gives 103.2 degC; F17 gave 81 to 108 degC with a constant RON of 85 and 135 mohm. Above 1.5 A U7 is outside its recommended row by 0.187 A (at 1687 mA) to 0.22 A (at 1.72 A), and above 105 degC from 55 degC ambient. At 70 degC and the limit maximum the junction is above the shutdown threshold, so U7 would cycle: that is the fault case (firmware stopped, full white at the limit). It is D3. A hard short behind U7 (about 8.6 W, F17) is bench only (criterion 5).

## 6. Power check at 1.72 A, ampacity, connector (HW-020 criteria 1 and 7, HW-017)
- `pcb_power_check.py`: `HW020_MAX_A = 1.72` replaces 1.5 A (VBUS, VBUS_IC) and 1.577 A (ring cases); cases relabelled HW-020; `test_pcb_power_check.py` ties `RING_CURRENT_A` to `power_budget.BRACKET_MA[1]`, not to a gate step. **Not run on the stored copper**: `pcbnew` and `scipy` are missing here, so its 17 tests are skipped, and the 50 mV and full-width results at 1.72 A do not exist. A scaled estimate (resistive, from the board-p1 figures of 2026-11-20, VBUS 23.9 mV and VBUS_IC 44.1 mV at 1.5 A, x 1.72 / 1.5) gives a copper drop of 78.0 mV and 95.2 mV with R22 at 10 mohm against the 100 mV budget of HW-017, 4.8 mV left. The ring bound of 33.8 mV at 1.577 A scales to about 36.9 mV against 50 mV. These are not results. Run `ci_hw.sh` or `pcb_power_check.py` where KiCad exists.
- **Ampacity** (`ampacity.py`, IPC-2221, 35 um outer copper, 10 K rise, text parse of the stored board `board-p1/busy_light_spike.kicad_pcb`; it ran): required width 0.635 mm at 1.72 A. **VBUS** has 13 segments of 0.6 mm (19.2 mm) and 7 narrower ones (0.15 to 0.45 mm, 1.9 mm); **VBUS_IC** has 3 segments of 0.6 mm (4.8 mm) and 33 narrower ones (0.15 and 0.2 mm, 78.4 mm). A 0.6 mm track at 1.72 A rises 11.0 K; the old 1.577 A needed 0.56 mm. Result **fails** as a screening rule (exit 1). Every segment is judged, so the thin side branches of VBUS_IC (supply of the CC IC and the supervisor) show as narrow; they are not shown to carry the full current, and the report does not separate them (no path analysis). The +5V and +3V3 nets are not judged segment by segment (plane and distributed load; the drop check covers them). Vias, pads and the plane are not covered. This is D4.
- **Connector:** 5.0 A for the VBUS contacts together (`USB-C-RECEPTACLE.vbus_current_rating`, evidence unverified) gives a margin of 2.9 at 1.72 A.
- **HW-020 (7):** the added drop of U7 is 128 mV at 1.35 A (95 mohm) and 232 mV at 1.72 A (135 mohm). The BOM cost change (20 parts out, one resistor in) is **not computed**: no part prices are stored in a form the scripts read, and `lcsc.com` is refused by the session proxy. SYS-021 is verified by a quote (TC-021).

## 7. Capacitance corners (HW-014, HW-015; `bulk_cap_bounds.py`, `dc_bias_caps.py`)
- Lowest limit 1478 mA (was 504 mA at step 1). **FAULT deglitch corner:** C_max 370 uF at 1.5 ms allowed time, 100 mA start load, 10 uF on 3V3; the corner no longer binds the 100 uF bound (22 uF on 3V3 gives 363 uF).
- **Source-side corner** (new): rail slew rate 4 V (10 to 90 % of 5.0 V, ASSUME) in 1.1 ms (datasheet minimum rise time, F18 copy, for VIN 6.5 V, 1 uF, 100 ohm) = 3636 V/s. Inrush = (C_5V + C_3V3) x dV/dt + start load. A 500 mA default source allows C_5V = **100 uF with no margin**; at the populated 20 uF the estimate is 209 mA. If the full 5 V swing took 1.1 ms (4545 V/s) the bound would be 78 uF. The USB-IF inrush text is not read (HW-014 criterion 4), so the derivation does **not** raise the 100 uF bound; the bound is kept, and the 0.5 A figure needs TC-215 and TC-219.
- `dc_bias_caps.py`: `N_VBUS_BEHIND_R` 3 to 1 (C26 only; C24 and C25 go with U14 and U15), VBUS_IC at 0 V 6.07 uF (was 6.33 uF, limit 10 uF), protection parts 0.38 nF (DZ14 and DZ15 gone, was 0.98 nF). The stored-board values stay as `N_VBUS_BEHIND_R_R58` and `PROTECTION_R58` until plan 13 S4.

## 8. Differences from the plan figures
- The plan's brightness table uses a proportional scale (`floor(256 x budget / full-frame estimate)`). The model here takes the largest scale whose floored output still fits, as the ADR-0004 prototype did. At typical currents without margin the default white frame gives scale 10 (maximum channel 9) against the plan's 9 (8); both obey the budget (`test_default_white_by_the_search_rule_is_one_step_above_the_plan_figure`). The plan's table is reproduced by the proportional rule in `test_plan_table_figures_by_the_proportional_rule`, and its tripwire of 1.008 mA by `test_tripwire_for_white_by_the_plan_arithmetic_is_about_1008_microamps_per_led`.
- The 20 % spread margin and the 1 mA dark current of D1 make every figure above dimmer than the plan's best case.

## 9. Not run and limits
No measurement, no bench meter, no thermal chamber, no twister run, no KiCad run. The model is an average-current model: PWM phase and peaks, temperature drift of the channel current and the real driver are not covered. Nothing here is a compliance statement. Open evidence stays open: lit-ring dark current and channel maximum (TC-219), U7 R_thJA and shutdown on this board, the TPS2553 evidence hash (F18), USB-IF inrush text, stock of a 16.2 kohm 0.1 % AT part, and `pcb_power_check.py` on the stored copper. `ci_hw.sh` does not yet run `ampacity.py`. `scripts/check_power_budgets.py` (S2) does not exist, so no check ties the firmware to the table yet.

**Checks run in this session:** `python3 -m pytest hw/sim/scripts` 120 passed; `ruff check .`, `ruff format --check .`, `mypy scripts`, strict mypy on `led_cells.py` and `dc_bias_caps.py`, `reuse lint`, `check_license_map.py`; `python3 -I scripts/check_traceability.py` and `python3 -I scripts/check_docs_style.py`. The CI jobs themselves did not run.
