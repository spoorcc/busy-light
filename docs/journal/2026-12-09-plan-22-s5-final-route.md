# Plan 22 S5: final route, finish, store (2026-12-09, in progress)

- Owner: "S5 4 layers" after the failed two-layer trial (`docs/verification/reports/two-layer-trial.md`).
- Work folder `~/Programming/busy-light-tools/s5-2026-12-09/` (outside the repository): `src/` is a `git archive` of `b3f3c13`; four layers,
  `run_best.sh <full dir> <out> 6 4 inner`, batch 1 `SEED_OFFSET` 0 (21:14Z to 22:16Z), batch 2 `SEED_OFFSET` 96 (from 22:17Z).
- Batch 1 (gate rules failing / unconnected): run1 6/7, run2 6/3, run3 6/3, run4 7/5, run5 6/7, run6 6/2. No run passes the gate.
  The picker took run2. Four-layer routes were not better than the two-layer ones on unconnected items (best 2 and 3).

## Finding: 199 `silk_overlap` on finished boards, and the fix (owner decision D78)
- Two-layer winner and four-layer winner both had 199 `silk_overlap` findings from `drc_strict.py`; `run_finish.sh` had not shown them,
  because its DRC (`kicad_strict.py`) used the board's project rules, which have no silk clearance. So its silk pass never saw them.
- Composition on the four-layer board: footprint silk lines (43 parts, U9 59 of them) lying on F.Cu tracks and vias that the router
  placed. It depends on the routing, not on the layer count. S3's synthetic-board test checked silk against pads only.
- Trimming the silk of a footprint on the board made it differ from its library (`lib_footprint_mismatch` 0 to 61): not usable.
- Owner D78 (question "how should the silk be handled", answer "No silk in footprints"): the finishing pass takes every silk graphic off
  the footprints of the project's CUSTOM.pretty (board and work copy of the library alike); footprints of system libraries (SW1) keep
  theirs. Silk keeps the key references, test points and the board text. `run_finish.sh` now runs `scripts/hwq/drc_strict.py`.
- Check on the finished four-layer winner of batch 1: `silk_overlap` 199 to 0, `lib_footprint_mismatch` 0; the DRC left only 3 unconnected items
  (and the tolerated DEV-004 findings).
- First attempt (remove only the silk lines that a finding names) crashed pcbnew until the removed items stayed referenced, then raised
  `lib_footprint_mismatch` to 61; it was dropped.
- Gate on that finished board (before G5): RQ-01 13, RQ-02 12, RQ-03 11, RQ-05 2 fail; DQ-05 (ceilings, set at G5) and DQ-06 (the policy
  has no `two_layer_evidence`, set in the G4 policy diff, owner) fail; 21 pass.

## Batch 2 and result: no board passes (plan section 4.2)
- Batch 2 (`SEED_OFFSET` 96, 22:17Z to 23:38Z), gate rules failing / unconnected: run1 5/7, run2 6/9, run3 6/2, run4 6/1, run5 6/11, run6 7/1.
  The picker took run1 (fewest failing gate rules, 7 unconnected). Twelve four-layer runs in all; none has 0 unconnected items.
- I finished the two runs with 1 unconnected item (run4, run6) to see the real counts. Both finished boards keep that 1 unconnected item
  in the strict DRC (the finishing passes do not route). Gate on them, besides DQ-05 and DQ-06:
  run4: RQ-01 22, RQ-02 8, RQ-03 23, RQ-06 2 (USB_DP/USB_DN skew 5.16 mm, via count 1 against 6).
  run6: RQ-02 12, RQ-03 13, RQ-04 2, RQ-05 1, RQ-06 3 (skew 11.67 mm).
  Batch 1 winner (finished): RQ-01 13, RQ-02 12, RQ-03 11, RQ-05 2, 3 unconnected.
- Result: no winner passes every check, so nothing is stored. Rules and ceilings are not changed. The owner decides (section 4.2).
- Folders: `finish-b0r2`, `finish-b96run4`, `finish-b96run6` in the work folder (outside the repository).

