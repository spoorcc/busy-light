# Hand-off 2026-12-05 (7): plan 11 S2 = plan 13 S4, sub-steps 2 to 4 done (not committed)

Nothing committed (owner commits when asked). Supersedes `2026-12-05-handoff-plan-11-s2-step-1-done.md` for "next".

## Done
- `hw/kicad/spike-gate/src/layout_full.py`: profile-dependent tables. Under `r58r8` the 20 gate parts and their 10 nets are gone; new R28, C55, C56, C59, TP8 to TP12, four-pin R22 (box symbol `R_SHUNT_KELVIN` from `custom_fp.R22_KELVIN_PINS`), R_ILIM1 16.2k 0.1 %; GPIO3, GPIO10, GPIO20, GPIO21 carry no-connect flags. The `r58` sheet built with the new code is byte-identical to the one built from `HEAD`.
- `src/pcb_rules.py`, `src/pcb_full.py`: per-profile `pin_ties`, `blocks`, `twins`, `net_weight`, `star`, `silk_waiver_refs`, `layout_rules` (15), `input_path_rules` (6, U6 at 4.0). 21 rules in all.
- `tests/data/full-r58r8.net` regenerated in the KiCad container (133 parts, 70 named nets). Strict ERC 0 findings, drawn nets equal the intent table, build is deterministic.
- Tests: new `test_layout_full_r58r8.py` (22), `test_pcb_r58r8.py` (4), 6 new in `test_profile_rules.py`; "copy until S2" tests replaced; gate-specific tests marked `r58`; `tests/netlist_path.py` puts `src` on `sys.path` (single-file runs failed without it).
- Log: `docs/verification/reports/p1-rev8-implementation.md` section S2.

## Results (host, one file per process)
`P1_PROFILE=r58r8 -m "not r58"`: every file passes after the fixes listed in the log (a file whose tests are all deselected shows `TIMEOUT/none` in my loop; that is pytest exit 5, not a timeout). `r58` default profile: the run finished: every file passes or is deselected; `test_board_p1.py` has 1 failure (`test_panel_tabs_keep_3_mm_from_every_capacitor`), which also fails at the start of this session before any edit.

## Choices to confirm or change (assistant's)
1. Sub-steps 2 and 3 were done in one pass. Commit split A (tables, gate removed) and B (new parts) is not cleanly separable from the diff now; one commit per sub-step pair is the simple option.
2. Coordinates of the new parts: `layout_full._PLACE_REV8` and the TP code in `_build` (see the log).
3. R22 symbol name `R_SHUNT_KELVIN` (box, pins 1 and 3 left, 2 and 4 right).

## Next
Sub-step 5: `scripts/fab_check.py` per-profile `ILIM_REFS`, `ILIM_VALUES`, `MUST_PLACE` (R28 not in it, with a test) and `scripts/tests/test_fab_check.py`; `sourcing.py` entry for R_ILIM1 16.2 kohm with evidence; annex C of plan 13 (freeze or rewrite each gate file); the temp-copy case in `scripts/test_check_part_evidence.py`. Sub-step 6: `scripts/hwq/policy/busy-light-p1.json` with a test that every name exists in its netlist. Sub-step 7: CHANGELOG only if user-visible, `python3 -I scripts/check_traceability.py`.

## Not run
Container test suite, CI, DRC of the Kelvin footprint on a full board, library parity of the new symbol and footprint pair (`footprint_filters_mismatch`), sub-steps 5 to 7. mypy and ruff do not cover `hw/kicad/spike-gate/src`.
