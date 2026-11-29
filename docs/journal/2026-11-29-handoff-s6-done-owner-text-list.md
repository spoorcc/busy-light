# Hand-off 2026-11-29: plan 08 S6a, S6b and S6c are done; list of requirement texts for the owner

Branch `ccr-fff92b31-b7kqlu` (draft PR #16). Commits of this session, in order: `0f999ea` (owner approves plan 08, go for S6a), `f9188db` (S6a: board stored, default r58, readers), `a207e5d` (S6c: records, images, README), `8cf8f8b` (CI fix: `ci_hw.sh` skips test data), `4bb9d9d` (S6b: r46 deleted). The silkscreen text of the stored board is `P1 0f999ea` (the commit before the board commit).

## State
- **Board:** `hw/kicad/spike-gate/board-p1/` is the round 58.5 mm board (routing batch c4 run 3, seed 39). R4 (a) to (f) pass on the stored files (`docs/verification/reports/p1-board.md`). Not an order candidate: owner items below, no bench, no housing fit, no antenna range test, no JLCPCB DFM check.
- **Suites (local):** spike-gate container suite 667 passed (one run, no marker), host root `pytest` 344 passed, `ruff`, `mypy`, `reuse lint`, traceability, docs style pass. Report of the deletion: `docs/verification/reports/p1-r46-removal.md` (81 test IDs deleted, 7 rewritten, r58 build byte-identical before and after).
- **GitHub CI:** on `8cf8f8b` `hardware`, `fab-release` (so the order package of the stored board builds with all gates), `mechanical`, `software` and `docs` passed; `python-tools` failed on `ruff` (E501 in `test_ci_hw_script.py`), fixed in `4bb9d9d`. The CI result of `4bb9d9d` is read from GitHub in the next session if no event arrived (state it as NOT READ otherwise).
- **Found on the way (recorded in the reports):** the finisher shortens the identification to `P1 0f999ea` (no room for "busy-light "); `ci_hw.sh` took a frozen test board for a stored board (fixed); one note in schematic part 1 still calls the TPS3840DL40 a candidate while U5 is the TPS3808G01 (generator not changed).
- **Decisions of this step that the owner did not make (reversible):** the plan 09 button analysis reads a frozen copy of the 46 mm board (`tests/data/board-p1-r46.kicad_pcb`) until plan 09 revision 10; the MECH key table, the `"tab_r": null` stamp and `DEFAULT_PROFILE` stay in the tools (named in `p1-r46-removal.md`).

## Requirement texts for the owner to approve (the owner answered "after S6c" on 2026-11-29)
The assistant approves none of them. Evidence is the stored board (strict DRC, 22 rules, power check) and computed geometry; nothing is measured.

| # | Text | Where | What the stored board shows | Recommendation |
|---|------|-------|-----------------------------|----------------|
| 1 | HW-001 LED layout (draft amendment 2026-11-28) | `docs/requirements/hw.md` line 13 | 32 ring LEDs in two arcs of 16 (pitch 8.733 degrees, ring R 26.0 mm), 4 centre LEDs at R 6.4 mm; the old text (16 LEDs, 22.5 degrees) is contradicted | Approve as drafted |
| 2 | HW-005 antenna keep-out (draft amendment 2026-11-28) | `hw.md` line 77 | strip free of copper and parts on every layer (DRC 0 findings); end LEDs D16 and D17 are 2.40 mm (courtyard) to 2.95 mm (body) from the strip, inside the vendor 15 mm area, so "no LED inside" is not met; the text already says so | Approve; the range test (SYS-038, RISK-011) decides; DEV-004 stays open |
| 3 | SYS-001 status indicator (Draft) | `docs/requirements/system.md` | 32 + 4 LEDs as in the board; brightness as a ring total (1600 mcd, about 50 mcd per ring LED) is a working value and depends on the LED current basis (owner gate (d): 540 mA or about 1.3 A at full white, no figure verified) | Approve the LED count, keep the brightness numbers in brackets |
| 4 | SYS-028 largest dimension (Draft) | `system.md` | the statement still reads [53] mm with a tolerance of [plus or minus 5] mm and the acceptance criterion 48 to 65 mm, while its amendments say a limit of 66 mm and the housing is 65.5 mm: **the text contradicts its own amendment** | Fold the amendment into the statement and the criterion before approving (limit 66 mm, housing [65.5] mm) |
| 5 | SYS-032 level display (Draft) | `system.md` | 32 ring LEDs, steps of 3.1 %, fill along the arcs across the two gaps (order of SYS-047) | Approve |
| 6 | HW-010 amendments of ADR-0023, ADR-0024 and ADR-0025 (text "for the owner to confirm"), with the R26 and R27 fault rows | `hw.md` (HW-010 amendments) and the Draft addition to TC-210 step 8 in `docs/verification/test-cases-hw-mech.md` | U5 TPS3808G01, R6 100 k, R26 910 k, R27 100 k, C33, C34, R_ILIM3 54.9 k are on the board; the gate logic is checked on the netlist, the hold-off window, the dip restart and the stuck-high output are not measured (TC-210 not run) | Approve; DEV-008 stays open until all texts here are decided |

Other owner items, unchanged by this session: LED current basis (gate d), housing hook and post azimuths (plan 05 revision), antenna range test (SYS-038), ADR-0026 (centre button), plan 09 gate O0 to O8, the thin spots of `p1-board.md` (items_not_allowed at its maximum, light-edge gate with no margin, input-path proximity limits are analyst values).

## Next
1. Read the CI of `4bb9d9d` (PR #16 checks) and fix a red job from its log.
2. The owner decides the table above (one question at a time, with the situation and a recommendation); then update the requirement statuses and DEV-008, run `check_traceability.py`.
3. Plan 05 revision (housing generators still make the 53 mm housing), plan 09 revision 10 (centre button on the round board, repoints `button_zone.py`), the range test, the bench steps.

## Update, later the same day: the six texts are decided
The owner took the six texts one question at a time (`docs/journal/2026-11-29-owner-decisions-requirement-texts.md`): SYS-028 and MECH-001 folded to 48 to 66 mm with the design value [65.5] mm and SYS-028 approved; NEED-014 restated ("close to the tennis ball"); HW-001, HW-005 (folded), SYS-001 and SYS-032 approved; the HW-010 amendments confirmed with open order conditions (goldfish review of the final gate text, TC-210, Yageo RT drift deviation record). SYS-047 and DEV-008 stay open. Table rows 1 to 6 above are history. Next: the CI of the pushed head (read from GitHub), commit of these text changes when the owner asks, plan 05 and plan 09 revisions.
