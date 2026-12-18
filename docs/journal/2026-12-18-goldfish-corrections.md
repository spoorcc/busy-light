# 2026-12-18 Corrections after the goldfish check, and the last open claims

Follows `2026-12-18-goldfish-evidence-check.md`. Owner request: "Correct the disputed and check others".

## Corrections (values changed from the datasheet, then re-verified by a separate goldfish)

| Claim | Problem | Correction | Re-verified |
|---|---|---|---|
| `TPS3808G01.vit_accuracy` | Used the 3.3 V < VIT ≤ 5.0 V row | VIT ≤ 3.3 V row: −1.5 / ±0.5 / 1.5 %; quote and page 6 updated | verified (goldfish g8) |
| `74AHCT1G125GW.tpd_45_55_15pf` | 85 °C max stored as the 25 °C typ | Now 25 °C: typ 3.4 ns, max 5.5 ns; source page 6 (74AHCT block, not the 74AHC block on page 5) | verified (goldfish g8) |
| `74AHCT1G125GW.tpd_45_55_15pf_m40_85` (new claim) | The −40 to 85 °C max of 6.5 ns was split off | max 6.5 ns at −40 to 85 °C; page 6 | verified (goldfish g8) |
| `TLV75733P.rth_ja.dbv_evm` | Datasheet footnote 2: EVM figures apply to the DYD layout, so the DBV-column EVM number has no valid label | **Claim removed.** The JEDEC DBV value (231.1 K/W) is kept. Nothing referenced the removed claim | n/a |
| `2N7002.id_cont` | The 25 °C condition belongs to the power column only | Condition removed; the ID value has no stated ambient | verified (goldfish g10) |
| `ESP32-C3-MINI-1.drive_usb_pins` | A default drive strength is not a typical value | Restated as a statement, no typ | verified (goldfish g10) |
| `ILIM-RESISTORS.mct.endurance_standard_class025` | Stored 0.1 % R; the datasheet adds 0.02 Ω | Value kept as the % term; the 0.02 Ω term is written in the notes | verified (goldfish g9) |

## Resolved by a page-image check (goldfish g9)

- `TUSB321.t_vbus_db`: 2 ms sits in the TYP column (MIN and MAX empty). **Verified.**
- `ILIM-RESISTORS.mct.endurance_standard_class025`: one merged cell covers classes 0.1 and 0.25 in clause 4.25.1. **Verified.**

## Still open (owner decision or source limit)

| Claim | Status | Why |
|---|---|---|
| `TPS3808E.vit_accuracy` | disputed | Page 3 lists TPS3808EG01 as adjustable; the row on page 6 is labelled "Fixed threshold TPS3808EG01". The datasheet conflicts with itself. Owner decides which reading to store. |
| `ESP32-C3-MINI-1.i_wifi_tx_peak` | disputed | The column is labelled "Peak (mA)". Storing it as max is a decision: the power budget treats peak as max (conservative). Owner confirms. |
| `WS2812B-2020-V6.i_channel` | unverified | "Operating current per channel is 12 mA" is a feature bullet with no typ or max column. **This feeds the power budget.** The owner decides whether to treat 12 mA as a rating, measure it, or source a different datasheet line. |

## Counts after this round

Claims in the evidence set: 509 (634 ids; 125 pins not counted). Verified 467, disputed 2, unverified 1, source-missing 39. The checker reports 0 errors.

## Not done

- The 467 verified claims have had one independent AI pass only. A second, different verifier pass would be needed before a power or regulatory statement depends on them.
- Pins (125) are not checked; the netlist comparison was not run.

## Hand-off

Uncommitted. Two claims need the owner: TPS3808E variant, and the ESP32 peak-current convention. One needs a decision about the WS2812B 12 mA figure before the power budget is trusted.
