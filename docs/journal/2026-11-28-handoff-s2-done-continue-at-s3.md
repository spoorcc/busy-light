# Hand-off 2026-11-28: plan 08 S2 is done, continue at S3

Branch `ccr-fff92b31-b7kqlu` (draft PR #16). S2 is committed in five commits on the owner's request ("Commit and push", 2026-11-28): item 3 (6fe8146), item 4 (41df5ae), item 5 (3c1c588), item 6 (7d3e2a9), then this record commit.
**Update 2026-11-29:** item 3 below (C4/C32 paste) is closed; see `2026-11-29-handoff-c4c32-done-continue-at-s3.md`.
Read first: `docs/plans/08-p1-one-sided-board.md` section S, paragraph "S2 result" (values, differences, the open finding), then the S3 step.

## State
- Goal unchanged: fix CI and make P1 orderable with the round 58.5 mm board (ADR-0027), placed and routed by script, no gate loosened, no waiver added.
- Done (S2, items 3 to 6): `pcb_full` and the tools under `P1_PROFILE=r58` (with `P1=1`), profile stamp and guards, `pcb_ring` from `led_cells`, ring cases of the power check, `panel_tabs` r58 and the pad check, `scripts/pcb_edge_bbox.py`, `housing_params.PROFILE_R58`, markers `r46`/`r58`, two CI steps in `ci.yml` and `fab-release.yml`, ruff and strict mypy on `led_cells.py` in the python-tools job.
- Container suite (spike-gate, `GATE_NET=tests/data/gate.net`): default profile `-m "not r58"` 705 passed, 1 skipped, 3 xfailed; `P1_PROFILE=r58 -m "not r46"` 646 passed, 1 skipped, 0 failed (S1: 646, 1, 3). Host root pytest: 344 passed, 1 failed (`scripts/tests/test_fab_check.py::test_must_place_parts_are_on_board_p1`, baseline). Lint, `reuse lint`, `check_license_map.py`, `check_traceability.py` (286 items, 0 errors) and `check_docs_style.py`: pass. GitHub CI is not read; it stays red until S6a stores the new board.
- Default profile is still `r46`. Nothing of the S2 code has run a real placement: every r58 board of S2 is one annealing iteration.

## Next: S3 (R2a placement), then S4 to S6c
1. S3 starts after the LED stand-in footprint is compared with the vendor drawing of the 2020 part, or that comparison is listed as not done (the plus-minus 0.1 mm perturbation test passes). Command of section R at `PLACE_RULE_PEN` 40, 300, 3000, four placements in parallel, `P1_PROFILE=r58 P1=1` as prefix; only a placement with 0 overlap and 0 missed rules goes on; report `docs/verification/reports/p1-placement-r58.md` (J1-side figures first: TVS4 has 9.5 mm2 of legal room).
2. **Measure the default annealing time under `r58` first.** `test_lib_tables` had to use one iteration because the default run (16 seeds of 160000 iterations, 69 movable parts) was still running after 10 minutes of CPU. The S3 batch needs that number for its time plan.
3. **Open owner item, found in S2 (decide at S4, before R4a):** the two do-not-populate spares C4 and C32 have no solder paste on purpose (HW-008) and so differ from the library footprint; KiCad reports two `lib_footprint_mismatch` findings, which has no waiver in `known-open-violations.json`. A fresh r46 P1 build has the same two; the stored `board-p1` does not. Options: waiver of two findings (owner file), or a derived paste-free footprint in the CUSTOM library like `derive_u9_footprint` (changes the footprint name against the schematic and `pcb_check.compare`). Recommendation: the derived footprint, because it keeps the gate strict and needs no waiver; present it to the owner with the situation and consequences, one question.
4. The ring-angle parity noise is fixed (`quantise_deg`); if a new generator path sets a footprint angle, it must go through `orient` or `quantise_deg`.

## How to run (cloud session)
- Docker: the daemon was up. Scratch wrapper (not in the repo; recreate from `hw/kicad/spike-gate/run_in_kicad.sh`): `KC_PYTHONPATH=<pylib> KC_MOUNT=<scratch> GATE_NET=tests/data/gate.net sh run_in_kicad.sh <command>` from `hw/kicad/spike-gate`. The pylib needs kiutils, pytest, pyyaml, numpy, scipy and **kikit 1.8.1** (`pip install --target <pylib> ...`; without kikit `test_panel_tabs_keep_3_mm_from_every_capacitor` fails).
- Step 1: `python3 -m pytest -q -rsx -p no:cacheprovider -m "not r58" tests`; step 2: `P1_PROFILE=r58 python3 -m pytest -q -rsx -p no:cacheprovider -m "not r46" tests` (about 5 minutes each; two in parallel work).
- Do not stop containers with a blanket `docker kill`: stop only your own by id. A `timeout` around the wrapper does not stop the container; stop it by id.
- Lint: `ruff check`, `ruff format --check` on `scripts hw/sim/scripts mech/analysis hw/kicad/spike-gate/src/led_cells.py`; `ruff check .`; `MYPYPATH=hw/kicad/spike-gate/src mypy --strict --follow-imports=silent hw/kicad/spike-gate/src/led_cells.py hw/sim/scripts/dc_bias_caps.py`; `mypy scripts`.
- Commit only when asked (CLAUDE.md rule 14; the Stop hook asks). The red-run outputs of S2 are summarised in the commit messages; the raw files were in a session scratch folder that is not kept.

## Watch
- Stop rule: a failing geometry test whose fix needs an ADR or Approved-requirement value, or a third failed fix, stops the work and the owner decides. The light-edge gate has no margin (0.0007): any change of the wall face (8.360) needs a re-run; below 0.90 stop.
- Thin spots: TVS4 9.5 mm2 near J1; cap-to-cap copper room not pre-tested (S4); LED stand-in not compared with the vendor drawing (S3 gate); `RingR58` takes about 2.5 minutes of the r58 step.
- Owner items still open: HW-001 and HW-005 amendment texts, SYS-001/028/032 texts, LED current basis (gate d), housing hook and post azimuths (plan 05 revision), antenna range test (SYS-038), ADR-0026, plan 09 gate O0 to O8, plan 08 approval, and the C4/C32 paste decision above. The board is not an order candidate before those. Owner working style: one question at a time, with the situation, the consequences and a recommendation.
