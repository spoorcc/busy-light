# Plan 20 refactor: step records (one board, version-free names)

- **Plan:** `docs/plans/20-version-free-names-one-board.md` (Approved 2026-12-07, owner decisions D18 to D24)
- **Purpose:** evidence for each step of plan 20 (section 4.6). Each section names the record, the tool versions, the golden compare result and the test-id map of the step.
- **Golden tool:** `scripts/golden_hw.py`, frozen from S0 to S3. Records are build output in `build/golden-20-<step>` (not committed); the test-id maps are committed in `docs/verification/reports/plan-20/`.

## S0 Tooling and baseline (2026-12-07)

Tree: `17b4da9` plus the S0 changes (record identity `17b4da9-dirty`; the S0 changes touch no product code).

Environment (`build/venv-golden`, created with `--system-site-packages`):
- Python 3.14.10 with pcbnew 10.0.8 from the system site packages;
- pytest 9.2.0, KiKit 1.8.1, kiutils 1.4.8, installed by version, because the hashed pins of `scripts/requirements-fab.txt` are for CPython 3.13;
- kicad-cli 10.0.8;
- FreeCAD from the `freecad` command (`/usr/bin/freecad`).

Record `build/golden-20-s0`: 47 items, none NOT RUN, every `*.exit` item 0 (`layout_full`, `pcb_full`, `write_dru`, `pcb_finish`, `layout_check`, `power_check`, `ci_mech`, `fab`, `ci_hw`). Record time 8 min 50 s.

| Item | Baseline |
|------|----------|
| `pytest.root` | 882 passed, 1 warning, 10 subtests passed (875 collected ids) |
| `pytest.hw` (default step, `-m "not r58"`) | 758 passed, 1 skipped, 19 deselected (759 ids) |
| `pytest.hw-r58` (second CI step, `P1_PROFILE=r58`, `-m "not r58r8"`) | 727 passed, 1 skipped, 50 deselected (728 ids) |
| skips (both hardware steps) | `tests/test_run_pcb_jar.py`: FREEROUTING_JAR not set |
| `fab/` | `fab_p1.sh` exit 0: `fab_check` RESULT PASS, 118 assembled refs, panel 58.50 x 72.46 mm |

Counts of plan 20 section 2, reproduced:
- `python3 -I scripts/profile_scope.py --all`: 94 functions or lambdas, 39 reads; the default listing (F3 meanings, refusal and tools left out): 89 functions or lambdas, 35 reads.
- Hardware tests collected: 778 (759 + 19 `r58`; 728 + 50 `r58r8`).

CI baseline (run 47855630965 on `17b4da9`, green): job `hardware` 10 min 43 s, with the two hardware test steps (S1b records the time after the second step is removed).

Determinism of the tool: a second record of the same tree (`build/golden-20-s0b`) compared with the first: **47 of 47 items EQUAL**, compare exit 0 (the three id items EQUAL with an empty map).

Not run: the firmware build (no `west` on this host), actionlint (not installed).
