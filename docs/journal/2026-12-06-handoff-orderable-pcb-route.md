# Hand-off 2026-12-06 (9): committed S2, route to an orderable PCB

Supersedes `2026-12-06-handoff-plan-11-s2-steps-5-7-done.md` for "next". Branch `ccr-fff92b31-b7kqlu` (draft PR 17), pushed. Commits: `bdfce2b` (S2 sub-steps 1 to 4), `23400a9` (sub-steps 5 to 7). Owner goal: an orderable PCB today.

## State
Plan 11 S0, S1, S2 done (S2 = plan 13 S4). Host tests pass per file; container suite and CI not seen green for these commits (CI queued at push time). The stored board `board-p1` is still `r58` (144 parts). Nothing in `r58r8` is a board yet: only netlist, sheet, rules and tables.

## Remaining to a stored, orderable board (plan 11 section 7)
- **S3** new checks and stitcher code (`copper_checks`, exit codes, `pcb_pick` key, `MULTI_VIA`, `+3V3` pad exclusion, TP label and spacing test, `scripts/layout_gate.py` new), tests first.
- **S4** placement under `r58r8`: 16 seeds, penalty 3000, 21 of 21 rules, 0 overlap. Wall time: hours (annealing, 4 in parallel).
- **S5** route, stitch, finish (`run_best.sh`, Freerouting 2.5.0, Java 25), at most four batches of four runs, 5 h wall-time budget, 3 GB free disk (`df` first). The plan's own history: 4 batches and 187 minutes on the stored board.
- **S6** flip the default to `r58r8`, store the board, delete the old profile, frozen gate files and second CI step, regenerate the package, repeat the sourcing check, goldfish pass, README refresh, `order-readiness-p1.md`.
- **Order package**: `scripts/fab_p1.sh`, `fab_check.py`, `fab-release` workflow.

Honest estimate: S3 to S6 is more than one day of wall time if routing needs more than one batch. It is possible only if S3 is small and every batch succeeds first time. The assistant cannot shorten the placement and routing runs.

## Owner items that can block an order (none decided by the assistant)
1. **R_ILIM1 16.2 kohm: LCSC number and stock** (RV-024 OB-8). `fab_check` fails an order package without one, unless the owner waives it.
2. **`hw/evidence/parts/sw-b3u-1000p.yaml` does not parse** (line 84); five evidence tests fail. Needs a fix before CI can be green (assistant can fix on request).
3. Plan 13 readiness passes 8 and 9 are NO-GO; regulatory R1 and R2 open; G-K1 skipped by the owner (risk accepted in writing).
4. Policy file `busy-light-p1-r58r8.json` is provisional; owner reads it.
5. Pre-existing host failure under `r58`: `test_board_p1.py::test_panel_tabs_keep_3_mm_from_every_capacitor`.

## Tool notes
Host tests: pytest wheels in the old scratchpad (`pip install --target` recipe in `2026-12-05-handoff-plan-11-s2-step-1-done.md`), `PYTHONPATH=<dir>`, one test file per process (a single-process run hangs), `-m "not r58"` under `P1_PROFILE=r58r8`, `-m "not r58r8"` under `r58`. Netlist and board builds need the KiCad container (`hw/kicad/spike-gate/run_in_kicad.sh`, `KC_MOUNT`, `KC_PYTHONPATH`). Use `\cp -f`. Commit only when asked.
