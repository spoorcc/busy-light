# 2026-12-09: plan 22 S3, generator fixes and two-layer tools

Continues `docs/journal/2026-12-09-plan-22-s2b-esd-array.md`. Plan: `docs/plans/22-blocking-hardware-gate.md` S3 and section 5.1.
Part 1 (commit 57bda26) holds the generator side of items 1 to 4, 6, 9, 10, 11 and of item 8. Part 2 (below, "Part 2") holds item 5 (USB pair
router), item 7 (silkscreen), the checker side of item 8 (profile names in `scripts/`), item 12 (criteria file, Draft) and item 13 (dry run).
The waiver profiles and the hashes wait for gate G3.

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

## Part 2 (generator commit, then checker commit)
- Item 5, `pcb_usb_pair.py` (tests `test_pcb_usb_pair.py`, 12 cases on a synthetic board with the real J1 pad rows; RQ-06 of the gate passes on the output and fails
  when a via is taken away): J1 ties on **opposite layers** (D+ F.Cu, D- B.Cu; the A6-B6 and A7-B7 diagonals cross, shown in a test),
  the first hop J1 exit pad (B.Cu) to the ESD pad (F.Cu) with one via, the second hop ESD to module on F.Cu, bumps (`bump`, 90 degree apex, 0.586 times the leg
  length added) for a skew above 0.5 mm, both orders of the two lines tried, exit 1 when neither meets RQ-06. `run_pcb.sh` runs it after the ring and
  before the first router export, tags the copper `usb` (`prod_tags.PRODUCERS`), locks it and exits 1 when no pair was made. `ROUTE_FIRST` gets `/CC1_IC`, `/CC2_IC`
  and `Net-(U9-GPIO8_(strap))`. **Assistant's decision, the owner confirms it at G3:** opposite layers instead of "both ties on B.Cu" of the plan text.
- `pcb_fix.Fixer` never routes on In1 or In2 of a two-layer board (the probe's `item_on_disabled_layer`).
- Item 7: `custom_fp.silk_clean` (tests `test_custom_fp_silk.py`; strict DRC of a synthetic board with one footprint of each of the 16 stock types and the 5 project
  types: 0 silk, text, clearance and edge findings, and many on the stock footprints as the negative control; U9 with D15 to D18 at the golden positions: 0).
  Departures from the plan text, all with the same effect on the gate and fewer moving parts: (1) the copies keep the stock **names and nicknames**; the project `fp-lib-table`
  maps those nicknames to `CUSTOM.pretty` (no netlist change, no rename in `layout_full`, `check_part_evidence`, `render_board_housing`; `board.net` does not change in S3);
  (2) the LED copy has **no silk at all**: D15 to D18 lie inside the U9 courtyard (DEV-004), so no LED silk line can keep 0.15 mm from it; (3) a small passive's silk line that
  is 0.04 mm too far out is moved in, not dropped; 0402 passives lose their two short lines; (4) the IC pin 1 triangles are kept but moved up to 2.2 mm into the
  free space between the pad rows (one is smaller): a mark can sit away from the pad of pin 1 (not measured against an assembly check; the Fab layer and the CPL still have pin 1);
  (5) footprint notes under 1.0 mm (J1 `PCB Edge`) are removed on any layer.
  `pcb_finish.py`: references 1.0/0.15 mm, KEY_REFS on silk, the others on F.Fab or B.Fab, `fab_overlaps`, no bottom map, `scripts/fab.sh` makes `assembly-bottom.pdf`.
  **Not done:** the test that every BOM reference appears in the text of the two drawings (no PDF text tool is fixed for it); J1 hole-to-hole (A5): the strict DRC of
  the J1 copy reports no `hole_to_hole` at the floor 0.45 mm (0.85 mm pitch, 0.4 mm drill), so the plan's footprint fix is not needed.
- Item 8, checker side: `scripts/hwq/boardlayers.py`; `gate.py` and `drc_strict.py` take the profile from the policy layer count and the board; `ci_hw.sh` and
  `fab.sh` derive it; tests `test_hwq_boardlayers.py`.
- Item 12: `docs/verification/plan-22-two-layer-criteria.md` (Draft). Item 13: see the section "Dry run" when it is filled.

## Gate G3 (2026-12-09)
Owner, in the session: asked for two layers "if possible", then chose "Approve as written" for the criteria file, the tool hashes,
the waiver profiles and the opposite-layer USB ties. Wanting two layers does not change any criterion: they are frozen as written,
and a failed criterion in S4 means four layers (S5).

| # | Question | Answer |
|---|----------|--------|
| D74 | Criteria file `docs/verification/plan-22-two-layer-criteria.md` | **Approved** as written (status line now Approved). SHA-256 `58dade39bf5842e6ad121e7c8092e2442d4cff830b47a5c1959c393e5448ebc8` |
| D75 | Waiver profiles `placed-2l`, `routed-2l`, `stitched-2l` in `hw/kicad/board/known-open-violations.json` | **Approved**: `placed-2l` and `routed-2l` copy `placed-4l` and `routed-4l`; `stitched-2l` holds the 14 classes of `stitched-4l` without DEV-002/DEV-003 entries, `courtyards_overlap` max 4 and `items_not_allowed` max 1 (DEV-004, `refs_any` U9). SHA-256 of the file `e6c57a1d8bea60bb279264be96c62baf54f0c320c5da73c4f545be77264fb54d` |
| D76 | USB pair on opposite layers (D+ on F.Cu, D- on B.Cu) | **Confirmed**; the two J1 ties cross |
| D77 | Tool hashes | **Approved**: `hw/kicad/gen/gnd_coverage.py` `30085ee54b7a008d65c55a7025d049ed93dbb148e5fe062b03cfec890cca5f4a`; `hw/kicad/gen/pcb_power_check.py` `dae38c985a5098640a9d900d40d1fc2c244093aadebd3464b30000c406e51f8c`; `hw/kicad/gen/pcb_layout_check.py` `4a3dbddcd22e4b597281d63278354faf089cd4e2941f5d32c19722ee5d563b34` |

Not yet run: the S4 trial. The dry run in `docs/verification/reports/plan-22-s3.md` was four layers, so it does not predict the result.
