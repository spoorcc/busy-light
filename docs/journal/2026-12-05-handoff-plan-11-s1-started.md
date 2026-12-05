# Hand-off 2026-12-05 (2): plan 11 S1 started, profile switch done

Branch `ccr-fff92b31-b7kqlu`. Supersedes `2026-12-05-handoff-plan-11-s0-done.md` for "next". The owner asked for commit and push at the end of this session.

## Done in this session (plan 11 S1, first slice; HW-001, HW-008)
- `mech_outline.Profile` has a field `sw1_court`; `PROFILES["r58r8"]` is a copy of `r58` with the B3U courtyard (4.8 x 3.3 mm, `B3U_COURT_MM`). `centre_r` is the literal 6.4 in both (C8 (a)); `_centre_radius` stays and gives 4.2 mm for the B3U (a test pins it).
- `led_cells._sw1_box(profile)` and its two callers read the profile.
- `tests/netlist_path.py` knows `r58r8`; `tests/data/full-r58r8.net` is an identical copy of `full-r58.net` (S2 regenerates it; `test_rev8_profile.py::test_r58r8_netlist_is_a_copy_of_r58_until_s2` must change in the S2 change set).
- New `tests/test_rev8_profile.py` (10 tests): red first (8 failed, 2 passed), then green. `test_mech_outline.py` expects both profiles.
- Full spike-gate suite in the container: 680 passed, 2 failed, 2 skipped. One failure fixed afterwards (`test_the_profiles_are_r58_and_r58r8`; re-run of the two files: 61 passed, full suite not repeated). The other, `test_board_p1.py::test_panel_tabs_keep_3_mm_from_every_capacitor`, fails also without these changes; cause probably `kikit` missing from the throw-away pylib (not confirmed).

## How to run the tests here
Host has no pytest. Build a pylib: `pip install --target <dir> pytest kiutils==1.4.8 pyyaml jsonschema pint` and `pip install --target <dir> --python-version 3.13 --only-binary=:all: --implementation cp numpy scipy` (plus `kikit==1.8.1` for the panel test). Then `KC_PYTHONPATH=<dir> KC_MOUNT=<parent> sh hw/kicad/spike-gate/run_in_kicad.sh sh -c "cd hw/kicad/spike-gate && GATE_NET=tests/data/gate.net python3 -m pytest -q -p no:cacheprovider tests"` (about 3 minutes). Running KiCad may rewrite `board-p1/busy_light_spike.kicad_pro`; `git checkout` it.

## Next (S1, rest)
1. Markers `r58` and `r58r8` in root `pyproject.toml`; two CI steps in `ci.yml` and `fab-release.yml`; change `scripts/tests/test_ci_workflow.py` first (lines 104, 108 to 112, `check_one_run`). See plan 11 "Revision switch details".
2. Per-profile `layout_rules`, `input_path_rules`, `pin_ties`, `blocks`, `pcb_layout_check.all_rules(profile)`; `test_profile_guards.py` row.
3. `R_1206_Kelvin` footprint, `R22_KELVIN_PINS` in `custom_fp.py`, `test_custom_fp_kelvin.py`, strict DRC and `footprint_filters_mismatch` report.
4. `SOURCING["B3U-1000P"]` (red first), evidence files, container test of the B3U library constants.
5. Evidence reads: B3U vs vendor drawing (second reader), reflow rating, TUSB321 sink and `Rp_ODext`, module/regulator layout text, JLCPCB stackup page (ADR-0028).
6. `tests/test_rev8_room.py`; log rows in `docs/verification/reports/p1-rev8-implementation.md` (not created yet).
7. Then gate G-K1 (owner), then S2 = plan 13 S4.

## Owner items open
G-K1; the two regulatory questions; HW-018 limits still bracketed working values.
