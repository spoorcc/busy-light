# Plan 22 S4: two-layer trial, report

- **Date:** 2026-12-09
- **Traces to:** HW-019, HW-005, HW-018, ADR-0028, ADR-0033, plan 22 S4, criteria file `docs/verification/plan-22-two-layer-criteria.md` (Approved at G3, D74)
- **Board the trial is for:** `hw/kicad/board/busy_light.kicad_pcb` (DQ-06). The trial boards are not stored; the stored board is unchanged.
- **Result: the trial FAILED. All five criteria fail. Per plan 22 S4 the board stays on four layers (S5).** ADR-0036 is not written.
- **Not measured:** EMC behaviour, antenna performance, thermal margin, USB eye. The trial measures layout rules only.

## 1. What was run

| Item | Value |
|------|-------|
| Sources | `git archive` of commit `2a4399734f44ce570f69f9ccfa6314fb69d05c22` (the G3 commit; tools as approved) |
| Command | `run_best.sh <full dir> <out> 6 2 B`, in the pinned KiCad image (`kicad/kicad@sha256:3f4a0178...`, KiCad 10.0.8) |
| Batches | `SEED_OFFSET` 0 (18:05Z to 19:03Z) and 96 (19:03Z to 20:09Z); 6 runs each, placement seeds 1 to 96 and 97 to 192 |
| Freerouting jar | SHA-256 `f6f51bb02245e8e717f9359bd260cc9c5c0b1bc0acc8b7cb2cd5b8ffeb5de3c7`, `FR_THREADS=2` |
| Trial copies | policy with `layers.count = 2`; waiver file as committed (`stitched-2l` already at `courtyards_overlap` 4 and `items_not_allowed` 1) |
| Tools (G3 hashes) | `gnd_coverage.py` `30085ee5...`, `pcb_power_check.py` `dae38c98...`, `pcb_layout_check.py` `4a3dbddc...`; criteria file `58dade39...` |
| Finish | `run_finish.sh` on the overall winner `b96/run4` (fewest failing gate rules); finished board SHA-256 `bbac28a8860308cc6a1fc00b1247daa1363df73c76b89c330b04fdf587261124` |

## 2. The runs

Picker columns: gate rules failing, strict DRC failures, power failures, unconnected items.

| Batch | Run | Gate fail | Strict | Power | Unconnected |
|-------|-----|-----------|--------|-------|-------------|
| 0 | 1 | no result: the USB pair found no path for D+ | | | |
| 0 | 2 | 5 | 3 | 9 | 6 |
| 0 | 3 | 6 | 4 | 7 | 7 |
| 0 | 4 | 5 | 2 | 8 | 4 |
| 0 | 5 | 5 | 3 | 10 | 10 |
| 0 | 6 (batch winner) | 5 | 2 | 7 | 9 |
| 96 | 1 | 4 | 2 | 9 | 5 |
| 96 | 2 | 5 | 3 | 10 | 12 |
| 96 | 3 | 5 | 3 | 8 | 2 |
| 96 | 4 (overall winner) | 4 | 2 | 8 | 10 |
| 96 | 5 | no result: USB pair not routed | | | |
| 96 | 6 | 5 | 2 | 8 | 3 |

No run of the 12 has 0 unconnected items; the lowest is 2 (batch 96 run 3). Both `run_best.sh` calls exit 1. Two runs stopped because the
USB pair router found no path.

