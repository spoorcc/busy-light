# Canary of the strict DRC: does KiCad load `strict.kicad_dru`? (plan 22 S1b)

- **Date:** 2026-12-09
- **Traces to:** HW-019 criterion (2) (TC-218), plan 12 step S6 items (a) to (g), ADR-0029, ADR-0033
- **Code:** `scripts/hwq/canary/make_canary.py`, `scripts/hwq/canary/test_canary.py`, `scripts/hwq/drc_strict.py` (sentinel)
- **Status for the owner:** gate G1 of plan 22. `LOAD_PROVEN` in `scripts/hwq/drc_strict.py` is still `False`. The
  owner reads this report and then sets it, or tells the assistant to set it (recorded in the journal).

## 1. What was run

| Item | Value |
|------|-------|
| KiCad | 10.0.8, in the pinned image `kicad/kicad@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34`; the host `kicad-cli` is also 10.0.8 |
| Command (container) | `HWQ_CANARY_REQUIRED=1 python3 -m pytest -q scripts/hwq/canary` run through `hw/kicad/gen/run_in_kicad.sh` |
| Result (container) | 11 passed, 21 subtests passed (13.7 s) |
| Result (host) | the same 11 tests pass; `scripts/` suite 798 passed |
| CI | the step `Canary of the strict DRC` is in the `hardware` job of `ci.yml` and in the `test` job of `fab-release.yml`; both set `HWQ_CANARY_REQUIRED=1` and `if: always()`. Its first GitHub run is the run of the commit that adds it (see the journal) |

The tests build their boards with `pcbnew`, run the real `kicad-cli pcb drc`, and compare the loose result
(all minima 0, net class clearance 0, empty rule file) with the strict result (`strict.kicad_dru` plus the sentinel).

## 2. Finding that changed the runner

**KiCad ignores a rule file that it rejects, without a message.** A rule file with a bad constraint name, and one with
a syntax error, both gave exit code 5 and a report made with the board's own rules. On a clean board that run looks like
a clean pass. With the old `drc_strict.py`, setting `LOAD_PROVEN` to `True` would have been unsafe.

The runner now appends a sentinel rule to its temporary copy of the rule file (the approved `strict.kicad_dru` is not
changed): `(rule "load_sentinel" (constraint assertion "false") (condition "A.Type == 'Footprint'"))`. A loaded file
makes KiCad report one `assertion_failure` per footprint. A report without one is NOT RUN (exit 2), whatever else it
holds. The sentinel findings are removed before the tally and from the `--out` report. On the stored board the real run
still gives 604 findings, with 139 sentinel findings removed.

## 3. Items of plan 12 step S6

| Item | Result | Evidence (test) |
|------|--------|-----------------|
| (a) one known violation per floor constraint: strict reports each, the loose project none | **Pass**, 11 of 11 constraints | `FloorTests.test_a_*` |
| (b) a case stricter than the net class | **Pass**: net class 0.10 mm, gap 0.12 mm; loose clean, strict reports `clearance` | `FloorTests.test_b_*` |
| (c) a rejected rule file must not look clean | **Pass** through the sentinel: bad name and syntax error give exit 2; the real strict file gives exit 1 (findings), so it is loaded | `RejectedRuleFileTests` |
| (d) a flipped pad net shows in the parity check | **Pass**: stored board 0 parity items; R1 pad 1 moved from VBUS_IC to GND gives 1 `net_conflict` | `ParityTests` |
| (e) native constraint names of RQ-01 to RQ-06, loaded or rejected | **Recorded**, section 5 | `NativeConstraintTests` |
| (f) net model against KiCad's own netlist; mirrored symbol; schematic saved by KiCad 10 | **Pass**, section 6 | `NetlistTests` |
| (g) `sch export netlist --format kicadsexpr` for the stored schematic | **Pass**: exit 0, 87 nets | `NetlistTests.test_g_and_f_*` |

Item (a), the constraint, the DRC type that KiCad reports, and the case:

