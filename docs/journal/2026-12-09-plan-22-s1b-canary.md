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

## Items (d) to (g), CI step and report (same day)
- (d) flipped pad net: stored board 0 parity items; R1 pad 1 (VBUS_IC to GND) gives 1 `net_conflict`.
- (e) native constraint names: `track_angle` loads with a plain number and is rejected with the `deg` suffix;
  `track_segment_length`, `length`, `skew`, `via_count`, `diff_pair_gap`, `diff_pair_uncoupled` load;
  `min_resolved_spokes` and `angle` are rejected. Pinned by `NativeConstraintTests`, so an image change fails the test.
- (f) net model against KiCad's netlist: 87 nets, 0 differences; `kicad-cli sch upgrade` gives file version 20260306, which
  the loader refuses (the refusal stays) while KiCad's own netlists are equal; a mirrored symbol (R6, `mirror x`) gives 0
  differences and changes the connectivity. (g) the export runs, exit 0.
- CI: the step `Canary of the strict DRC` in the `hardware` job of `ci.yml` and in the `test` job of `fab-release.yml`
  (`HWQ_CANARY_REQUIRED=1`, `if: always()`, no `continue-on-error`); `test_ci_workflow.py` asserts it (2 tests red before).
  pyproject: mypy override also for `kiutils.*`.
- Report `docs/verification/reports/plan-22-canary.md`. Container: 11 passed, 21 subtests. Host: `scripts` 798 passed; ruff and
  format clean; mypy unchanged (3 earlier errors in `kelvin_coupon.py`). actionlint, zizmor and yamllint are not installed
  on the host: not run (CI runs them).
- Found: KiCad's `silk_clearance` reports silk against pads only, and at a gap above the 0.15 mm floor (report section 4).
  This matters for plan 22 S3 item 7 (silkscreen clipping): the strict DRC of the synthetic board decides, not the number.

## State for the owner (gate G1)
- `LOAD_PROVEN` is still `False`. The canary report is ready to read. The one-line change in `scripts/hwq/drc_strict.py` is
  the owner's (or the assistant's on the owner's word, recorded here with the report's SHA-256).
- Next after G1: S2a (schematic hygiene), which does not need G1; S4 needs it.

## CI red on ed391d3: mypy in python-tools (2026-12-09)
- `python-tools` failed at `mypy scripts`: `scripts/panel_tabs.py:262: Unused "type: ignore" comment`. Cause: my mypy
  override for `pcbnew` (`ignore_missing_imports`) makes the old `# type: ignore[import-not-found]` unused where pcbnew is
  absent (CI). It passed on the host because pcbnew is installed there. `fab-release` was green.
- Reproduced in a clean venv with the CI dependency groups and no pcbnew (`--group hw --group dev`): the same error, plus a
  second one hidden behind it at `panel_tabs.py:268` (`kikit` installed without stubs: `import-untyped`).
- Fix: both import ignores now carry `import-not-found,import-untyped,unused-ignore`, the repo's pattern for these imports.
  Evidence in the CI-like venv: mypy "no issues found in 95 source files"; `ruff check .` clean; `ruff format --check .`
  133 files formatted; `pytest` 1022 passed, 24 skipped (the canary skips without KiCad).
- Lesson: after a config change in pyproject, run the python-tools steps in a venv without pcbnew, not only on the host.

## CI green with the canary (41deb83)
- `ci` run 48246670906 and `fab-release` run 48246670843 passed. In the `hardware` job the step `Canary of the strict DRC`
  ran with `HWQ_CANARY_REQUIRED=1`: 11 passed, 21 subtests passed in 16.87 s (pinned image, KiCad 10.0.8), the same as the
  local container run. The hardware suite: 750 passed, 1 skipped (Freerouting jar not set). `python-tools`: green.
- The canary report said its first GitHub run would be recorded here: it is this one.

## Gate G1 closed on the owner's word (2026-12-09, D73)
- Owner, in the session: "Choose something for G1 that doesn't need me". The plan lets the assistant make the one-line change
  on the owner's word, recorded here with the report hash. I read the report first: items (a) to (d), (f) and (g) pass and (e)
  is recorded (report sections 3 and 8); no item failed, so the stop rule of S1b does not apply.
- Report `docs/verification/reports/plan-22-canary.md`, SHA-256 `998410ca8689bd56c70b6902b5d3474a7b6f14ba849f7793ab6749a0a51306af`.
- Change: `LOAD_PROVEN = True` in `scripts/hwq/drc_strict.py`; the tests that relied on the default `False` now patch it.
  Check: `scripts` suite 792 passed, 26 skipped; ruff check and format clean.
- Basis and limits: the canary shows that KiCad 10.0.8 loads `strict.kicad_dru` and the sentinel checks it on every run. It does
  not show that the rule file reports every real defect (report section 7). A change of the KiCad image digest needs a new
  canary run first.
- The owner's wording was a delegation, not a reading of the report. If the owner reads it and disagrees, revert this change.
