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
- b288/run4 is the first run with 0 unconnected items; its finished board (`finish-b288run4`) has a clean strict DRC (only the tolerated
  DEV-004 findings). b192/run6 (4 gate rules failing) finishes with 4 unconnected items.
- Gate on the finished b288/run4: RQ-01 17, RQ-02 10, RQ-03 12, RQ-05 1 (GPIO8 strap 8.2 mm for pads 4.3 mm apart), RQ-06 2 (USB skew 9.23 mm,
  3 vias against 1); DQ-05 and DQ-06 as before; 20 rules pass. Not stored: a gate rule fails.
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

## Not done yet
- Store; G5 (ceilings and hashes); the S5 to-do list of the memory notes (U16 replaces U6, TVS3 and TVS4 in the stored files
  and their tests); `readme-refresh`. The G4 policy diff (`layers.two_layer_evidence` = the trial report) needs the owner.
- The generator's library (`custom_fp.write_library`) still writes silk; the stored library will not equal it until that follows.