| Constraint of `strict.kicad_dru` | DRC type | Case |
|----------------------------------|----------|------|
| `clearance` | `clearance` | two tracks of different nets 0.05 mm apart |
| `track_width` | `track_width` | a track 0.10 mm wide |
| `via_diameter` | `via_diameter` | a via of 0.5 mm with a 0.2 mm drill |
| `annular_width` | `annular_width` | a via of 0.6 mm with a 0.4 mm drill |
| `hole_size` | `drill_out_of_range` | two vias with a 0.2 mm drill |
| `hole_to_hole` | `hole_to_hole` | two holes 0.40 mm apart edge to edge |
| `hole_clearance` | `hole_clearance` | a track 0.15 mm from an unplated hole |
| `edge_clearance` | `copper_edge_clearance` | a track 0.05 mm from the board edge |
| `silk_clearance` | `silk_overlap` | a silk line 0.20 mm from a pad edge |
| `text_height` | `text_height` | a silk text 0.8 mm high |
| `text_thickness` | `text_thickness` | a silk text with 0.10 mm strokes |

A test fails when the strict file gains a constraint without a case (or the reverse).

## 4. Silk clearance is checked only against pads

The `silk_clearance` constraint reports silk against pads. Silk against silk, and text against silk, give no finding. A
silk line 0.20 mm from a pad edge is reported with a floor of 0.15 mm, and the loose project reports no `silk_overlap`
for it. So the effective silk clearance of the strict run is larger than the 0.15 mm in `thresholds.py` (the cause is
probably the solder mask margin; not analysed). The stored board's 199 `silk_overlap` findings are measured with this rule.
Effect on plan 22 S3 item 7: the clipped footprint silkscreen must keep more than 0.15 mm from pads; the strict DRC of the
synthetic board in `test_custom_fp_silk.py` decides, not the number.

## 5. Native constraint names (item (e))

Each case is one rule with the named constraint, in a file with the sentinel. "Loaded" means the sentinel fired.

| Rule that could use it | KiCad constraint | KiCad 10.0.8 |
|------------------------|------------------|--------------|
| RQ-02 (45 degree grid) | `track_angle (min 150)` | loaded (a plain number is an angle in degrees) |
| RQ-02 | `track_angle (min 150deg)` | **rejected**: the unit suffix `deg` makes KiCad drop the whole file |
| RQ-04 (collinear fragments) | `track_segment_length` | loaded, reports (5 findings on the canary board) |
| RQ-06 (pair length, skew, vias) | `length`, `skew` | loaded, report |
| RQ-06 | `via_count`, `diff_pair_gap`, `diff_pair_uncoupled` | loaded (no finding provoked on the canary board) |

Other names tried and not tied to a rule: `connection_width`, `thermal_relief_gap`, `courtyard_clearance`,
`physical_clearance`, `zone_connection`, `disallow` load; `min_resolved_spokes` and a made-up `angle` are rejected.
RQ-01 (width steps), RQ-03 (acute corners) and RQ-05 (detour) have no native constraint.
This does not change the gate: ADR-0029 option F (native constraints only) stays rejected. The record shows that a
native `track_angle` and `track_segment_length` rule is possible later, if the owner wants KiCad to draw those findings.
The canary pins each loaded or rejected result, so a KiCad image change makes the test fail until it is read again.

## 6. Net model and netlist (items (f) and (g))

- The net model of `scripts/hwq/sch.py` equals KiCad's exported netlist for the stored schematic: 87 nets, 0 differences.
- `kicad-cli sch upgrade` writes the schematic as KiCad 10 saves it (file version 20260306). The loader refuses that
  version (`UnsupportedVersionError`: the tested version is 20231120), so the refusal stays. KiCad's own netlists of the
  original and of the upgraded file are equal.
- A mirrored symbol (R6, `mirror x`, rotation 0, made with `kiutils`): KiCad's netlist and the net model give 0
  differences. The mirror changes the connectivity, so the check is not vacuous. A symbol that is mirrored and rotated by
  90 or 270 degrees is still refused by the loader (not tested here).

## 7. Not proven

- The canary boards are synthetic two-layer boards. They show that each constraint is loaded and reported. They do not
  show that the rule file reports every real defect of the product board.
- `--refill-zones` and zone-related rules are not exercised.
- The strict rule file and the thresholds are not changed by the canary (hashes as approved in D68).
- The CI step has not run on GitHub at the time of writing; the first run is recorded in the journal.
- The canary does not decide `LOAD_PROVEN`. The owner does (gate G1).

## 8. For gate G1

Items (a) to (d), (f) and (g) pass, (e) is recorded. If the owner agrees, `LOAD_PROVEN = True` in
`scripts/hwq/drc_strict.py` is the one-line change, committed with this report's SHA-256 in the journal. A later change of
the KiCad image digest needs a new canary run first.