## More seeds (owner: "Option 1"), batches 192 and 288 (2026-12-10 00:06Z to 02:40Z)
- Gate rules failing / unconnected. Batch 192: run1 6/8, run2 6/10, run3 5/9, run4 6/3, run5 no result, run6 4/4. Batch 288: run1 6/1,
  run2 6/5, run3 6/5, run4 7/0, run5 6/6, run6 6/5. In all, 24 four-layer runs (one without result).
- b288/run4 is the first run with 0 unconnected items. **Correction (2026-12-10):** I finished it, and the b96 runs, with the scripts of the
  `src/` archive (`b3f3c13`), which has neither the strict DRC nor the silk strip of `c36253f`. The "clean strict DRC" that I reported for
  `finish-b288run4` was the old project-rule DRC; `drc_strict.py` finds 199 `silk_overlap` on it. Finished again with the repository
  scripts (`finish2-b288run4`): `silk_overlap` 22, 9, 4 after the three passes; the 4 are SW1 silk on a routed GND track and via.
  b192/run6 (4 gate rules failing) finishes with 4 unconnected items.
- Gate on the finished b288/run4: RQ-01 17, RQ-02 10, RQ-03 12, RQ-05 1 (GPIO8 strap 8.2 mm for pads 4.3 mm apart), RQ-06 2 (USB skew 9.23 mm,
  3 vias against 1); DQ-05 and DQ-06 as before; 20 rules pass. Not stored: a gate rule fails (the gate numbers stand: the gate reads
  only the copper).
- Observation: some RQ-02/RQ-03 findings sit at the same coordinates on every finished board (+5V@29.276,64.305, +5V@62.709,26.215,
  GND@63.538,49.721), whatever the seed. They do not come from the router's choices, so more seeds cannot remove them.
  This supports option 2 of the owner question (placement or generator change, needs an approved change).

## Option 2 (owner: "Yes option 2"): where the gate findings come from (2026-12-10)
Method: gate rules RQ-01 to RQ-06 on every stage board of the b288/run4 work folder (`--only pcb`), and every finding mapped to the nearest part.
- `ring.kicad_pcb` (LED cells and chain laid by `pcb_ring.py`): RQ-01 to RQ-06 all 0. `usb.kicad_pcb`: 1 RQ-03 only.
  So the ring generator is clean; the findings appear later.
- `routed` (after Freerouting): RQ-01 19, RQ-02 10, RQ-03 10, RQ-04 18, RQ-05 2, RQ-06 0.
- RQ-02 (10 of 10) and 8 of 12 RQ-03 findings sit 0.6 to 1.1 mm from an LED centre, that is at an LED pad: the Freerouting pieces that leave
  an LED pad (the 0.6 mm +5V trunk, GND, the long data links D16 to D33 and D32 to D1) end at an angle off the 45 degree grid
  (21.8, 20.5, 11.8, 4.4 degrees; 0.8 to 1.1 mm long, above the 0.3 mm jog that RQ-02 allows). They are the same places on every finished
  board whatever the seed (six RQ-02 and six RQ-03 findings are in all three boards I compared), so seeds cannot remove them.
  `snap_angle fortyfive_degree` in the DSN does not prevent them at the pad exit. No later step straightens them.
- RQ-06 passes in `routed` and `stitched` and fails from `fix1` on (clean-up round 1 ripped up and re-routed pieces; the USB pair ends with
  skew 9.23 mm and 3 vias against 1). `pcb_usb_pair.py` does not run again after the clean-up.
- RQ-01 17: `tidy_tracks` makes `fixw` (width smoothing) only after `fixm`, and keeps it only when the DRC findings do not rise; `fixw` alone
  gets RQ-01 to 0 but costs clearance findings, so the board keeps the steps (width 0.45 to 0.6 mm on +5V, 0.225 to 0.3 mm on +3V3, VBUS).
  RQ-04 passes in `final` (fixm kept).
