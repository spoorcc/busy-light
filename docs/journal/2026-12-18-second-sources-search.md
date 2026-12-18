# 2026-12-18 Second-source and alternate search

Owner request: make the sourcing material more extensive and search for more alternates and second sources.

## Done
- Web search of about 25 BOM lines, read as leads. Result: `docs/verification/reports/second-sources-2026-12-18.md`.
- Credible new leads: TPS25221 for U7 (TI states pin-to-pin with TPS2553; the ILIM analysis must be redone), TLV75733PDYDR for U8 (other package), Nexperia single-gate parts for U11 and U2, Yageo caps for C6 and C8, Panasonic and Vishay thin-film resistors for R_ILIM1.
- Corrections: B3U-1000P is 3 x 2.5 mm, not 6 mm; TPS3808 alternates are grade or suffix changes.
- Stays open: U9 has no other-vendor module; R22 has no Kelvin alternate; TVS2 and WS2812B-2020 have no checked second source.

## Not done, and why
- `sourcing/` folder not created. Plan 26 makes it S1 and S2 work after the owner's S0b approval.
- No datasheet read in full, no live stock check of candidates, no analysis redone. Each is listed as needed in the report.

## Decisions for the owner
See section 9 of the report.

## Plan 26 S0a drafts (2026-12-18)
Drafted, none Accepted or Approved (the owner approves at S0b):
- `docs/decisions/ADR-0037-sourcing-folder-and-part-records.md` (Proposed; option A recommended, weighted total 103 against 92, 67, 55).
- `docs/requirements/hw.md`: HW-026 to HW-029 (Draft).
- `docs/standards/deviations.md`: DEV-013 (Proposed).
- `docs/risk/risk-register.md`: RISK-061 (Open, proposed).
- `docs/verification/test-cases-hw-mech.md`: TC-330 to TC-334 (not run).
- Traceability check: 362 items, 0 errors, 0 warnings.

Still to draft at S0a (plan 26): the two CLAUDE.md edits (layout line; rule "every BOM line has an approved-parts record"). Wording is open for the owner (plan 26 section 7, question 2).
