# Hand-off 2026-12-07 (autonomous session): CI fixed, U5 fallback, centre-button housing, README housing views

Supersedes `2026-12-07-handoff-legibility-readme.md` for "next". The owner asked for no questions for a while; the open decisions are listed here and in the two topic journals.

## Done (commits on `ccr-fff92b31-b7kqlu`)
- `680254c` pushed (old next item 3). CI runs 47720286149 and 47720286206 **failed**: 21 ruff findings and a stale r58r8 sheet test.
- `63875c6` fix(ci): ruff findings fixed (no behaviour change), `test_profile_rules.py` pins the r58r8 LED rows. Found and fixed: `scripts/ci_mech.sh` could never fail on a generator error (`freecad -c` exits 0 when its script raises; measured). New `scripts/mech_run_generator.py` with test.
- `c630cdf` U5 stock fallback: `docs/verification/reports/u5-tps3808e-assessment.md`, journal `2026-12-07-u5-stock-fallback.md`.
- `dbb4ee1` centre button in the housing model (subagent): plan 17 Draft, MECH-010 to MECH-013 Draft, coupons, tolerance chains. Journal `2026-12-07-centre-button-mechanics.md`.
- `09a7bba` README housing views and text (render scripts now draw the disc and the stop ring).
- `6121dfe` fix(ci): license map lists `tps3808e.yaml`.
- `4587720` U5 report corrected to the as-built 910 k divider (release up to 4.378 V); proposed amendment section in ADR-0025 (status unchanged).

## Observed (this host)
Root `pytest` 830 passed; `ruff check .` and `ruff format --check .` clean; `reuse lint` compliant; traceability 314 items 0 errors; docs style clean. Spike-gate suite (default profile, with pcbnew): 784 passed, 1 failed (`test_panel_tabs_keep_3_mm_from_every_capacitor`, needs KiKit, known), 15 errors only because `GATE_NET` was not set (CI sets it). `scripts/ci_mech.sh` exit 0 with the wrapper. CI: `dbb4ee1` failed only `check_license_map.py` (new evidence file not listed), fixed in `6121dfe`; `ci` and `fab-release` passed on `6121dfe` (runs 47725364187, 47725364219) and on `4587720` (runs 47727668816, 47727668841).

## Open owner decisions (recommendation first)
1. **U5 route:** swap to the TPS3808EG01DBVR (C33144197, 209 in stock; ADR-0025 amendment) / hand-fit the G01 under a waiver / wait for stock.
2. **Plan 17 and MECH-010 to MECH-013:** approve, change or reject (the model was built against the Draft).
3. **Plunger (O2):** measure the B3U travel and end force first, then a compliant plunger (recommended).
4. **Disc and wall ring (O1), disc support (O3), wall foot keep-out (O4), gap (O6):** see the mechanics journal.
5. **HW-019** (Draft) approval, from the previous hand-off.

## Next (no owner input needed)
- A second reader for `hw/evidence/parts/tps3808e.yaml` (claims are AI-extracted, `unverified`).
- `ci_mech.sh` warning: `QT_QPA_PLATFORM` has no effect on the FreeCAD AppImage (`FREECAD_QT_QPA_PLATFORM`); harmless on this host.