- RQ-05 (GPIO8 strap detour, 8.2 mm for 4.3 mm) and the number of RQ-01 steps depend on the seed (Freerouting).
- Proposed generator changes (not made, owner approval first): (1) a pad-exit step in `pcb_fix.py`: replace an off-grid piece of at most about
  1.2 mm that starts at a pad by a 45 degree and axis dog-leg, kept only when the DRC findings do not rise (the `tidy_tracks` rule);
  (2) re-run `pcb_usb_pair.py` after the clean-up, or keep the USB pair out of the rip-up; (3) `fixw` per net instead of per board, so that one
  clearance finding does not reject all width steps. Expected: RQ-02 and RQ-03 near 0, RQ-06 0, RQ-01 lower; RQ-05 and the unconnected items
  stay seed dependent. Not shown yet that the DRC stays clean after (1).

## Option 2, part 1: owner chose the pad-exit step and the USB pair (2026-12-10, question "Which of the three changes")
- Owner answer: 1 (pad-exit step) and 2 (keep the USB pair intact); 3 (width smoothing per net) not chosen.
- Root cause of RQ-06 (found while building 2): `pcb_usb_pair.py` itself leaves two clearance findings (a DN via 0.125 mm from the DP track; the
  fine margins 0.03 and 0.0 let the 0.05 mm grid put the via 0.5 mm away where 0.525 is needed). Clean-up round 1 rips up a run at every
  clearance finding, so it ripped up the pair and the grid router laid it again (D+ 5.4 mm, D- 53 mm; later 47.2 and 56.8 mm, 3 vias against 1).
- Changes: `pcb_usb_pair.py` margins in 0.01 mm steps and `clearance_problems` (the pair is accepted only without findings, else the first
  RQ-06-valid one); on the real b288/run4 input it now gives skew 0.0 mm, 1 via per line and no clearance problem (the old output had 2).
  `pcb_fix.usb_pair_again` lays the pair again after the rounds when it no longer meets the limits. `pcb_fix.octilinear_jogs` and
  `octilinear_step` (board `fixo`): off-grid pieces of 0.3 to 1.5 mm become a diagonal and an axis piece, with a local clearance test (SHAPE
  collide) and the DRC rule of `tidy_tracks`; on the finished b288/run4 board RQ-02 goes 10 to 0 and RQ-03 12 to 11 (RQ-04 1 new, which `fixm`
  merges). The duplicated block `default_profile`, `tidy_tracks`, `auto` in `pcb_fix.py` (from 8e207b1) is removed.
- SW1 (`SW_SPST_B3U-1000P`) joins `custom_fp.CLEANED_STOCK`, so the finishing strip takes its silk off too (its silk lay on a routed GND
  track; the D78 rule applies to it; D78 had left system-library footprints alone only because of `lib_footprint_mismatch`).
- Tests: `OctilinearJogs` (8) in `test_pcb_fix.py`, `PairAfterCleanUp` (4) in `test_pcb_usb_pair.py`, `test_custom_fp_silk.py` adjusted.
  Hardware suite on a snapshot: 920 passed, 1 skipped, 314 subtests.
- Batch c288 (seed offset 288, 6 runs, new clean-up and library; 17:04Z to 19:26Z, longer than before because of the extra DRC steps):
  gate rules failing / unconnected: run1 5/4, run2 5/4, run3 5/8, run4 5/1, run5 4/5, run6 5/4 (two of the failing rules are DQ-05 and DQ-06 on
  every run); the picker took run5. The earlier batches had 5 to 7 failing rules.
- Gate RQ counts on the six final boards (before the finishing passes): RQ-02 0 on all six (was 10), RQ-06 0 on all six (was 2 to 3), RQ-04 0 on
  all six; RQ-01 24, 23, 14, 16, 0, 11; RQ-03 16, 14, 15, 18, 20, 13; RQ-05 1 or 2. No board is fully connected (best: run4 with 1 unconnected item).
- RQ-03 on run4 and run5: mostly GND (7 and 10) and +5V (3 and 4); "corner of 0.0 degrees" is a fold-back (a spur that doubles back on its
  own track), "corner of 45.0 degrees" a sharp turn. These are the next class.
- Not done: finish and gate of the picked run; store; G5. Nothing is stored.

