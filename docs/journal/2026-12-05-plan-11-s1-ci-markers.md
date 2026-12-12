# 2026-12-05 (3): plan 11 S1 item 1, profile markers and two CI steps (HW-008)

Follows `2026-12-05-handoff-plan-11-s1-started.md`, "Next" item 1.

## Done
- `scripts/tests/test_ci_workflow.py`, `ProfileSteps`: rewritten first (red: 3 failures, 1 error), then green. It pins two spike-gate runs in `ci.yml` and `fab-release.yml` (default with `-m "not r58r8"`; `P1_PROFILE=r58r8` as a prefix with `-m "not r58"`; no `export`), the log name `pytest-spike-r58r8.txt`, and exactly the markers `r58` and `r58r8`.
- Root `pyproject.toml`: both markers registered. `ci.yml`: two steps, both `if: always()`. `fab-release.yml`: two runs and the summary lists both logs.
- Evidence: `python3 -m unittest scripts.tests.test_ci_workflow`: 14 tests OK on the host (no pytest on the host).

## Not run
- The spike-gate suite under both profiles (no test carries a marker yet, so step 2 would fail on r58-fact tests until they are marked). The CI workflows were not run.
- No CHANGELOG entry yet (CI-only change; add with the S1 close-out if the owner wants one).

## Next
Item 2 of the previous hand-off: mark the r58-fact tests `@pytest.mark.r58`, then the per-profile rule lists. Items 3 to 7 unchanged.

## Item 2 (same session): per-profile rule lists, markers, schematic sheet (HW-008)
- `pcb_full.layout_rules(profile)`, `pcb_full.input_path_rules(profile)`, `pcb_rules.pin_ties(profile)`, `pcb_rules.blocks(profile)`, `pcb_layout_check.all_rules(profile)`; `None` = active `P1_PROFILE`, unknown name raises `ValueError`. `pcb_rules.PROFILE_NAMES` is pinned equal to `MO.PROFILES`. The r58r8 lists are copies of r58 (16 layout + 6 input-path rules = 22) until S2. Consumers (`pcb_full`, `pcb_quality`, five test files) use the functions. `layout_full.SHEET` has an `r58r8` copy (the r58r8 run had 54 KeyError errors without it).
- New `tests/test_profile_rules.py` (8 tests; 7 failed against the old `src/` before the change, the SHEET test failed before its fix). `test_profile_guards.py`: new row "r58 board refused under r58r8 and the reverse", same-profile row for r58r8. The new guard row was not run red against old code.
- Markers used: `@pytest.mark.r58` on `BoardP1` (reads the stored board) and on `test_default_profile_is_r58...`. Decision: the other files the plan lists (`test_pcb_check_stitch`, `test_pcb_full_r58`, `test_pcb_rules`, `test_layout_full_r58`, `test_led_cells_kicad`) stay unmarked because they name `"r58"` explicitly and pass under both profiles (measured). Revisit at S2 when `full-r58r8.net` changes.
- `J1_SIDE_RULES` in `test_led_cells_kicad.py` is still a literal copy (reads the stored r58 netlist); not changed.

## Evidence (container, throw-away pylib, 2026-12-05)
- Default profile, `-m "not r58r8"`: 1 failed, 691 passed, 1 skipped.
- `P1_PROFILE=r58r8`, `-m "not r58"`: 1 failed, 678 passed, 1 skipped, 13 deselected.
- The one failure in both is `test_pcb_full_r58.py::R58Board::test_kikit_reads_the_outline_as_a_valid_polygon_of_the_right_area`. It also failed in the run before the markers. Cause not confirmed (kikit in the throw-away pylib is suspected).
- Not run: the CI workflows themselves; ruff and mypy on the changed `src/` files.

## Next
Items 3 to 7 of the previous hand-off (`R_1206_Kelvin`, B3U sourcing, evidence reads, room test, report log).

## Item 3 (same session, part 1): `R_1206_Kelvin` footprint and R22 pin table (HW-017)
- New `tests/test_custom_fp_kelvin.py` (10 tests), written first: 1 failure and 9 errors (no `kelvin_mod`), then green. It pins the name, four pads, the 1.125 x 0.80 mm size, the 0.95 mm pitch (gap 0.15 mm = `pcb_rules.CLEARANCE`), pads 1 and 2 on -Y, 3 beside 1 and 4 beside 2, the library outline lines, determinism, `R22_KELVIN_PINS` against the pads, and that `pcb_power_check.CASES` and `pcb_rules.MAIN_PATH_PADS` still use R22 pads 1 and 2.
- `custom_fp.py`: `kelvin_pads()`, `kelvin_mod(stock_text)` (stock courtyard, fab, silk and model kept, pads replaced), `R22_KELVIN_PINS`, and `write_library` writes the part. Host check: `python3 -m unittest tests.test_custom_fp_kelvin` OK; pcbnew on the host loads the generated file with the four expected pads.

## Not run (item 3)
- Strict DRC, library parity and the `footprint_filters_mismatch` check: they need a board that holds the part (the G-K1 coupon). The coupon script in `scripts/` is not written. The container suite, ruff and mypy were not run after this change.

## Next
Coupon script and report rows for item 3, then items 4 to 7 of the hand-off.

## Item 3 (part 2): G-K1 coupon script (HW-017)
- `scripts/kelvin_coupon.py` (pcbnew API only; copies the rules of `board-p1/busy_light_spike.kicad_pro`) builds a 24 x 16 mm 2-layer coupon with `R_1206_Kelvin` on four nets, test pads and tracks, then runs kicad-cli DRC, Gerber and drill export. `scripts/tests/test_kelvin_coupon.py` runs it (skips without pcbnew, kicad-cli, library).
- Evidence (host, 2026-12-05): DRC with `--severity-all`, no ignored checks: 0 violations, 0 unconnected. My first two builds failed (default 0.2 mm rules, no project file; a loop that added pads while iterating); both were script errors, fixed.
- Not run: `footprint_filters_mismatch` and library parity (they need a schematic symbol; S2). The JLCPCB preview (owner). The coupon files are not committed (build output); the owner can regenerate with the script.
- Open: the footprint-vs-mask web is 0.15 mm (JLCPCB minimum web not checked here; the preview answers it).

## Item 4: `SOURCING["B3U-1000P"]` and the B3U library constants (HW-008)
- `tests/test_sourcing.py::test_sw1_b3u_is_the_omron_switch` written first: failed against the old `sourcing.py` (1 failed, 15 passed), then green (16 passed; host, throw-away pylib). Entry: MPN B3U-1000P, Omron, LCSC C231329, evidence = the live read of 2026-11-29 in plan 11 C8. Keyed by value, so the TL3342 `Button` entry is untouched (the test asserts C412369 still resolves).
- `tests/test_led_cells_kicad.py::test_b3u_courtyard_and_pads`: library file of the host KiCad against `MO.B3U_COURT_MM` (+-0.02 mm) and the pads (0.9 x 1.7 mm at x = +-1.7 mm). Passed at once (the constants were already right); not red-first, it pins existing constants. It ran on the host library, not yet in the pinned container image.
- Not done: `hw/evidence/parts/sw-b3u-1000p.yaml` is unchanged (reflow claim not read yet; `used_in` stays empty until S6).

## Next
Item 5 (evidence reads, second reader for the B3U drawing), item 6 (`test_rev8_room.py`, report log `p1-rev8-implementation.md`), then gate G-K1 (owner).
