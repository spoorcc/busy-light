# Plan 22 S3: generator fixes and two-layer tools, report

- **Date:** 2026-12-09
- **Traces to:** HW-019, ADR-0033, plan 22 S3 (`docs/plans/22-blocking-hardware-gate.md`), journal `docs/journal/2026-12-09-plan-22-s3-generator.md`
- **Status:** evidence for gate G3. Nothing here is the S4 two-layer trial. The stored board is unchanged.

## 1. Geometry of J1 (plan item 5, "check before coding")

The J1 footprint (GCT USB4085, `USB_C_Receptacle_GCT_USB4085_edge`) has through-hole pads at 0.85 mm pitch in two rows 1.35 mm apart:
A6 (2.55, 0), A7 (3.4, 0), B7 (2.55, 1.35), B6 (3.4, 1.35). D+ is A6 and B6, D- is A7 and B7. The two ties A6-B6 and A7-B7 are
crossing diagonals, so they cannot both lie on one layer (test `test_the_two_ties_would_cross_on_one_layer`). The plan text
("both ties symmetric on B.Cu") is therefore not possible. `pcb_usb_pair.py` ties D+ on F.Cu and D- on B.Cu. **Decision for the owner at G3.**
Hole-to-hole of J1 (A5): 0.85 - 0.4 = 0.45 mm, equal to the floor; the strict DRC of the J1 copy reports no `hole_to_hole` finding, so no footprint fix was made.

## 2. Assumption A1 (Freerouting and `snap_angle`)

`test_freerouting_snap.py` routes a one-net board with the pinned jar (SHA-256 f6f51bb0..., run by hand and in the suite where the jar exists).
Result: all segments are on the 45 degree grid **with and without** `(snap_angle fortyfive_degree)`. So the test shows the necessary condition only;
it does not show that the statement changes the router. On the real board the router still draws RQ-02 findings (3 of 9, section 4), so
`pcb_fix.octilinear_pass` may be needed. It is **not written**.

## 3. Silkscreen and text (plan item 7)

Strict DRC of the stored board, before: 604 findings (silk_overlap 199, silk_over_copper 144, text_height 128, text_thickness 128, DEV-004 5).
Strict DRC of a synthetic board with one footprint of each of the 16 stock types and 5 project types, spaced apart (test `StrictDrcOfEveryType`):
0 findings after `custom_fp.silk_clean`; the same harness on the stock footprints gives more than 20 (negative control). U9 with D15 to D18 at the golden positions: 0.
On the four-layer dry-run board (section 4, before the finishing pass) the strict DRC has **no silk, text or clearance finding**: only the DEV-004 classes
(courtyards_overlap 4, items_not_allowed 1) and 7 unconnected items. Not run: `run_finish.sh` on that board, so the silk count after the finishing pass is not measured, and
the check that every BOM reference appears in the text of the two assembly drawings is not written.

## 4. Dry run (plan item 13): one four-layer run, not stored

`run_pcb.sh <full> <out> 4 inner` in the pinned container, `KEYFIRST=1`, `FR_THREADS=2`, pinned jar (f6f51bb0...), sources = HEAD bc9e60e plus the working diff of this
report's commit (`~/Programming/busy-light-tools/s3-dry-2026-12-09/`). The first run stopped in `pcb_usb_pair.py` (no path to the 0.5 mm pitch ESD pads; 11 mm skew);
the second run is after the fixes (grid margin steps, meander). Wall time of the router 359 s.

| Stage | unconnected | other DRC findings |
|-------|-------------|--------------------|
| placed | 329 | DEV-004 5, isolated_copper 2 |
| routed | 40 | DEV-004 5 |
| stitched | 11 | DEV-004 5 |
| final (after clean-up and second pass) | **7** | DEV-004 5 |

Quality gate (`gate.py --only sch --only pcb --only dq`, profile stitched-4l, dry-run board): **7 rules fail, 18 pass** (S0: 18 failed). SQ-00 to SQ-10 and SQ-19, RQ-06, RQ-07,
DQ-01 to DQ-03 and DQ-07 pass. Failing: RQ-01 26, RQ-02 9, RQ-03 22, RQ-04 16, RQ-05 1 (CC1_IC, ratio 2.68), DQ-05 (the waiver ceilings are above the observed counts; set at G5), DQ-06 (no two-layer evidence, by design until S4).

Findings by producer (`rq_attrib.py`):

| Rule | ring | router | stitch | usb | fix | S0 record (stored board) |
|------|------|--------|--------|-----|-----|--------------------------|
| RQ-01 | 20 | 2 | 1 | 0 | 3 | 7 |
| RQ-02 | 6 | 3 | 0 | 0 | 0 | 56 |
| RQ-03 | 11 | 11 | 0 | 0 | 0 | 28 |
| RQ-04 | 0 | 10 | 3 | 3 | 0 | 4 |

Reading: RQ-02 fell from 56 to 9 and RQ-06 passes (the pair is 56.1 mm per line, skew 0.0, one via, both layers). RQ-01 rose from 7 to 26 (mostly VBUS_IC, +5V: width steps between the 0.65 mm class width,
the 0.45 mm neck and the 0.15/0.2 mm branches), RQ-03 and RQ-04 did not fall as planned. The clean-up step `tidy_tracks` was **rejected by its own DRC check** on this run (the width smoothing
caused 3 clearance findings); it is split now into a merge part and a width part, each kept on its own, **not yet run again on a full run**. `merge_collinear` on the final board of this run alone
left the DRC counts unchanged. The 3 RQ-04 findings of the usb producer are collinear pieces of the bumps.
Power check on the dry-run board: all rails within 50 mV, but `full_width_path` is false for +5V and VBUS and `nominal_width_path` false for VBUS and VBUS_IC (a neck narrower than the class width at the pads); the
0.65 mm width of item 6 is not reached along the whole path by the router. Open for S4/S5 (stored-board stand-ins keep CI green until then).

## 5. Tests and checks

- Hardware suite (snapshots of this work): 904 passed, 1 skipped, 314 subtests. `scripts` and `hw/sim`: 925 passed, 1 expected failure. `ruff check`, `ruff format --check`, `mypy scripts`: clean.
- CI on bc9e60e: `ci` and `fab-release` green. CI on 57bda26 and 031f361 failed (a test name rejected by the version-name lint; a hidden message and a parameter name in a new test); fixed in ab54580 and bc9e60e.
- Not run: the S4 criteria on any board, ERC of `run_full.sh` beyond its own 0-finding line, EMC, antenna and USB signal measurements, a bench test of the ESD array.

## 6. For the owner at gate G3

1. Approve `docs/verification/plan-22-two-layer-criteria.md` and the hashes of `gnd_coverage.py`, `pcb_power_check.py`, `pcb_layout_check.py` (to be computed at the freeze).
2. Approve the waiver profiles `placed-2l`, `routed-2l`, `stitched-2l` (proposal in section 5 of the criteria file); the waiver file changes only with that approval.
3. Confirm the opposite-layer J1 ties (section 1).
4. Know that the dry run leaves 7 unconnected items and RQ-01/03/04 findings that the S3 changes do not remove; S4 and S5 depend on the router and tools, not on a rule change.