## Option 2, part 2: corner step (owner: "RQ-03 corner step", 2026-12-10)
- `pcb_fix.tidy_corners` and `corner_step` (board `fixc`; after the pair step, before `tidy_tracks`): a piece with no length, a fold-back or a
  copy, and a stub or jog under 0.1 mm at an acute corner of two pieces of one net. Not near a via (the router leaves pieces of 0.1
  micrometre that centre a track end on a via; removing them gave `track_not_centered_on_via` on four of six runs in my first versions),
  not on the pair nets. Kept under the rule of `tidy_tracks`; a second attempt without the moves of piece ends.
- Applied to the six finals of batch c288 (`post.py`, `postall.sh`: the steps, then the finishing passes with the repository scripts), gate
  RQ counts of the finished boards: y1 RQ-01 24, RQ-03 7; y2 22, 7 (RQ-02 1); y3 15, 8 (RQ-04 1); y4 16, 7 (RQ-02 1); y5 0, 10 (RQ-02 1); y6 11, 5.
  RQ-05 1 or 2 and RQ-06 0 on all six; unconnected items 4, 4, 8, 1, 5, 5. The strict DRC of the finished boards shows only the
  unconnected items, the tolerated DEV-004 findings and, on y5, one `track_dangling`. No board passes: the remaining findings are RQ-01 (width
  steps), the sharp corners with long pieces on both sides (RQ-03), RQ-05 and the unconnected items.
- This is a post-processing check on the c288 finals, not a new routing batch.

## Fresh batches d288 and d0 with the full clean-up (owner: "1", 2026-12-11)
- Code: HEAD 50553c8 (snapshot `src3/`), netlist folder `full2/`, `run_best.sh <full2> d<offset> 6 4 inner`, seed offsets 288 and 0,
  six runs each; 2 h 20 min and 2 h 17 min. Both batches exit 1 (the picker has no winner that passes every check).
- Gate rules failing per run (RQ counts; DQ-05 3 and DQ-06 1 are the G5 and G4 items on every run):
  - d288: run1 RQ-01 20, RQ-03 6, RQ-05 2; run2 RQ-01 19, RQ-02 1, RQ-03 8, RQ-05 2; run3 RQ-01 15, RQ-03 10, RQ-04 1, RQ-05 1;
    run4 RQ-01 25, RQ-02 1, RQ-03 7, RQ-05 2; run5 RQ-02 1, RQ-03 11, RQ-04 1, RQ-05 1; run6 RQ-01 11, RQ-03 4, RQ-05 1.
  - d0: run1 RQ-01 24, RQ-03 9; run2 RQ-01 14, RQ-03 3, RQ-05 2; run3 RQ-01 24, RQ-03 4, RQ-04 2, RQ-05 2, RQ-06 3;
    run4 RQ-01 12, RQ-02 1, RQ-03 6, RQ-05 2; run5 RQ-01 15, RQ-03 9, RQ-05 1; run6 RQ-01 15, RQ-03 4, RQ-05 1.
- Unconnected items after clean-up, d288 runs 1 to 6: 2, 4, 9, 0, 5, 5; d0: 6, 2, 3, 7, 7, 5. Only d288/run4 has 0 (strict FAIL 0), and it
  still fails RQ-01 25, RQ-02 1, RQ-03 7, RQ-05 2 and the power check (1 failing item; not examined).
- Not run: finishing of any of these boards (no run is close enough to pass; the finish does not change the RQ counts by much, see y1 to y6).
- Result: no board passes. RQ-06 is 0 on 11 of 12 runs (d0/run3 has 3: the pair clean-up was not kept there). RQ-02 and RQ-04 are almost 0.
  What remains is the same as for c288: RQ-01 width steps (0 to 25), sharp RQ-03 corners (3 to 11), RQ-05 (0 to 2), unconnected items.
  Plan section 4.2 applies: stop and ask the owner. Nothing is stored.

