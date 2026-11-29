# Hand-off 2026-11-29: C4/C32 paste finding is fixed, continue at S3

Branch `ccr-fff92b31-b7kqlu` (draft PR #16). The fix is committed in `df53940` (on top of `c4eab01`, the S2 closing commit) at the owner's request ("Commit and push", 2026-11-29); this record is the commit after it.
This record replaces item 3 of `2026-11-28-handoff-s2-done-continue-at-s3.md` (the open C4/C32 owner item). The rest of that record is still valid: read it, then `docs/plans/08-p1-one-sided-board.md` section S ("S2 result", then the S3 step).

## What changed (`df53940`)
- `hw/kicad/spike-gate/src/pcb_full.py` (`set_p1_fields`): C4 and C32 get `SetLocalSolderPasteMarginRatio(-1.0)` (footprint-level paste override, aperture of size zero); the pad layer sets stay as in the library. Before, the paste layers were taken off the pads, and KiCad 10.0.8 reported `lib_footprint_mismatch` for that.
- Tests: `test_pcb_full.py::P1Board::test_dnp_spares_have_no_solder_paste` rewritten (override set; pad layers and pad overrides as in the library; effective aperture zero); new `test_bottom_paste_gerber_is_empty` in `P1Board` (r46) and `R58Board` (`test_pcb_full_r58.py`), using `fab_check.gerber_operations` on a `kicad-cli` Gerber export; `test_lib_tables.py::Pcb::test_drc_reports_no_library_finding` no longer allows any ref. Red first (both tests red on the old code, r58 DRC test showed the two findings); the two Gerber tests fail on a mutant without the override (4 bottom paste operations).
- Docs: `docs/plans/08-p1-one-sided-board.md` (S2 result, finding bullet: now "C4 and C32 (decided 2026-11-29 ...)" with the experiment and the tests), `CHANGELOG.md` (the S2 entry: "Open" sentence replaced).
- Decision record: the owner asked to apply the recommendation in the working session of 2026-11-29. No ADR (one property per instance, reversible in one line). No waiver, no `known-open-violations.json` change, no derived footprint, no schematic change.

## Evidence (container, KiCad 10.0.8 image of `run_in_kicad.sh`, `GATE_NET=tests/data/gate.net`)
- Experiment (scratch, not kept): paste layers off the pads = reported; footprint-level ratio -100 % or margin -1 mm, pad-level ratio, derived paste-free footprint = not reported; DNP attribute alone keeps the paste in the Gerber.
- Suite: default profile `-m "not r58"` **706 passed**, 1 skipped, 3 xfailed (S2: 705); `P1_PROFILE=r58 P1=1 -m "not r46"` **647 passed**, 1 skipped, 0 failed (S2: 646).
- Host: `ruff check .`, `ruff format --check` (scripts, hw/sim/scripts, mech/analysis, led_cells.py), `mypy scripts`, `reuse lint`, `check_license_map.py`, `check_traceability.py` (286 items, 0 errors), `check_docs_style.py`: pass. Strict mypy on `led_cells.py` and the host root pytest were not re-run (no change in those files).
- **Not checked:** how the KiCad GUI shows -100 %; that KiCad ignores paste overrides in the parity check is observed on 10.0.8, not documented (the tests catch a change). GitHub CI is not read; it stays red until S6a stores the new board. No real placement has run (S3).

## Next: S3 (R2a placement), then S4 to S6c
Unchanged from the S2 hand-off, items 1, 2 and 4:
1. S3 starts after the LED stand-in footprint is compared with the vendor drawing of the 2020 part, or that comparison is listed as not done. Command of section R at `PLACE_RULE_PEN` 40, 300, 3000, four placements in parallel, `P1_PROFILE=r58 P1=1` as prefix; only a placement with 0 overlap and 0 missed rules goes on; report `docs/verification/reports/p1-placement-r58.md` (J1-side figures first: TVS4 has 9.5 mm2 of legal room).
2. **Measure the default annealing time under `r58` first** (16 seeds of 160000 iterations, 69 movable parts; it ran over 10 minutes of CPU in S2). The S3 batch needs it for its time plan.
3. Ring angles: a new generator path that sets a footprint angle must go through `orient` or `quantise_deg`.

## How to run (cloud session)
- The Docker daemon was **not** running at the start of this session: `dockerd` in the background (log in the scratch folder) brought it up; the image `kicad/kicad:10.0` was still present.
- Scratch wrapper (not in the repo; recreate from `hw/kicad/spike-gate/run_in_kicad.sh`): `KC_PYTHONPATH=<pylib> KC_MOUNT=<scratch> GATE_NET=tests/data/gate.net sh run_in_kicad.sh <command>` from `hw/kicad/spike-gate`. The pylib needs kiutils, pytest, pyyaml, numpy, scipy and **kikit 1.8.1** (`pip install --target <pylib> ...`). The pylib of an earlier session scratch folder was reused read-only; it may be gone.
- Step 1: `python3 -m pytest -q -rsx -p no:cacheprovider -m "not r58" tests`; step 2: `P1_PROFILE=r58 P1=1 python3 -m pytest -q -rsx -p no:cacheprovider -m "not r46" tests` (about 4 minutes each; two in parallel work).
- Do not stop containers with a blanket `docker kill`: stop only your own by id.
- Lint: `ruff check .`, `ruff format --check scripts hw/sim/scripts mech/analysis hw/kicad/spike-gate/src/led_cells.py`; `MYPYPATH=hw/kicad/spike-gate/src mypy --strict --follow-imports=silent hw/kicad/spike-gate/src/led_cells.py hw/sim/scripts/dc_bias_caps.py`; `mypy scripts`. Do not run `ruff check` on `hw/kicad/spike-gate` directly: the project config excludes it (2804 findings otherwise).

## Watch
- Stop rule and thin spots as in the S2 hand-off (light-edge gate margin 0.0007; TVS4 9.5 mm2; cap-to-cap copper room not pre-tested (S4); LED stand-in not compared with the vendor drawing; `RingR58` about 2.5 minutes of the r58 step).
- Owner items still open: HW-001 and HW-005 amendment texts, SYS-001/028/032 texts, LED current basis (gate d), housing hook and post azimuths (plan 05 revision), antenna range test (SYS-038), ADR-0026, plan 09 gate O0 to O8, plan 08 approval. **The C4/C32 paste decision is closed.** The board is not an order candidate before those. Owner working style: one question at a time, with the situation, the consequences and a recommendation.
