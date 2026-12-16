# Plan 25 verification report: the rename to Lumnal (2026-12-16)

Branch `claude/tender-thompson-1nap0r` (PR #19). Environment: the owner's machine, KiCad 10.0.8, KiKit 1.8.1. Owner decisions: D98 and D99 (`docs/journal/2026-12-16-plan-25-s0b-approval.md`), D100 and D101 (`docs/journal/2026-12-16-plan-25-hash-approval.md`).

## Results

| TC | Check | Observed result |
|---|---|---|
| TC-321 | `check_product_name.py` | 0 findings, 0 stale allow entries; blocking step of the CI `docs` job |
| TC-322 | stored board changed in names only | `hw/kicad/tests/test_rename_geometry.py` passed against commit `d4cd48e` (tracks, vias, pads, nets and zones equal; every stored file equals the renamed file from before). Skips in a clone without that commit |
| TC-323 | gate results unchanged | before and after: strict ERC 0, strict DRC 5 tolerated findings, quality gate 35 of 35 (DQ-06 passes on the rename note in `two-layer-trial.md`) |
| TC-324 | board marking | identity tests pass; `scripts/fab.sh` dry run: stamp `lumnal 9403658`, all gates passed, fab check PASS, marked NOT-FOR-ORDER. No release tag build |
| TC-325 | firmware | CI `software` job passed on commit `d4cd48e` (twister and native_sim build with the new names). **Not run:** the `esp32c3_devkitm` target build and its size. No baseline pass counts were recorded |
| TC-326 | documents and concept wording | `test_concept_wording.py`, docs style, traceability and `build_diagrams.sh --check` pass |
| TC-327 | approved hashes | pass with D100 and D101 |
| TC-328 | packaging and lint | `reuse lint`, license map, `ruff check`, `ruff format --check`, `mypy scripts` pass |
| TC-329 | rename script and name map | `test_rename_product.py` passes |
| all | `pytest hw/kicad/tests scripts hw/sim mech` | 2187 passed, 4 skipped, 0 failed |

Baseline before S3 (commit `d4cd48e`): 2037 passed, 1 failed (`kikit` not installed), 3 skipped.

## Old names that stay (R5: search for `busy`)

- History: `docs/journal/`, `docs/reviews/`, `docs/plans/`, `docs/verification/reports/`, Accepted ADRs, the CHANGELOG, git tags.
- Old names held as data: `golden_hw.py`, `hw_set_identity.py`, `version_names.toml`, `path-map.tsv`, their tests, `rename_product.py`, DEV-010 and DEV-011.
- Until the repository is renamed (O3): repository URLs.
- The former-name statement: README, glossary, process section 9.
- Kept on purpose: the pinned reserve strip of the board text; the datasheet folder path and the deprecated variable `BUSY_LIGHT_DATASHEETS`.

Each live line has an entry with a reason in `scripts/product_name.toml`.

## Deviations from the plan and not run

- The netlist fixtures `board.net` and `board-generated.net` were regenerated with `hw/kicad/gen/run_full.sh` (their tests compare them with the generator).
- `run_meta.json` keeps the hashes of the routing run. They do not describe the stored files after the rename.
- Not run: a full `run_hand.sh`, `run_finish.sh` or `store_board.sh` run on a scratch copy (S3 item 6a); the FreeCAD model build; the `regulatory-check` skill (a search of `docs/regulatory/` found one name, in `board-traceability.md`, which was changed; no evidence was created).
- Name-only edits of approved texts are editorial (D98, O8). This report is the record; no version numbers were raised.
- Not renamed: the GitHub repository (O3) and the local folder.
- Not verified: that the name is free to use (O4). See `docs/journal/2026-12-16-lumnal-name-screening.md`.
