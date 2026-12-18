# 2026-12-18 Package drawings, resistor and LED datasheets

Owner request: package drawings for four footprints, four resistor datasheets, the WS2812B-2020 datasheet if the LED stays, and the KSC221 and TL3342 datasheets if SW1 stays open.

## Decisions taken for the request
- LED: stays. ADR-0004 and `hw/kicad/gen/layout_full.py` use the WS2812B-2020 footprint. WS2812B-2020-V6 datasheet fetched.
- SW1: not treated as open. ADR-0026 (Accepted for the working direction, 2026-11-29) chooses the Omron B3U-1000P, and the generated board uses it. KSC221 and TL3342 were not fetched. Open point for the owner: `hw/evidence/parts/sw-tl3342.yaml` still says `selection: chosen`, which contradicts ADR-0026. (Resolved the same day: commit `0301cb6` set it to `candidate`; see the update at the end.)

## Package drawings (already in the local PDFs, except the Diodes land pattern)
Folder: `/home/ben/Programming/busy-light-datasheets/`
- U2 TI SC-70-5 DCK: `sn74lvc1g04.pdf` p.23 outline (drawing 4214839/K 08/2024), p.24 land pattern. Same drawing number in `sn74ahct1g125.pdf`.
- U8 TI DYD (SOT-23-5, DYD0005A): `tlv757p.pdf` p.31 outline, p.32 land pattern, p.33 stencil.
- U2 alternate Nexperia SOT353-1 (TSSOP5): `nexperia-74lvc1g04-rev18.1.pdf` p.12 outline (Fig. 6). No land pattern in the datasheet.
- U11 Diodes SOT353: `diodes-sot353-package-outline.pdf` (new, Diodes package file, 5 pages; outline table and suggested pad layout, C 0.65, C1 1.90, G 1.30 mm). The Diodes datasheet itself (`diodes-74ahct1g125-ds35186-rev1-2.pdf`) has the outline table only.

## Resistors (new, hashes match `hw/evidence/parts/`)
- `yageo-rt-series-v16-2025-05-06.pdf` (0a729d14...)
- `yageo-at-series-v6-2021-04-15.pdf` (ecaee047...)
- `vishay-mct-precision-28700-2016-08-16.pdf` (c6c11bc9...)
- `ta-i-rlm-series-trlm-120s032e-2020-01-13.pdf` (6f3e3568...)

## LED (new, hash matches `ws2812b-2020-v6.yaml`)
- `ws2812b-2020-v6.pdf` (f40ae448...). Its `vil` quote is not found on page 3 (checker error), so the record needs a fix.

## Evidence checker
`.venv/bin/python -I scripts/check_part_evidence.py`: 13 errors, down from 51 in the handoff. Resistor and LED PDFs now resolve. Remaining: `sw-ksc221` and `sw-tl3342` (PDFs not fetched), and the `ws2812b-2020-v6` `vil` quote.

## Not run
- No footprint comparison against the drawings (land patterns are not yet checked against the KiCad footprints).
- No change to `hw/evidence/parts/*.yaml` or `sourcing/`.
- Nothing committed.

## Later on 2026-12-18: owner uploads and evidence records

Owner uploads and links, filed in `/home/ben/Programming/busy-light-datasheets/`:
- `sw-tl3342f160qg.pdf` (E-Switch TL 3342 one-page sheet, sha256 41797087...). Matches `sw-tl3342.yaml`.
- `sw-ksc221.pdf` (C&K KSC family sheet, 3 pages, sha256 acf4adaf...). Downloaded from the LCSC link, because the link itself returned an HTML product page. Matches `sw-ksc221.yaml`.
- `murata-grm31c5c1e474je01.pdf` (Murata reference sheet, Jun 30 2026, 33 pages, sha256 489af795...). PDF metadata title says "E-Switch Catalog"; the content is the Murata sheet.
- `murata-grm31c5c1h154je02.pdf` (Murata reference sheet, Feb 8 2018, 30 pages, sha256 8202853b...). PDF metadata title says "Alldatasheet"; the content is the Murata sheet. The alldatasheet search page (GRM31C5C) returned a Cloudflare challenge; the search listing was not used as a source.

Evidence records:
- New `hw/evidence/parts/murata-grm31c5c1e474je01.yaml` and `murata-grm31c5c1h154je02.yaml`, `selection: candidate`, `used_in: []`. Claims: nominal value, rated voltage, tolerance, temperature coefficient, operating range, insulation resistance, Q, reel quantity. Status `unverified`.
- `ws2812b-2020-v6.yaml`: the `vil` quote now reads `VIL -0.3V — 0.7V V DIN, SET` (the dash is in the PDF). The value 0.7 V is unchanged. This was the only checker error.
- `capacitors.yaml`: notes for C1, C27 and the family updated. Their status stays `source-missing`.

