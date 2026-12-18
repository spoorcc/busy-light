# Hand-off 2026-12-18: plan 26 S0b done, next S1

Supersedes nothing. Read first: `docs/journal/2026-12-18-plan-26-s0b-approval.md`, plan 26 section 5 (S1, S2, S3).

## State
- Plan 26 approved (Draft 5, 2026-12-16). S0a drafts done. S0b approved by the owner on 2026-12-18: ADR-0037 Accepted, HW-026 to HW-029 Approved, DEV-013 Approved (prototype only), RISK-061 Accepted, CLAUDE.md layout line and rule 15 applied.
- No `sourcing/` folder yet. Reports still in `docs/verification/reports/` (sourcing-check-*, stock-check-*, second-sources-2026-12-16 and -2026-12-18).
- Second-source research done as leads only (`docs/verification/reports/second-sources-2026-12-18.md`). No alternate approved; no part changed.
- Branch `docs-led-data-bits`, not `main`.

## Next: S1 (files move, no data change)
1. `git mv` the sourcing and stock reports and the two waiver files into `sourcing/snapshots/` and `sourcing/waivers/` (plan 26, section 5).
2. Path map rows in `hw/kicad/path-map.tsv`; fix every live reference found by `git grep` (fab.sh, fab_check.py, fab_release_notes.sh, check_version_names.py, fab tests, pcb_sourcing.py header, hw/evidence/parts/tps3808e.yaml, README, bring-up procedure).
3. `sourcing/README.md` with the index and a test that its links resolve; `scripts/avl.py` with `load_suppliers()`; five shop records; `check_license_map.py` prefix rule with a test.
4. Tests first where code changes; CHANGELOG entry at S1.

Stop and ask the owner if S1 would change any stored schematic or board byte.

## Open for the owner (not decided by the assistant)
- U7, U8, U11, U2 alternates need datasheet checks (report section 9).
- R22 Kelvin shunt: no alternate found.
- U9 N4X: design check of pinout and chip revision v1.1 still open.
- No order before the coupon gate result (plan 11, question 7) unless the owner accepts otherwise.
