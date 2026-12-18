# 2026-12-18 Goldfish check of the 470 unverified part claims

Owner request: "Verify as much as possible of the 470 claims with a goldfish agent".

## Method

- Seven stateless subagents (goldfish, fresh context, no conversation history), one group each, 40 evidence files in total. Each read only its YAML files and the datasheet pages (`pdftotext -layout` on the cited page, column placement from header positions). No web access. No repository file edited by a goldfish.
- Each goldfish checked the document sha256 against the `documents` entry, then the number, unit, min/typ/max column, condition and part variant against the page.
- The goldfish results were written by a script (`apply_goldfish.py`, scratchpad), not by hand. Verified claims carry `verified_by: {kind: ai, name: "claude-haiku-5-5/goldfish-gN"}` and `verified_on: 2026-12-18`. The extractor is `claude-opus-5.5/extractor`, so the README rule (verifier differs from extractor) holds.
- `scripts/check_part_evidence.py` after the write: 0 errors; 460 verified, 3 disputed, 7 unverified, 39 source-missing (unchanged), 125 pins unverified (not checked in this step).
- I spot-checked one value myself (TPS2553, RILIM 20 kΩ row, page 7): the row is on the page; I did not re-read all three columns. The other results are the goldfish's, not mine.

## Results

| Group | Files | Claims | Verified | Disputed | Unconfirmed |
|---|---|---|---|---|---|
| 1 | tps3840dl40, tps2553 | 62 | 62 | 0 | 0 |
| 2 | tps3808g01, tps3808e, tps25221, tusb321 | 71 | 68 | 1 | 2 |
| 3 | sn74lvc1g11, sn74lvc1g125, sn74lvc1g04, 74lvc1g04gw | 74 | 74 | 0 | 0 |
| 4 | esp32-c3-mini-1, ws2812b, ws2812b-2020-v6, usblc6-2p6 | 61 | 58 | 0 | 3 |
| 5 | 2n7002, sn74ahct1g125, bzx84c5v1, 74ahct1g125gw, 74ahct1g125-diodes | 78 | 76 | 1 | 1 |
| 6 | 74lvc1g125gw, pesd3v3l1ba, pesd5v0s1ba, rlm12, ilim-resistors, murata-grm3195c1h683ja05d | 62 | 61 | 0 | 1 |
| 7 | sw-b3u-1000p, sw-ksc221, sw-tl3342, tlv75733p, tpd4e05u06, tmux1101, usb-c-receptacle, two Murata caps, sn74lvc1g08 | 62 | 61 | 1 | 0 |
| **Total** | 40 files | **470** | **460** | **3** | **7** |

## Disputed (status `disputed`, reason in `notes`)

- `TPS3808G01.vit_accuracy` (tps3808g01.yaml, p6): the claim uses the 3.3 V < VIT ≤ 5.0 V row (−2 / ±1 / 2 %). The 0.405 V adjustable part is in the VIT ≤ 3.3 V row (−1.5 / ±0.5 / 1.5 %). **Owner or assistant to correct the claim.**
- `74AHCT1G125GW.tpd_45_55_15pf` (74ahct1g125gw.yaml, p5): the −40 to 85 °C condition is applied to the typ 3.4 ns, which is the 25 °C value. The max 6.5 ns matches.
- `TLV75733P.rth_ja.dbv_evm` (tlv75733p.yaml, p5): 100.8 K/W sits under the EVM block, but footnote 2 names the DYD-layout EVM. **Owner decides:** keep, relabel or drop.

## Unconfirmed (status left `unverified`)

- `2N7002.id_cont` (p3): the 25 °C ambient is printed only on the power column.
- `ESP32-C3-MINI-1.i_wifi_tx_peak` (p22): 350 mA sits under a "Peak" column, not "max".
- `ESP32-C3-MINI-1.drive_usb_pins` (chip p17): 40 mA is a footnote with no typ column.
- `WS2812B-2020-V6.i_channel` (p1): "12 mA" is a feature bullet with no typ or max. **Matters for the power budget**; the note calls it typical, which the page does not say.
- `TPS3808E.vit_accuracy` (p6): the row says "fixed threshold TPS3808EG01", but p3 lists TPS3808EG01 as adjustable. The datasheet conflicts with itself.
- `TUSB321.t_vbus_db` (p6): "2 ms" sits between the TYP and MAX columns; the column cannot be fixed from the text layer.
- `ILIM-RESISTORS.mct.endurance_standard_class025` (p6): the value is there, but the column cannot be placed from the text layer. **Needs a page-image check** before use.

## Points the goldfish noted for the owner (verified, but read carefully)

- The 5 WS2812B claims that use the non-manufacturer datasheet are marked verified against that document, whose origin is unknown. They stay weaker evidence.
- `TPS3840DL40` (rec_ireset, abs_max_i_reset): the datasheet prints `±5 mA` and `±70 mA`; the claims store the magnitude, as their notes say.
- `TPS3840DL40.t_d_min_eq6`: the equation matches, but the no-cap minimum is not in the table; the open point in its notes stands.
- `TPS25221.ios_nom_eq`: the printed equation gives about 2765 mA at 20 kΩ and 261 mA at 210 kΩ, against table typicals of 2720 and 275 mA (differences about 1.6 % and 5 %). Not compared by any claim.
- `TPS3808E.ct_equation`: the equation is on p12; the claim cites p12 only, and the figure is on p11.
- `TPD4E05U06.cl`: the citation should be p7 (the condition is on p7; p12 quotes the value without it).
- `SN74LVC1G11.ioff_function`: the quote is on p9 but the locator says 7.3.
- `USB-C-RECEPTACLE.mpn`: "USB4085-GF-A" is assembled from the ordering grid, not printed as one string.
- `SW-B3U-1000P.pretravel`: the tolerance sign is ambiguous in the text layer; the 0.15 mm typical matches.
- `SW-TL3342.contact_rating`: the page gives a test condition (2 to 4 VDC, 100 mA) for the 20 mΩ that the claim does not state.

## Not done

- Pins: 125 pin entries remain `unverified`; `--netlist` checks not run.
- Source-missing claims (39) are not checked; by rule they hold no number.
- No second pass on the 460 verified claims. A second, different verifier could be added before any claim is relied on for a regulatory or power statement.
- Nothing is approved by this step. Only the owner approves documents.

## Hand-off

Uncommitted, on `docs-led-data-bits`, with the other sourcing changes of 2026-12-18.