Finding, for the owner to decide: the two Murata sheets are not the values on the current board.
- ADR-0025 and `hw/kicad/gen/layout_full.py` use one 68 nF C0G 1206 on C1 (Murata GRM3195C1H683JA05D, C3847777). `sourcing/avl/68n-c0g-5-50v.yaml` has that part. Its datasheet is not filed.
- `layout_full.py` has no C27 and no 470 nF or 150 nF part. `layout_sch.py` still lists C27.
- The filed sheets are 1206 only, so they do not cover the 0603 footprint in the older netlist notes.

Checker after these changes: 39 files, 624 ids, 0 errors. `claim:source-missing=39`, `claim:unverified=460`, `pin:unverified=125`.

Still open:
- Datasheet for GRM3195C1H683JA05D (the 68 nF C1 part).
- Owner decision on whether C27 stays, and at what value.
- Owner decision on SW1. The TL3342 and KSC221 sheets are filed, but ADR-0026 chose the B3U-1000P. `sw-tl3342.yaml` says `selection: candidate` (set in `0301cb6`; see the update at the end).
- The journal and the datasheets README now cover the uploads above. Nothing committed.

## Later on 2026-12-18: C1 datasheet (68 nF)
- Owner upload `murata-grm3195c1h683ja05d.pdf` (Murata GRM3195C1H683JA05 reference sheet, Nov 25 2017, 30 pages, sha256 d5fcf454...). PDF metadata title says Alldatasheet; the content is the Murata sheet.
- New record `hw/evidence/parts/murata-grm3195c1h683ja05d.yaml`: 68000 pF, DC 50 V, C0G, +/-5 %, 1206, T 0.85 mm (lower than the 1.6 mm of the GRM31C5C parts), reel quantities. `selection: chosen`, `used_in: [C1]`, matching ADR-0025 and `layout_full.py`. Status unverified.
- `capacitors.yaml` C1 claims and notes now point to this record. Their status stays `source-missing` until a human verifies.
- Open: the C27 decision (no C27 in `layout_full.py`), and the SW1 selection (`sw-tl3342.yaml` still says `chosen`).

## C27 removal (owner decision A, 2026-12-18)
- History: six 100 nF C0G hold-off set on CT (2026-11-06), renamed C1B to C1F to C27 to C31 in the fab review (commit `3bb26a0`, 2026-11-07). ADR-0025 option B (owner, 2026-11-24) replaced the set with one 68 nF on C1 and removed C27 to C31 from the netlist and rules (commit `854c2dd`).
- What still named C27: the legacy gate-fragment writer in `hw/kicad/gen/layout_sch.py` and its netlist fixture `hw/kicad/tests/data/gate.net`. The fixture's generator (`gen_gate.py`) was deleted in plan 18 (commit `fa33203`), so the fixture could not be regenerated.
- Change: `layout_sch.py` keeps only the helpers that `layout_full.py` uses (box symbols, `Sheet`). `PLACE`, `build`, `write` are removed. `gate.net`, `test_layout_sch.py` and the `Gate` class of `test_lib_tables.py` are removed. `test_write_sch.py` reads `board.net`; its gate-wiring test was removed. `test_holdoff_cap.py` checks the single 68 nF C1 on `board.net` and the TPS3808 window (221.8 to 572.7 ms). `GATE_NET` is removed from `ci.yml`, `fab-release.yml`, `golden_hw.py` and `test_ci_workflow.py`.
- The Murata 150 nF record (`murata-grm31c5c1h154je02.yaml`) stays as a candidate with `used_in: []`.
- Tests before the change (scratch venv, system Python with pcbnew 10.0.8, pinned test packages without hash check for pyyaml): 1058 passed, 4 skipped, 1 failed. The failure is `test_stored_board.py` (panel_tabs output parse), present before the change and not related to C27.
- Not run: the CI workflow itself (only its test), KiCad ERC/DRC on the stored board (no board output changed).

## Update 2026-12-18

- `hw/evidence/parts/sw-tl3342.yaml` is `selection: candidate` in HEAD (set by `0301cb6`). The open point above is closed.
- The file `review busy-light.eml` in the repository root was deleted at the owner's request. It was never tracked and is excluded by `.git/info/exclude`.
