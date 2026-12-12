# Hand-off 2026-12-05 (6): plan 11 S2 = plan 13 S4, sub-step 1 done

Nothing committed (owner commits per step, when asked). Supersedes `2026-12-05-handoff-plan-11-s1-item-7-done.md` for "next".

## Decided (owner, `2026-12-05-owner-decisions-s2-start.md`)
G-K1 skipped (risk accepted in writing); S2 may start; commit per step; one-pin nets stay unnamed (a test records it).

## Done
- Work package: `2026-12-05-s2-draft-work-package.md` (seven sub-steps, tests first).
- Sub-step 1: `hw/kicad/spike-gate/tests/test_rev8_counts.py`, red (5 failed, 1 passed) for the intended reason. Logged in `docs/verification/reports/p1-rev8-implementation.md` (section S2).

## Next: sub-step 2 and 3
`src/layout_full.py` draws the gate for every profile (`_build`, lines about 518-583, 678-721, 786-798; tables `_STATIC_PARTS`, `build_parts`, `PLACE`, `TEXT`, `BOXES`, `SHEET` are module-level and chosen at import from `P1_PROFILE`). Make them profile-dependent, remove the 20 gate parts and 10 nets from `r58r8` only, then add R28, C55, C56, C59, TP8-TP12, four-pin R22 (symbol from `R22_KELVIN_PINS` in `custom_fp.py`) and R_ILIM1 16.2 kohm. Coordinates of the new parts are not in the plan: choose and record. Also `pcb_full.layout_rules`, `input_path_rules`, `pcb_rules.pin_ties`, `blocks`, `TWINS`, `SILK_WAIVER_REFS`; replace the "copy until S2" tests in `test_profile_rules.py:52` and `test_rev8_profile.py:64`. Proposed split: commit A = tables split and gate removed, commit B = new parts. Regenerate `full-r58r8.net` only after both (container: `hw/kicad/spike-gate/run_in_kicad.sh`; `r58` must stay 144 parts and 78 named nets).

## Tool notes
Host has no pytest. Pinned test wheels (cp313) install with `pip install --target <dir> --python-version 3.13 --implementation cp --abi cp313 --platform manylinux2014_x86_64 --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64 --only-binary=:all: --no-deps --require-hashes -r scripts/requirements-fab-test.txt`, then `PYTHONPATH=<dir> python3 -m pytest`. `requirements-fab.txt` has `commentjson` (sdist only), so it needs the container route. Container image has no pip. Docker daemon runs.

## Not run
Sub-steps 2-7, container suite, ERC, library parity, CI.
