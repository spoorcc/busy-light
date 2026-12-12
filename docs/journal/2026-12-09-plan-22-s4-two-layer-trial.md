# Plan 22 S4: two-layer trial (2026-12-09)

- Run on the G3 commit `2a43997` (clean `git archive`), pinned KiCad image and Freerouting jar, two batches of 6 runs (`SEED_OFFSET` 0 and 96).
  Work folder `~/Programming/busy-light-tools/s4-trial-2026-12-09/` (outside the repository; `run.sh` there holds the commands).
- Result: no run reached 0 unconnected items (best 2); the finished overall winner `b96/run4` fails all five criteria. Report
  `docs/verification/reports/two-layer-trial.md`. By the frozen rule of plan 22 S4 this means four layers (S5). No ADR-0036.
- The owner wanted two layers "if possible" (session, 2026-12-09). The criteria were not changed after seeing the result.
- Open finding for S5: 199 `silk_overlap` findings from `drc_strict.py` on the finished board that `run_finish.sh`'s own DRC does not list
  (cause not analysed; report section 4).
- Not done: `fab_check.py` on the trial board; any run beyond the 12; any analysis of why 2 of 12 runs lost the USB pair path.
- The owner has not yet read the report; whether to accept four layers, or to open a new plan for a changed two-layer attempt, is theirs.