## 3. The criteria on the finished winner (`b96/run4`)

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | 0 unconnected; `drc_strict.py ... --drc-profile stitched-2l` exits 0 | **FAIL** | exit 1, 222 findings: `unconnected_items` 10, `silk_overlap` 199, `solder_mask_bridge` 6, `starved_thermal` 2. `courtyards_overlap` 4 and `items_not_allowed` 1 are tolerated (at their limits). Same result on the host and in the container |
| 2 | `gate.py` with no `--only`, policy with `layers.count = 2`, exits 0 | **FAIL** | exit 1: 4 rules fail, 0 not run, 23 pass. RQ-01 60 findings (width steps on +5V), RQ-02 120 (off the 45 degree grid), RQ-03 21 (acute corners), RQ-05 1 (`Net-(U9-GPIO8_(strap))`, ratio 2.05). RQ-04, RQ-06 (USB pair) and all SQ, DQ and ID rules in the run pass |
| 3 | Power check, two-layer mode: every rail within 50 mV, full-width path | **FAIL** | `+5V`: drop infinite (the net is not connected: D1, D16, D17, D32, D34, D35 have no path), no full-width path. `VBUS_IC`: within 50 mV (13.8 mV) but no full-width path. `+3V3` 8.9 mV and `VBUS` 6.7 mV pass |
| 4 | HW-005 strip, HW-018 (1) and (2), placement rules, `fab_check.py` | **FAIL** (one placement rule), `fab_check` **NOT RUN** | `pcb_layout_check.py` exit 1: `MISSED U8 to U9:+3V3: 8.21 mm (rule 8.0 mm)`; all other rules, `copper_failed` 0, antenna strip pass; the +5V via rule is reported `not applicable: no +5V plane`. `fab_check.py` needs a fab package that the trial did not build |
| 5 | `gnd_coverage`: fraction at least 0.80, 0 islands, USB pair over GND | **FAIL** | fraction 0.873 (pass), `usb_pair_over_gnd` **False** (420 points not over GND, 96 pair tracks; **corrected 2026-12-11**, see the note below), islands **3** (needs 0) |

Criterion 1 fails on its first clause alone, and criteria 2, 3 and 5 each fail on their own, so the verdict does not depend on the
silk finding below.

## 4. Findings to follow up (not part of the verdict)

- **199 `silk_overlap` findings on the finished board** (strict `silk_clearance`; the finding pairs are reference fields, for example
  "Reference field of U9" against a segment on `F.Courtyard`). The count equals the stored board's 199. `run_finish.sh`'s own strict DRC
  lists no `silk_overlap`, while `drc_strict.py` on the same board does, on the host and in the container. Cause not analysed. S3 expected 0 on
  the new footprint copies and key-reference silk, so this needs a look before S5, whatever the layer count.
- **Router limit seen:** the best runs left 2, 3 and 4 unconnected items. In the winner the power check finds no path to the `+5V` pads of D1, D16, D17, D32, D34 and D35 (the LED ring supply); the
  four-layer design routes `+5V` through the In2 plane. Which nets the other unconnected items belong to was not listed. The USB pair router found no path in 2 of 12 runs.
- **What this does not show:** it does not prove two layers are impossible; it shows that this pipeline, with 12 runs and the frozen criteria,
  does not produce a board that passes them. Other routing strategies, more seeds or a changed design were not tried and are outside the frozen plan.
- Not run: `fab_check.py`, EMC and thermal analysis, any run beyond the 12.

## Correction of 2026-12-11 (plan 24 part B, owner decision P24-D3)
The first version of this report recorded `usb_pair_over_gnd` as "True (pass)" in criterion 5. That value was **empty**: `gnd_coverage.py` looked for the pair nets as `USB_DP` and `USB_DN`, the board names them `/USB_DP` and
`/USB_DN`, so it found no pair track and returned True. After the fix (names with and without the slash accepted; a check that finds no pair track fails) the same finished board (`finish/busy_light.kicad_pcb`, SHA-256
`bbac28a8860308cc6a1fc00b1247daa1363df73c76b89c330b04fdf587261124`, matched by hash in the work folder) gives: fraction 0.873, islands 3, `usb_pair_over_gnd` False (420 points not over GND, 96 pair tracks found).
Criterion 5 therefore fails on two counts, not one. The trial's overall result (FAIL, four layers stay) does not change. The stored four-layer board (`hw/kicad/board/busy_light.kicad_pcb`) gives, with the fixed check: 19 pair tracks found, 14 points not over GND (fraction and islands are not meaningful there: no B.Cu pour).

## Note of 2026-12-16: the board file was renamed (plan 25 S3)

The stored board is now `hw/kicad/board/lumnal.kicad_pcb`. It is the board that was `busy_light.kicad_pcb`, with names changed only (copper, pads, nets and zones compared equal, TC-322). No new trial was run. The results above, and their limits (the trial ran before the design-review changes, D93), are unchanged.
