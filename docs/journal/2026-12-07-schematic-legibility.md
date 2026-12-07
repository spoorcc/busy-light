# Journal 2026-12-07: schematic legibility of the stored P1 sheet

Continued from `2026-12-06-sourcing-check-rev8.md`. Owner asked for a critical review of the README images ("still some text is overlapping") and chose "fix all".

- Measured the PDF export of the stored sheet with `pdftotext -bbox`: 170 overlapping word pairs (about 120 cosmetic library artefacts, about 50 placement faults). The gate rule SQ-06 reported 11.
- Fixed in `hw/kicad/spike-gate/src/layout_full.py`, profile `r58r8` only (the generator output for `r58` is byte-identical to `HEAD`): see the CHANGELOG entry. Result: 0 overlapping word pairs in the PDF (cosmetic pin-number touches of the LED capacitors also fixed), strict ERC 0, 70 of 70 nets, deterministic, strict DRC unchanged.
- Gate checker (`scripts/hwq`): character width factor 0.85 (was 0.6), field angle relative to the symbol. Tests first (red, then green). SQ-06 now passes on the stored sheet; `test_hwq_stored_sheet_legibility.py` fails on the previous sheet.
- Traceability: HW-019 is Draft. The change is a drawing change (no netlist change besides the library link of U6); the owner directed it in the session. HW-019 stays for the owner to approve.
- Known pre-existing: 43 failures of `hw/kicad/spike-gate/tests` on this host (same set at `HEAD` and with the change: ngspice-dependent and old-profile tests); `test_board_p1` panel-tab test needs KiKit.
- Measurement caveat: `pdftotext` box heights change with the glyph set of the sheet, so a count of overlaps is only comparable between runs with the same logic; the images were inspected by eye as well.
- Not done: the hardware quality gate as a whole (other rules fail, report only), CI, the container suite, a goldfish review. The layout rules and the board were not touched.

## Second pass (same day, owner: "still unreadable labels, be very critical")
- Cause 1, size: the sheet is 483 mm wide; the README showed two crops at 900 px, so a 1.27 mm label was 2.4 px high. Now four crops at 250 dpi (12 px labels); the README says to click for full size.
- Cause 2, defects the word-overlap measurement could not see: pin numbers of resistors and capacitors drawn on wires, C5 text across the EN wire and into U8, the label VBUS_KS on TP11, C32 with its +5V arrow on the GND symbol of D17, the test-pad pin names. SQ-06 now also checks text against wires and symbol bodies (tests first; it reports C5 on the previous sheet and nothing on the new one).
- The cut of the crops uses gaps between words in the PDF (the first version cut through captions).
- Still true: inline in the README the sheet is an overview; full size is where it is read.

## Third pass: white space
Owner: "a lot of white space now also in the schematic". `layout_full.py` (r58r8 only): LED rows 33 mm apart (were 42), pitch 20.32 mm (was 22.86), the regulator, the supply protection and R22 moved up, TP1 to TP3 and TP8 to TP10 moved into the empty area beside U7, the spare capacitors C4 and C32 below the LED block. SQ-06 0 findings, strict ERC 0, 70 of 70 nets, `r58` unchanged. Left as is: the LED_ROW labels at the start of the rows stand at the right edge of image 3 (the only word-free gap for the cut lies right of them), which keeps about 10 mm of white below U11 in that image.