## Width smoothing per chain (owner: "Yes", 2026-12-11)
- Before building, where the RQ-01 steps come from (d288/run4, 25 findings): all 25 exist when the router finishes (stage 1 has 5 on VBUS, the
  routed board 25); the clean-up changes nothing. The narrow pieces are 75 % of the rail width every time (0.4874 / 0.65, 0.45 / 0.6,
  0.23 / 0.3): the router narrows a track at a tight spot by itself (`pcb_rules.clamp_track_width` already mentions it). Over the 12 runs the
  194 findings are: 64 % a narrow piece within 2 mm of a pad, 26 % in open track, 10 % a neck at a pad longer than 0.6 mm. RQ-01 already
  allows a neck of at most 0.6 mm at a pad (`rules_pcb.rq01_width_continuity`).
- Power first (owner idea): `ROUTE_FIRST` already routes VBUS and VBUS_IC alone in stage 1, and VBUS still has 5 steps there. An experiment
  (work copy `src4/`, `ROUTE_FIRST` plus +5V and +3V3, seed 288, folder e288) is running; not in the repository.
- Built: `smooth_width_steps` checks the clearance (`R.CLEARANCE + CLEAR_MARGIN`, tracks, vias and pads of other nets on the layer) for every piece of a
  power chain that gets wider; a piece that does not fit may stay narrow only when it is a neck (at most `NECK_MM` = 0.6 mm, one end on a pad of its
  net), else the chain stays as it is. Signal chains still take the narrowest width. Four tests in `SmoothWidthSteps`.
- Applied to the 12 finals (`post2.py`, `post2all.sh`: `tidy_tracks` on a copy of final.*; the DRC comparison accepted 11 of 12): RQ-01 per run
  20, 19, 15, 25, 0, 11 (d288) and 24, 14, 24, 12, 15, 15 (d0) fall to 7, 7, 8, 19, 0, 5 and 19, 9, 21, 7, 7, 7: 194 to 116.
- The remaining 116 are chains where the full width does not fit (+3V3 0.23/0.3: 39, +5V 0.45/0.6: 33, VBUS 0.49/0.65: 18, others): the router
  narrowed the track because the neighbouring copper is too close. Widening them needs room (move the neighbour) or a narrower
  rail (power check, current rating) or a changed rule (owner). Not built.
- Not run: gate or finishing of the smoothed boards (only RQ-01 counts and the DRC comparison of `tidy_tracks`).

## Proposal for the routing rules RQ-01 and RQ-05 (owner: "Write proposal ... documented sources", 2026-12-11)
- Written as `docs/plans/23-routing-rule-review-proposal.md` (Draft, owner decides): a second neck-down kind for rails (at least 75 % of the class width,
  at most 1.0 / 2.0 mm), a 1 micrometre tolerance for the power check's `WIDTH_SHARE` (the best board's VBUS fails `full_width_path` at 0.4874 against
  0.4875 mm, drop 10 mV), and an absolute 5 mm allowance next to the RQ-05 ratio. Sources are labelled primary, secondary or commercial, with what was
  read; the text of IPC-2221/2152 was not available, and no source was found for a detour limit or for the heating of a short narrow piece.
- Nothing in the rules, thresholds or hashes changed.

- Review of the proposal (owner: "Yes run egm review", 2026-12-11): record `docs/reviews/RV-033-plan-23-goldfish.md`. Three stateless reviews found 22 issues; the
  largest: the power check does not test heat, the 0.75 share was circular, VBUS has 2 % current margin, findings were counted per segment not per piece
  (draft 1's A cleared 60 findings, not 84). Draft 2 keeps A for +3V3 only (116 to 83 findings of RQ-01), withdraws B, narrows C to three named nets (RQ-05
  17 to 5, checked on 29 earlier boards); no board would pass. The readiness check said NO-GO pending the owner's decision and details, added as section 10. New
  committed analysis: `hw/sim/scripts/neck_pieces.py`, `detour_excess.py` (+ tests), data in `docs/verification/reports/plan-23-data/`.

## Not done yet
- Store; G5 (ceilings and hashes); the S5 to-do list of the memory notes (U16 replaces U6, TVS3 and TVS4 in the stored files
  and their tests); `readme-refresh`. The G4 policy diff (`layers.two_layer_evidence` = the trial report) needs the owner.
- The generator's library (`custom_fp.write_library`) still writes silk; the stored library will not equal it until that follows.
