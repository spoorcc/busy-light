# 2026-12-09: plan 22 S1b canary, items (a) to (c)

Continues `docs/journal/2026-12-08-plan-22-hardware-gate.md` (S1b, owner gate G1).

## Done
- `scripts/hwq/canary/make_canary.py` (pcbnew boards) and `test_canary.py` (real `kicad-cli`; skips without pcbnew, fails
  under `HWQ_CANARY_REQUIRED=1`). pyproject: mypy override for `pcbnew`, ruff per-file ignores for the canary (plan 22 s.5.1
  item 6).
- (a) one board with one known violation per constraint of `strict.kicad_dru` (11 constraints): the strict rule file reports
  each, the loose project (minima 0, net class clearance 0) reports none of those types. A test fails if a constraint of the
  strict file has no case or the reverse.
- (b) stricter than the net class: net class clearance 0.10 mm, gap 0.12 mm: loose clean, strict reports `clearance`.
- (c) a bad constraint name and a syntax error: `drc_strict.py` exits 2 ("sentinel"); the real strict file exits 1 (loaded).
- Container (pinned image, KiCad 10.0.8): 6 passed, 13 subtests passed. Host (KiCad 10.0.8): `scripts` 791 passed.

## Findings of the canary
- `hole_size` shows up as DRC type `drill_out_of_range`; `edge_clearance` as `copper_edge_clearance`; `silk_clearance` as
  `silk_overlap`.
- `silk_clearance` checks silk against pads only: silk against silk and text against silk give no finding. A silk line
  0.20 mm from a pad edge is reported with a floor of 0.15 mm (gap above the floor: probably the mask margin is counted), and
  the loose project reports no `silk_overlap` for it. So the effective silk clearance is larger than 0.15 mm.
- KiCad ignores a rejected rule file silently (see the 2026-12-08 journal); the sentinel in `drc_strict.py` closes that.
- Not run yet: items (d) flipped pad net, (e) native constraint names of RQ-01 to RQ-06, (f) mirrored and KiCad-saved
  schematic against the net model, (g) `sch export netlist`; the report `plan-22-canary.md`; the CI step.
