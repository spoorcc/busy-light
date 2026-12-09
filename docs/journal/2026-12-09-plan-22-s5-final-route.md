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

## Not done yet
- Batch 2; pick; finish; store; G5 (ceilings and hashes); the S5 to-do list of the memory notes (U16 replaces U6, TVS3 and TVS4 in the stored files
  and their tests); `readme-refresh`. The G4 policy diff (`layers.two_layer_evidence` = the trial report) needs the owner.
- The generator's library (`custom_fp.write_library`) still writes silk; the stored library will not equal it until that follows.
