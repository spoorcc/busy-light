# 2026-12-18 Web sources for the open evidence points

Owner request: "Check the web if you can find additional sources for the claims", then "Follow your recommendations, at least ensure all new evidence is also recorded in the evidence register".

## Sources read

Web search gave snippets only. The documents were fetched as PDFs, the saved bytes were extracted with `pdftotext -layout` and the pages read as text. The four files already in the register have the same sha256 as the fetched copies.

| Document id | Document | sha256 (first 16) | Used for |
|---|---|---|---|
| `tps3808-ds` | TI TPS3808, SBVS050N (revised August 2026) | b25476cfb25be6ec | G01 threshold rows, page 6 (device table, not page-checked) |
| `tps3808e-ds` | TI TPS3808E, SNVSCE0B | 0ccb3a039bc61a30 | Device table, page 3; VIT rows, page 6 |
| `esp32-mini-ds-v23` | ESP32-C3-MINI-1 datasheet v2.3 | bf5e94014aaf13d0 | Table 6-4, page 22; section 6.4.1 |
| `v6-ds` | Worldsemi WS2812B-2020-V6 (LCSC copy), revision log ends V1.4 | f40ae448755a808d | Key Features, page 1 |
| `v6-tme-v12` (new) | WS2812B-2020-V6 (TME copy), revision log ends V.2 | f7caa2c54f728f02 | Recorded only; no claim cites it |

The `v6-tme-v12` copy is in the datasheets folder, not the repository. It does not contain the bullet "Operating current per channel is 12 mA." and has no V1.3 or V1.4 entry, so the two copies are different revisions.

## Results per point

- **`WS2812B-2020-V6.i_channel` (12 mA):** source confirmed on page 1 of `v6-ds`. Status set to `verified`. The datasheet states the figure with no minimum or maximum. Whether 12 mA is the typical value for the power budget is still the owner's decision. The same copy gives quiescent current Io max 1 µA with the RGB channels off (`i_quiescent`, already verified).
- **`TPS3808G01.vit_accuracy`:** confirmed. The row "VIT ≤ 3.3V −1.5% ±0.5% 1.5%" is on page 6 of `tps3808-ds`. The earlier duplicate `status` key was removed.
- **`TPS3808E.vit_accuracy`:** still `disputed`, the owner decides. Page 3 of `tps3808e-ds` lists TPS3808EG01 as adjustable, 0.405 V. The electrical table labels the −2 / ±1 / 2 % row "Fixed threshold TPS3808EG01". The unlabelled −1.5 / ±0.5 / 1.5 % row matches the adjustable G01 row of `tps3808-ds`, so the unlabelled row is probably the EG01 value. That is an inference. The conservative ±2 % stays in the register. New claim `TPS3808E.eg01_threshold_option` (page 3, verified).
- **`ESP32-C3-MINI-1.i_wifi_tx_peak` (350 mA):** source confirmed. Table 6-4 on page 22 of `esp32-mini-ds-v23` gives 350 under "Peak (mA)", and section 6.4.1 says TX current is rated at a 100 % duty cycle. That supports storing 350 mA as the continuous maximum. Status set to `verified` on the owner's instruction to correct the claim where the datasheet supports it. The owner has not separately confirmed the max convention; the note says so. New claim `ESP32-C3-MINI-1.tx_rated_duty_cycle` (page 22, verified). A first attempt at this edit was denied by the auto-mode permission check, because its draft note said the owner had confirmed the convention. The retry uses the corrected note.

## Defects found and fixed

- `tps3808g01.yaml` (`TPS3808G01.vit_accuracy`) and `74ahct1g125gw.yaml` (`74AHCT1G125GW.tpd_45_55_15pf`) each had two `status:` keys. The yesterday's correction round left them in. YAML keeps the last key, so the checker read the claims as `verified`, and it reported 0 errors. Both are fixed. The checker has no duplicate-key test, so it could not catch this. A check should be added.
- The `TPS3808E.vit_accuracy` note said the conservative value "equals the TPS3808G01 value". That is no longer true, so the note was corrected.
- A draft ESP32 note said the owner had confirmed the max convention. That was not true and the owner has not said it. The text was never saved to the register, because the edit was denied.

## Checker

The system Python blocks pip installs (PEP 668), so the packages were installed into a scratch virtualenv. `scripts/check_part_evidence.py`: 0 errors. 44 document hashes and 597 quotes checked. Claims: 471 verified, 1 disputed (TPS3808E.vit_accuracy), 39 source-missing, 0 unverified. `pytest scripts/test_check_part_evidence.py`: 57 passed.

## Open

1. **ESP32 peak convention.** Applied as max, verified. Confirm the convention if you want it stated as an owner decision.
2. **TPS3808E EG01 value.** Owner decides between the conservative ±2 % (current) and ±1.5 %.
3. **WS2812B 12 mA.** Owner decides whether it is the typical value for the power budget.

## Not done

- The new readings were made by one assistant, not a separate goldfish verifier. A second reader is advised before a power or regulatory statement depends on them.
- `--netlist` checks not run.
- The V6 change notice (current cut from 1 mA to 200 µA) and the LCSC listing from the search results were not opened and are not used.
- Nothing is approved by this step. Only the owner approves documents.
