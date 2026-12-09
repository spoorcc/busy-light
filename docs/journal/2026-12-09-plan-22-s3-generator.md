# 2026-12-09: plan 22 S3, generator fixes and two-layer tools (part 1)

Continues `docs/journal/2026-12-09-plan-22-s2b-esd-array.md`. Plan: `docs/plans/22-blocking-hardware-gate.md` S3 and section 5.1.
This commit holds the generator side of items 1 to 4, 6, 9, 10, 11 and the generator side of item 8. Not in it: item 5 (USB pair
router), item 7 (silkscreen), the checker side of item 8 (profile names in `scripts/`), items 12 and 13 (criteria file, dry run).

## What was done (each with tests written first or in the same change)
- Item 1 (DQ-01): `pcb_full.write_project` states every DRC key of `scripts/hwq/rules/drc_severity_keys.txt` (62, kept as the literal
  `pcb_rules.DRC_SEVERITY_KEYS`, test against the file) and the ERC keys as `error`.
- Item 2 (DQ-02, DQ-03): `MIN_VIA_DIA` 0.6, `ANNULAR` 0.15, `HOLE_TO_HOLE` 0.45; `FLOOR` literals equal `thresholds._floors()` through the key
  map of the plan (`test_floor_equals_thresholds`); project `min_silk_clearance` 0.15, `min_text_height` 1.0, `min_text_thickness` 0.15; DRU rules
  `board_via`, `board_annular`, `board_hole_to_hole`; `write_dru` has no `severity ignore` rule and no silk waiver (DEV-006 is Withdrawn);
  `SPIKE_PROFILE` set stops the import with exit 2. J1 hole-to-hole (A5) is **not measured yet** (item 7 area).
- Item 3 (RQ-02, RQ-03): `pcb_rules.octilinear`, `corners_ok`, `anchor_ends` (pure functions); `Fixer.commit` (the ring cells and every clean-up route)
  reaches the off-grid pad centres by moving the first and last corner, so every segment stays on the 45 degree grid; the stitcher lays
  45 degree tracks (`route_pts`, dogleg first leg on a 45 degree direction); `pcb_dsn.add_snap_angle` writes `(snap_angle fortyfive_degree)` into the DSN.
  The measured ring cells caused 34 of the 50 RQ-02 and RQ-03 findings (A2), so `commit` is the main change.
- Item 4 (RQ-01, RQ-04): `pcb_fix.merge_collinear`, `smooth_width_steps` (a chain between pads, vias and branches gets one width: the widest on a
  net with a current-based width, else the narrowest) and the clean-up step `tidy_tracks` after `centre_ends` (kept only when the DRC findings do not rise).
  The tests check the result with `rq01` and `rq04` of `scripts/hwq`.
- Item 6: `NET_WIDTH` VBUS and VBUS_IC 0.65 mm; `test_vbus_width_at_least_ipc` (0.635 mm at 1.72 A, 10 K).
- Item 8 (generator side): `pcb_dsn.hide_ring_plane_pads` hides the ring +5V pads only with an In2 +5V zone; `run_pcb.sh` sets `RING=0` on two layers;
  `pcb_stitch.main` takes GND only on two layers (`pcb_rules.plane_net_order(layers)`); `pcb_fix.auto` and `run_finish.sh` take `stitched-<n>l` from the board's layer
  count; `pcb_power_check` and `pcb_layout_check` have a two-layer mode (`mode`, `planes: not_applicable`; the `vias` row is `not_applicable: no +5V plane`, outside `missing` and `copper_failed`).
- Item 9: `gnd_coverage.py` (`fraction`, `islands`, `usb_pair_over_gnd`); points inside a pad or via of the pair are skipped (the pour has a clearance hole there).
- Item 10: `pcb_pick.py` has the new key order, argparse (`out` positional, `--full`, `--policy`, `--known-open`, `--layers`, `runs` `nargs="+"`), the gate call of the
  plan and the exit rule; `run_best.sh` passes the options (`PICK_POLICY`, `PICK_KNOWN_OPEN` can override the files).
- Item 11: `test_fixed_parts.py` and `golden_fixtures.diff_fixed` (0.01 mm and 0.01 degree); the stored board and a generated board equal the golden record.

## Deviations from the plan text
1. **The waiver profiles (`placed-2l`, `routed-2l`, `stitched-2l` in `known-open-violations.json`) are not in this commit.** The file is controlled:
   `scripts/tests/test_hwq_approved_hashes.py` fails when it changes without a new owner approval. They go in the G3 commit with the criteria file and the hashes.
2. **The stored board keeps 0.6 mm VBUS and VBUS_IC until S5.** `pcb_rules.STORED_NET_WIDTH` and `net_width_for` give `pcb_power_check` and
   `test_stored_board` the old width on a board that still has U6 (the same switch as `pcb_layout_check.rules_for`). S5 to-do: delete both.
3. **A1 is not shown.** `test_freerouting_snap.py` routes a one-net board with the pinned jar: the router lays 45 degree segments with and without the
   statement on that board, so the test shows only that the output is on the grid. `pcb_fix.octilinear_pass` is **not written**; it is decided from the
   four-layer dry run (item 13).
4. The plan text says the J1 ties are on B.Cu for both legs. The J1 pad geometry (GCT USB4085: A6 (2.55, 0), A7 (3.4, 0), B7 (2.55, 1.35), B6 (3.4, 1.35)) makes the
   A6 to B6 and A7 to B7 ties cross, so they cannot both lie on one layer; item 5 is open for that reason (owner decision needed).
5. `Fixer.commit` splits the path into runs per layer and anchors each run; a path whose ends are too close for that falls back to the old end replacement.

## Evidence
- Hardware suite on a snapshot of this state (HEAD plus the working diff): 868 passed, 1 skipped (jar: the jar test runs only where `FREEROUTING_JAR` or the
  default jar path exists; it passed once by hand with the pinned jar), 314 subtests. `scripts` and `hw/sim`: all passed after the fix of `test_finish_scripts.py`
  (fake boards need a layer block). `ruff check`, `ruff format --check` and `mypy scripts`: clean.
- Not run: the CI workflows on GitHub (read after the push); a dry run of `run_pcb.sh` with Freerouting (item 13); ERC of `run_full.sh`.
