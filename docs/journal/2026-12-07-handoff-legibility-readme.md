# Hand-off 2026-12-07: sourcing check, rev-8 records, README refresh, schematic legibility

Supersedes `2026-12-06-handoff-s6-board-stored.md` for "next".

## Done
- Live sourcing check of the rev-8 BOM: `docs/verification/reports/sourcing-check-2026-12-06.md`. 33 of 34 lines pass for 2 boards; **U5 TPS3808G01DBVR (C19653) stock 0 on both shops** blocks the order. SW1 (C231329) and R_ILIM1 (C728583) in stock.
- `p1-placement-r58-rev8.md`, `p1-routing-r58-rev8.md` (figures re-measured on the stored board; per-seed batch tables were not kept), compliance-matrix section with F27.
- README refresh: counts (113 requirements, 33 approved; 30 ADRs, 25 accepted), board numbers, all P1 images re-rendered from the stored board (panel from CI package of `233e9ff`, board hash equal).
- Schematic legibility (owner: "unreadable labels", "white space"): `layout_full.py` changes for profile `r58r8` only (the `r58` output is byte-identical to `7789a05`); sheet, `busylight_gate.kicad_sym` and `tests/data/full-r58r8.net` regenerated. Schematic is now four images (`p1-schematic-1-input.png` to `-4-leds.png`) at 250 dpi, cut in word-free gaps of the PDF.
- Quality gate SQ-06 strengthened (tests first): character width 0.85, field angle relative to the symbol, text against wires and symbol bodies; `test_hwq_stored_sheet_legibility.py` guards the stored sheet.
- `render_p1_images.sh`: ImageMagick 7 field fix, fixed 169.5 mm row cut, word-gap column cut, `LC_ALL=C sort`.

## Observed (this host, 2026-12-07)
SQ-06 0 findings; strict ERC 0; 70 of 70 nets; deterministic; strict DRC 5 tolerated findings (unchanged). Targeted tests 149 passed, 1 failed (`test_panel_tabs_keep_3_mm_from_every_capacitor`, needs KiKit, fails the same at HEAD). Full `hw/kicad/spike-gate/tests`: 43 failures, the same set as at HEAD (host-only). Traceability 306 items 0 errors; docs style clean. Not run: `ruff` (not installed), CI, container suite, the gate as a whole (other rules fail, report only).

## Next
1. Owner: U5 route (wait for stock, waiver with hand-fit, or another part; whether the Q1 variant's longer delay still matters after HW-010 was superseded is not assessed).
2. Owner: approve HW-019 (Draft); the legibility work traces to it.
3. Push and watch CI (`ci`, `fab-release`): the schematic and netlist test data changed.
4. Optional: image 3 keeps about 10 mm of white below U11 (the LED_ROW labels sit left of the only word-free cut).

## Tools in the scratchpad (not kept)
PDF word-overlap measure and SQ-06 loop scripts; rebuild from `pdftotext -bbox` and `scripts/hwq/gate.py --only sch` if needed. `cp` is aliased to `-i`: use `\cp -f`.
