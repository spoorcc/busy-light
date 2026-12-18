# 2026-12-18 Goldfish check of the unverified pins and the WS2812B claim

Owner request: "Use goldfishes to verify all unverified claims in the evidence".

## Method

- Six stateless goldfish subagents (fresh context, the instruction and the file list only), one group each, 126 entries in total: 125 pin entries and the claim `WS2812B-2020-V6.i_channel`.
- Each read its YAML files, checked the document sha256 against the PDF, and checked each pin on its cited physical page (`pdftotext -layout`): pin number, name, pin type (from the printed type column or, where none is printed, from the function text), and the quote. The claim was checked for its value and column on any page.
- No goldfish edited a repository file. The results were written as JSON to the scratchpad. `apply_pin_goldfish.py` (scratchpad) wrote the statuses. Verified entries carry `verified_by: {kind: ai, name: claude-haiku-5-5/goldfish-pN}` and `verified_on: 2026-12-18`. Disputed entries carry `notes` with the goldfish reason. Unverified entries were not changed.
- A first spawn sent unfilled placeholders (file list and output path). That group returned without work and was re-run with the paths sent by message. No result from the first send was used.

## Results

| Group | Files | Entries | Verified | Disputed | Unverified |
|---|---|---|---|---|---|
| 1 | 2n7002, 74ahct1g125-diodes, 74ahct1g125gw, 74lvc1g04gw, 74lvc1g125gw | 23 | 23 | 0 | 0 |
| 2 | esp32-c3-mini-1, sn74ahct1g125 | 24 | 22 | 0 | 2 |
| 3 | sn74lvc1g04, sn74lvc1g08, sn74lvc1g11, sn74lvc1g125, tlv75733p | 26 | 25 | 1 | 0 |
| 4 | tpd4e05u06, tps25221, tps2553 | 21 | 16 | 4 | 1 |
| 5 | tps3840dl40, tusb321, usblc6-2p6 | 23 | 19 | 3 | 1 |
| 6 | ws2812b-2020-v6 (pins and claim), ws2812b | 9 | 8 | 0 | 1 |
| **Total** | 20 files | **126** | **113** | **8** | **5** |

`scripts/check_part_evidence.py` after the write: 0 errors; pin verified 113, disputed 8, unverified 4; claim unverified 1 (WS2812B-2020-V6.i_channel). `pytest scripts/test_check_part_evidence.py`: 57 passed.

## Disputed (owner decides; nothing was changed in the data)

Pin type says I (input) or O (output) in the datasheet, the entry says power or passive:
- `TLV75733P.pin.1` (IN): type I, entry power.
- `TPS25221.pin.1` (IN): type I, entry power.
- `TPS25221.pin.5` (ILIM): type O, entry passive.
- `TPS2553.pin.1` (IN): type I, entry power.
- `TPS2553.pin.5` (ILIM): type O, entry passive.
- `TPS3840DL40.pin.2` (VDD): type I, entry power.

Quote not on the cited page as one string (pin, name and type match):
- `TUSB321.pin.7` and `TUSB321.pin.8`: the description text between the type and the rest of the quote is missing from the quote. The quote needs correcting; the pin data does not.

## Unverified (still open)

- `WS2812B-2020-V6.i_channel` (claim, 12 mA). **Matters for the power budget.** The page gives 12 mA only as a feature bullet (p1) and as the test-current column of the LED table (p4). No typical or maximum operating-current row gives it. The claim stays `unverified`; the owner decides whether it is a typical value, a test condition or needs another source.
- `ESP32-C3-MINI-1.pin.GND`: the type column prints P (power supply); the entry says ground (taken from the function text). Owner decides the type.
- `ESP32-C3-MINI-1.pin.EN`: pin, name and type match, but a description line sits between the type and the quote, so the quote is not contiguous on the page.
- `TPS2553.pin.4` (FAULT): the table layout splits the quote in the text layer.
- `USBLC6-2P6.pin.5` (VBUS): figure-only pin diagram with no type column; the function text does not decide power or io.

## Points the goldfish noted (verified, read carefully)

- Pin types for the 2N7002 (gate, source, drain), 74 series 04, 08 and 125 files, and the SN74LVC1G11 GND/VCC rows were judged from the function text, because the datasheet has no type column or prints a dash there.
- `TPD4E05U06.pin.2` and `.pin.5`: the entry name uses a hyphen; the page prints an en dash.
- `TPS25221` has no pin entry for pin 2 (GND on the page), so it was not checked as an entry.
- V6 WS2812B pin names match the datasheet Symbol column (DO, GND, DI, VDD), not the Pin Name column.

## Not done

- Only pin rows were checked. Function text fields and claim sections of the other files were not re-checked in this step (the claims were verified earlier, on 2026-12-18, by the first goldfish check).
- `--netlist` checks were not run.
- No second verifier for the verified pins. Pin types judged from function text are the weakest part; a second, different reader is advised before any pin type is used in a check.
- Nothing is approved by this step. Only the owner approves documents.

## Hand-off

Uncommitted, on `docs-led-data-bits`, with the evidence changes of this step (20 files under `hw/evidence/parts/`).
