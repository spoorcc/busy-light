# Hand-off 2026-12-06 (8): plan 11 S2 = plan 13 S4, sub-steps 5 to 7 done (not committed)

Nothing committed (owner commits when asked). Supersedes `2026-12-05-handoff-plan-11-s2-steps-2-4-done.md` for "next". The owner answered "Follow your recommendation" to the three choices there: they stand (sub-steps 2 and 3 in one pass, coordinates of `_PLACE_REV8`, symbol name `R_SHUNT_KELVIN`).

## Done in this step
- `scripts/fab_check.py`: `ilim_values`, `must_place`, `run_checks(profile)`, `--profile`; tests in `scripts/tests/test_fab_check.py` (39 passed).
- `sourcing.py` entry for 16.2k 0.1 % (Yageo RT0603BRD0716K2L), LCSC C728583 (found later on 2026-12-06; stock not shown on the pages, open check).
- Temp-copy cases in `scripts/test_check_part_evidence.py`.
- Frozen headers on the gate-only files and `tests/test_frozen_gate_files.py`.
- `scripts/hwq/policy/busy-light-p1-r58r8.json` and `scripts/tests/test_hwq_policy_r58r8.py`.
- Log (section S2, sub-steps 5 and 6), CHANGELOG entry.

## Open for the owner
1. **R_ILIM1 16.2 kohm: stock** (RV-024 OB-8). The LCSC number C728583 is in `sourcing.py` (Extended part); stock and price were not shown on the pages read.
2. **`hw/evidence/parts/sw-b3u-1000p.yaml` does not parse** (line 84, column 156, from commit 9aff5ed). Five tests of `test_check_part_evidence.py` fail because of it. Not touched.
3. The policy file `busy-light-p1-r58r8.json` is provisional; the owner reads it.
4. Commit split (when asked): one commit for sub-steps 1 to 4 (generator, tables, netlist, tests) and one for 5 to 7 (tools, policy, records) is the simple option.

## Not run
Library parity and DRC of the Kelvin footprint, container suite, CI, `check_docs_style.py` (no user text changed). mypy and ruff do not cover `hw/kicad/spike-gate/src`.

## Next
Plan 11 S3 onward only on the owner's word (see plan 11). S6 swaps the stored board and netlist and deletes the frozen gate files on the owner's word.
