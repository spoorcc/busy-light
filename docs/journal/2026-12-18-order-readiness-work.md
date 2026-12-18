# 2026-12-18 Order readiness: work done, what only the owner can do

Owner request: "Do all work you can now to be able to order". Nothing is ordered, tagged, merged or committed in this session (CLAUDE.md rules 1, 14).

## Ran, and the result (as observed)

| Check | Command | Result |
|---|---|---|
| Order package, stored board | `KC_PYTHONPATH=<scratch with KiKit 1.8.1> KC_MOUNT=<scratch> sh hw/kicad/gen/run_in_kicad.sh bash scripts/fab.sh hw/kicad/board/lumnal.kicad_pcb <scratch>/fab-run1` | exit 0, "all gates passed", fab_check PASS (116 refs, LCSC numbers, ILIM value), panel 58.50 x 72.46 mm, power check within budget. **NOT FOR ORDER**: "no release tag given" |
| Sourcing, live (34 BOM lines, 2 boards) | `scripts/sourcing_check.py --bom <fab-run1>/bom_full.csv --boards 2` | 0 blocking, 0 warning; all 34 lifecycle `normal`; JLCPCB stock ok on every line |
| Offline sourcing | `scripts/check_sourcing.py` | 0 error, 0 warning (was 1 warning, SC-08) |
| Traceability | `scripts/check_traceability.py` | 362 items, 0 errors, 0 warnings |
| Docs style | `scripts/check_docs_style.py` | no findings |
| Product name | `scripts/check_product_name.py` | 0 findings (was 2, in one snapshot file) |
| Part evidence | `.venv/bin/python scripts/check_part_evidence.py` | 0 errors; 470 claims unverified, 39 without source, 125 pins unverified (not changed) |
| Root tests | `.venv/bin/python -m pytest -q` | 1245 passed, 27 skipped |
| KiCad hardware tests | `hw/kicad/gen/run_in_kicad.sh` with `GATE_NET=tests/data/gate.net`, `cd hw/kicad && pytest tests` | 1055 passed, 3 skipped (Freerouting jar not set, so the Freerouting tests did not run) |
| Preliminary name search | web search "Lumnal trademark EUIPO" | no record for "Lumnal" found; this is not a register search |

Not run: `fab-release` CI job; `scripts/ci_hw.sh` in full (only the KiCad pytest run was done); Freerouting routing tests; bench tests; `regulatory-check` on the U9 change.

## Changed (uncommitted, on `docs-led-data-bits`)

- `sourcing/avl/*.yaml`: 33 records, `lifecycle.state` `unknown` to `active`, `checked_on` 2026-12-18, `source` `sourcing/snapshots/sourcing-check-2026-12-18.md`. The live LCSC page field `productCycle` read `normal` for every line. The state name follows `scripts/avl.py` (`active`). `decision` stays null.
- `scripts/tests/test_check_sourcing.py`: the repository test expected the SC-08 warning; it now expects none.
- `sourcing/snapshots/stock-check-button-switches.md`: two old-name hits reworded (product name check).
- `CHANGELOG.md`: one entry under Unreleased, Changed.

## Open, and whose it is

Owner decision or owner account (the assistant cannot do these):
1. **Coupon gate first?** Plan 11 question 7 recommends no order before the plan 09 disc coupon result. Decide: wait, or accept a further revision.
2. **Board revision 8 scope** (plan 11 section 9, question 1: confirm the revision list). Plan 11 itself is approved as a plan; the board items it lists are not all closed.
3. **Name clearance O4** (plan 25): search EUIPO eSearch Plus, domains and similar marks, and name the result in the release record. Required before `hw-x.y.z`.
4. **Merge** `docs-led-data-bits` to `main` (PR). Process: the release record is committed on `main`.
5. **Release record** `docs/verification/releases/hw-x.y.z.md`, with the version the owner chooses. Drafting it is possible once item 1 is decided; the assistant does not set the version.
6. **Signed annotated tag** `hw-x.y.z` (plan 21 Q6 signing key, `hw-*` tag protection). Lightweight tags are refused.
7. **GitHub release** on that tag; `fab-release` then builds and publishes the orderable package.
8. **Order day** (plan 11 / bring-up procedure): U5 TPS3808G01DBVR stock (JLCPCB 1 of 2 on 2026-11-29; the 2026-12-18 check shows ok, re-check on the day), JLCPCB DFM, price, extended-part fee, ENIG choice, J1 fitting (A-7, not in plan 11).

Assistant work still open, not done this session:
- **Datasheet evidence**: 470 claims are `unverified`. The rule says only a human or a different agent may set `verified`. Each claim needs its quote read on the cited page. Large; not started.
- **Second sources**: TL3342 is a candidate; no alternate is approved for U9 (H4X), R22 (no Kelvin alternate), TVS2 and WS2812B-2020.
- **Radio certificates for the H4X** (FCC, IC, RED) name the module family only. Needed before any regulatory statement or production order (`docs/regulatory/technical-file/INDEX.md`).
- **Chip revision v1.1**: no firmware has been booted on the H4X.
- **Housing for the 58.5 mm board** (`mech/analysis/housing_params.py` still uses 53 mm values). Not started.
- **Firmware** for the WS2812B-2020-V6 timing (plan 10 gate 18). Not started. Not needed to order bare or assembled boards (plan 10 A3).
- **Bench and range tests** (TC-208, TC-210, TC-216, TC-217, antenna range).
- **Regulatory**: no test evidence; nothing is claimed.

## Hand-off

Changes above are uncommitted. Owner answers to items 1 to 3 unblock the release path. Commit and PR when asked.
