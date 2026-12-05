# Hand-off 2026-12-05 (5): plan 11 S1 item 7 done

Nothing committed (owner has not asked). Supersedes `2026-12-05-handoff-plan-11-s1-item-7.md` for "next".

## Observed
- Container suite (KiCad image, hash-pinned cp313 wheels from `scripts/requirements-fab*.txt`): profile r58, run WITHOUT the CI `-m "not r58r8"` filter: 716 passed, 1 skipped. Profile r58r8 with CI filter `-m "not r58"`: 703 passed, 1 skipped, 13 deselected. The earlier r58r8 run without the filter had 2 failures, both `r58`-marked tests: expected, not a defect.
- `test_kikit_reads_the_outline...` did not fail in this run (KiKit installed from the pinned file). The earlier failure was most likely a missing or wrong package; cause not confirmed.
- ruff check, ruff format --check on `scripts`: clean after fixing `scripts/kelvin_coupon.py` and `scripts/tests/test_kelvin_coupon.py` (line length, annotations, noqa with reason, `type: ignore` for container-only imports).
- mypy strict on `scripts`: no finding in the kelvin files. 22 other findings come from packages missing in the throw-away env (pytest, pint, jsonschema stubs) plus `scripts/tests/test_run_mutants.py:83` (arg-type, file unchanged in this work; not investigated).

## Not run
r58 profile with the exact CI filter; CI workflows; ruff and mypy on `hw/kicad/spike-gate/src/rev8_room.py` pass no policy (spike-gate is excluded; it has 25 ruff and 30 strict mypy findings, left as is); `footprint_filters_mismatch` and library parity (need the S2 symbol). No CHANGELOG entry (no user-visible change).

## Next
Owner gate G-K1 (coupon preview: `python3 scripts/kelvin_coupon.py <outdir>` in the KiCad container), then S2 = plan 13 S4. Owner items open: G-K1, two regulatory questions, HW-018 limits, whether to commit per step.
