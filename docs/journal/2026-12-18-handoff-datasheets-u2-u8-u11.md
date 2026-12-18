# Hand-off 2026-12-18: datasheets and evidence for U2, U7, U8, U11

Read first: `2026-12-18-datasheet-check-u7-u8.md`, `2026-12-18-fix-site-copy-counts.md`, `2026-12-18-handoff-plan-26-done.md`.
Working tree is not committed. Nothing in `sourcing/`, the schematic, requirements or the BOM was changed.

## Uncommitted changes
- `scripts/tests/test_docs_requirements.py`: pinned counts 124/116 changed to 128/121 (HW-026..029, TC-330..334). 6 tests pass.
- `hw/evidence/parts/tlv75733p.yaml`: pin table added (DBV and DYD share pin numbers).
- New evidence files (all `unverified`, none `verified`):
  - `tps25221.yaml` (U7 candidate; ILIM must be redone, ~2x current at same RILIM)
  - `74lvc1g04gw.yaml` (U2 candidate, Nexperia)
  - `74lvc1g125gw.yaml` (not a U11 substitute: VIH 0.7 x VCC = 3.5 V at 5 V)
  - `74ahct1g125gw.yaml` (U11 candidate, Nexperia, TTL inputs, Rev 15.1 2024)
  - `74ahct1g125-diodes.yaml` (U11 candidate, Diodes, Rev 1-2 2011, current published)
- New journals: `2026-12-18-datasheet-check-u7-u8.md`, `2026-12-18-fix-site-copy-counts.md`, this file.

## Datasheets in `/home/ben/Programming/busy-light-datasheets/` (outside the repo)
- Added: `tps25221.pdf`, `tps3808-sbvs050n.pdf` (hash matches `tps3808g01.yaml`), `nexperia-74lvc1g04-rev18.1.pdf`, `nexperia-74lvc1g125-rev17.1.pdf`, `diodes-74ahct1g125-ds35186-rev1-2.pdf`, `nexperia-74ahc-ahct1g125-rev15.1.pdf`.
- Not added: the SN74LVC1G17 upload (not in any BOM position; a non-inverting buffer).

## Checker status
`.venv/bin/python -I scripts/check_part_evidence.py`: 37 files, 608 ids, 51 errors. None in the new files. The 51 are older and pre-existing: ilim-resistors (Yageo RT v16, Yageo AT v6, Vishay MCT PDFs missing), rlm12 (TA-I RLM12 PDF missing), sw-ksc221 and sw-tl3342 (PDFs missing), ws2812b-2020-v6 (PDF missing).
Unit tests: `scripts/test_check_part_evidence.py` 57 passed.

## Decisions open for the owner
- **U2:** keep TI SN74LVC1G04DCKR (C8207; 0 stock at Mouser) or use Nexperia 74LVC1G04GW (SOT353-1). Nexperia's guaranteed VOL at 32 mA / 4.5 V is 0.80 V (TI 0.55 V); Nexperia states Schmitt inputs, TI does not. Footprint against SC-70-5 DCK not checked.
- **U11:** keep TI SN74AHCT1G125DCKR (C350557; 0 stock at Mouser) or a TTL second source. Nexperia 74AHCT1G125GW (2024 datasheet) is the stronger candidate; Diodes 74AHCT1G125 (2011, Rev 1-2) is the fallback. Input must be TTL: the 74LVC1G125 is not a substitute at 5 V. HW-002 also allows removing the buffer if spike 7.3 shows 3.3 V data works.
- **U7:** TPS25221 is pin-compatible but its current limit at the same RILIM is about 2x. Redo HW-020 / ADR-0016 before any swap.
- **U8:** TLV75733PDYDR (DYD) is a footprint change (thermal pad to GND). Dropout columns still unresolved in `tlv75733p.yaml`.
- **R22 Kelvin shunt:** no Kelvin alternate found (report 2026-12-18 section 4).
- **33 part records** with lifecycle `unknown` (`check_sourcing.py` warning).
- **Plan 26 PR:** merge decision for `docs-led-data-bits`.

## Missing datasheets (not yet obtained)
- Package drawings with land patterns: TI SC-70-5 DCK, Nexperia SOT353-1 GW, Diodes SOT353 (the Diodes file has no drawing), TI DYD. Needed for footprint checks of U2, U8, U11.
- Resistors: Yageo RT v16, Yageo AT v6, Vishay MCT precision, TA-I RLM12.
- WS2812B-2020 v6 (only if the 2020 LED stays in the BOM).
- KSC221 and TL3342 switches (only if SW1 alternates stay open).

## Known and not run
- The 3 failing site-copy tests are fixed in the working tree, not committed.
- CI `python-tools` and `fab-release` not run.
- No Murata C0G capacitor datasheet: hold-off capacitor tolerance stays `source-missing`.
