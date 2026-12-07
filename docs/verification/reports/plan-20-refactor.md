# Plan 20 refactor: step records (one board, version-free names)

- **Plan:** `docs/plans/20-version-free-names-one-board.md` (Approved 2026-12-07, owner decisions D18 to D24)
- **Purpose:** evidence for each step of plan 20 (section 4.6). Each section names the record, the tool versions, the golden compare result and the test-id map of the step.
- **Golden tool:** `scripts/golden_hw.py`, frozen from S0 to S3. Records are build output in `build/golden-20-<step>` (not committed); the test-id maps are committed in `docs/verification/reports/plan-20/`.

## S0 Tooling and baseline (2026-12-07)

Tree: `17b4da9` plus the S0 changes (record identity `17b4da9-dirty`; the S0 changes touch no product code).

Environment (`build/venv-golden`, created with `--system-site-packages`):
- Python 3.14.10 with pcbnew 10.0.8 from the system site packages;
- pytest 9.2.0, KiKit 1.8.1, kiutils 1.4.8, installed by version, because the hashed pins of `scripts/requirements-fab.txt` are for CPython 3.13;
- kicad-cli 10.0.8;
- FreeCAD from the `freecad` command (`/usr/bin/freecad`).

Record `build/golden-20-s0`: 47 items, none NOT RUN, every `*.exit` item 0 (`layout_full`, `pcb_full`, `write_dru`, `pcb_finish`, `layout_check`, `power_check`, `ci_mech`, `fab`, `ci_hw`). Record time 8 min 50 s.

| Item | Baseline |
|------|----------|
| `pytest.root` | 882 passed, 1 warning, 10 subtests passed (875 collected ids) |
| `pytest.hw` (default step, `-m "not r58"`) | 758 passed, 1 skipped, 19 deselected (759 ids) |
| `pytest.hw-r58` (second CI step, `P1_PROFILE=r58`, `-m "not r58r8"`) | 727 passed, 1 skipped, 50 deselected (728 ids) |
| skips (both hardware steps) | `tests/test_run_pcb_jar.py`: FREEROUTING_JAR not set |
| `fab/` | `fab_p1.sh` exit 0: `fab_check` RESULT PASS, 118 assembled refs, panel 58.50 x 72.46 mm |

Counts of plan 20 section 2, reproduced:
- `python3 -I scripts/profile_scope.py --all`: 94 functions or lambdas, 39 reads; the default listing (F3 meanings, refusal and tools left out): 89 functions or lambdas, 35 reads.
- Hardware tests collected: 778 (759 + 19 `r58`; 728 + 50 `r58r8`).

CI baseline (run 47855630965 on `17b4da9`, green): job `hardware` 10 min 43 s, with the two hardware test steps (S1b records the time after the second step is removed).

Determinism of the tool: a second record of the same tree (`build/golden-20-s0b`) compared with the first: **47 of 47 items EQUAL**, compare exit 0 (the three id items EQUAL with an empty map).

Not run: the firmware build (no `west` on this host), actionlint (not installed).

## S1a Port tests before any deletion (2026-12-07)

Scope (plan S1a item 1): `pytest --collect-only -m r58` (19 tests), `git grep -nE '"r58"|full-r58\.net|P1_PROFILE.{0,3}r58' -- hw/kicad/tests scripts/tests mech hw/sim/scripts` (33 files), and the files `test_pcb_full_r58.py`, `test_layout_full_r58.py`, `test_profile_rules.py`, `test_rev8_profile.py`, `test_profile_guards.py`.

Disposition of every test that names the old profile, the profile mechanism or `P1`. **port**: the same property on the board, with the source of the expected value. **covered**: an existing test asserts it. **r58 fact**: only on the old board. **mechanism**: tests the profile or switch machinery (removed in S1b or S2). Ports landed in this step and pass on the unchanged code in both CI hardware steps; the deletions are S1b and S2.

New helper modules: `hw/kicad/tests/board_build.py` (`build()`: one board build per session, and `run_build`, moved from `test_pcb_full_r58.py`), `hw/kicad/tests/sheet_build.py` (the schematic helpers that `test_layout_full_r58r8.py` imported from `test_layout_full_r58.py`).

### `test_pcb_full_r58.py` (28 tests) → `test_pcb_full_build.py` (marked r58r8 until S2; shared build)

| Old test | Disposition |
|----------|-------------|
| `Guards::test_r58_without_p1_raises` | mechanism (P1 switch; `test_pcb_full.py::P1Switch` covers it until S2) |
| `Guards::test_the_cell_check_fires_on_a_netlist_without_d36_or_with_an_extra_led`, `test_quantise_deg_keeps_three_decimals_and_the_range`, `test_fab_front_and_body_helpers_read_the_f_fab_lines` | port, same names under `Helpers`; values unchanged (board netlist; J1 and U9 footprints are the same) |
| `R58Board::test_the_stamp_records_the_profile_and_the_counts` | port of the radius and counts (`test_the_stamp_records_the_radius_and_the_counts`: r_pcb 29.25, 36/36, no tab); the `profile`/`p1` keys are mechanism (`test_pcb_r58r8.py` stamp test until S2) |
| outline (`no_tab_no_slot_three_arcs`, `outline_is_closed`, `kikit_reads_the_outline`, `pour_is_the_circle`), fixed parts (`every_led_is_on_its_ring`, `every_cap_is_at_its_assigned_pose`, `5v_pad_nearer`, `courtyards_of_fixed_parts_overlap_only_in_the_four_u9_pairs`, `cap_one_millimetre_from_j1`, `j1_front_is_the_mouth`, `j1_courtyard_equals_the_pinned_constants`, `u9_body_is_the_module_rect`, `no_u9_pad_in_the_antenna_strip`, `sw1_is_at_the_board_centre`, `every_movable_part_is_in_the_land`, `the_notch_keeps`, `the_quality_metric`, `every_orientation_three_decimals`, `u9_silkscreen_inside`, `no_silk_edge_clearance_finding`, `bottom_paste_gerber_is_empty`) | port, same names under `Board`; expected values unchanged: the board geometry is the r58 record plus the SW1 courtyard (`mech_outline.py:258`), the sources are `mech_outline`, `led_cells` and the pinned constants of plan 08 section S |
| `R58Board::test_all_22_placement_rules_resolve` | r58 fact (22); the board's 21 rules: covered by `test_pcb_r58r8.py::BuildR58R8::test_the_stamp_names_the_profile_and_21_rules_resolve` |
| `R58Board::test_the_board_is_one_sided_and_the_ring_nets_match_the_netlist` | port of the one-sided part (`test_the_board_is_one_sided`, HW-008); the 144-part count is an r58 fact; the board's 133 parts: covered by `test_pcb_r58r8.py::...::test_the_board_holds_the_133_netlist_parts_and_no_gate_part` |

`test_pcb_r58r8.py` now uses the shared build (`board_build.build()`), so the suite builds the board once.

### `test_layout_full_r58.py` (12 tests) → `test_layout_full_r58r8.py::SheetR58R8`

Deviation from plan S1a item 2: the ports go into `test_layout_full_r58r8.py`, which already builds the board's sheet once, not into `test_layout_full.py` (which would need a second sheet build).

| Old test | Disposition |
|----------|-------------|
| `test_references_are_unique_and_there_are_36_leds_and_36_led_capacitors` | uniqueness covered (`test_references_are_unique_and_the_new_parts_are_drawn`); 36 LEDs and capacitors: port (`test_there_are_36_leds_and_36_led_capacitors`, SYS-001) |
| `test_chain_follows_chain_links`, `test_chain_end_has_no_data_link`, `test_every_led_and_capacitor_is_on_5v_and_ground`, `test_wrap_nets_exist_for_each_row_end` | port, same names |
| `test_the_led_block_is_four_rows_of_nine_in_chain_order` | port: 4 rows 33 mm apart (`layout_full.SHEET` of the board, comment "rows 33 mm apart"; positions snap to the 1.27 mm grid: 190.5, 223.52, 256.54, 289.56) |
| `test_the_sheet_is_a2_and_every_symbol_and_label_lies_inside_the_frame`, `test_strict_erc_has_no_error`, `test_regenerated_netlist_equals_the_stored_one`, `test_two_builds_are_identical` | covered (same tests in `SheetR58R8`) |
| `test_counts_of_parts_and_named_nets` (144, 78) | r58 fact; the board's 133 and 70: covered by `test_counts_of_the_stored_netlist` |
| `LayoutDefaultIsR58R8::test_the_default_netlist_equals_the_stored_r58r8_netlist` | mechanism (the default profile); the netlist equality is covered by `test_regenerated_netlist_equals_the_stored_one` |

### Tests marked `r58` (19)

| Old test | Disposition |
|----------|-------------|
| `test_layout_full.py::FullBoard::test_tps2553_in_the_vbus_path` | U7 pins covered (`test_switch_and_buffer_pins_follow_the_datasheets`); R_ILIM1 covered (`test_r_ilim1_is_the_only_ilim_resistor`); U8 and R_ILIM1 on ILIM: port (`test_u8_regulates_5v_to_3v3_and_r_ilim1_is_on_ilim`); R_ILIM2/3 r58 fact |
| `FullBoard::test_gate_inputs_and_readbacks`, `test_gate_enable_readbacks`, `test_step3_is_both_switches_without_an_exclusivity_gate`, `test_ilim_resistor_values`, `test_tmux1101_ilim_switches` | r58 fact (the gate, ADR-0030); its absence is covered by `test_no_gate_part_is_drawn_and_no_gate_net_exists`; GPIO0/GPIO6 readbacks covered by `test_gate_ok_readback_is_hold_ok_and_fault_n_on_gpio6`, `test_u2_output_reaches_gpio0_through_r23_and_tp9` |
| `FullBoard::test_every_gpio_in_use_is_listed` | covered (`SheetR58R8::test_every_gpio_in_use_is_listed`) |
| `FullBoard::test_test_points_are_not_in_the_bom`, `test_test_points` | covered (`test_test_points_are_not_in_the_bom`, `test_test_point_nets`) |
| `SupplyPinProtection::test_resistor_from_vbus_to_each_protected_pin`, `test_pins_are_on_the_protected_nodes_with_a_zener_and_a_capacitor`, `test_no_6v_supply_pin_is_left_on_the_raw_rail` | U1 part: port (`test_the_cc_ic_supply_pin_is_protected`, HW-010 amendment for U1: R_SU1, DZ1, C26 on VDD_U1); U14/U15 r58 fact |
| `GateOkReadback::test_hold_off_node_has_the_vbus_ic_pull_up` | HOLD_OK members covered (`test_gate_ok_readback_is_hold_ok_and_fault_n_on_gpio6`); R6 to VDD_U1: port (`test_the_hold_off_node_has_the_pull_up_on_the_protected_supply`, ADR-0025); R6 = 100k: the value is in `layout_full.PARTS` (line 82) and the regenerated-netlist test |
| `GateOkReadback::test_no_mcu_pin_is_on_a_net_that_feeds_a_gate_input` | r58 fact (no gate AND inputs) |
| `DampingLink::test_r22_part` | covered (`test_r22_footprint_and_value`, the Kelvin R22) |
| `DampingLink::test_switch_side_members` | port (`test_switch_side_members`: plan 11 adds R28 and TP8; U14/U15 supply resistors gone) |
| `test_sourcing.py::SchematicFieldsTest::test_listed_part_carries_fields` | port to U5 (`test_a_listed_part_of_the_board_carries_hidden_fields`; sourcing table `TPS3808G01`, ADR-0025) |
| `test_sourcing.py::SchematicFieldsTest::test_passive_carries_fields` | port of R1, R21, U9 (`test_passives_of_the_board_carry_fields`) and R_ILIM1 16.2k (`test_the_ilim_resistor_of_the_board_carries_its_fields`, marked r58r8; plan 13 S4); R2 and C24 r58 fact |
| `test_ilim_steps.py::Generator::test_generator_values_are_the_checked_set` | r58 fact (R_ILIM2, R_ILIM3, both switches; F10) |

### `test_profile_rules.py` (12) and `test_rev8_profile.py` (10)

| Old test | Disposition |
|----------|-------------|
| `test_r58r8_has_15_layout_and_6_input_path_rules`, `test_r58r8_rules_name_no_gate_part_and_the_new_rules_exist`, `test_r58r8_ties_blocks_twins_and_weights` (board part), `test_silk_waiver_drops_u4_under_r58r8_only` (board part), `test_pin_ties_returns_a_copy` | port to `test_pcb_rules.py::BoardRuleTables` (no profile argument) |
| `test_every_profile_has_a_schematic_sheet` | board rows: covered by the drawn-sheet port (4 rows 33 mm apart, A2) |
| `test_profile_names_of_pcb_rules_equal_the_profile_table`, `test_none_means_the_active_profile`, `test_an_unknown_profile_is_refused_by_every_function`, `test_the_environment_profile_is_the_default` | mechanism |
| `test_r58_has_16_layout_and_6_input_path_rules`, `test_r58_rules_are_not_changed_by_r58r8` and the r58 halves of the others | r58 fact |
| `test_rev8_profile.py`: centre radius 6.4 (HW-001), B3U courtyard 4.8 x 3.3 (library file, plan 11 C8), derived radius 4.2 not used (plan 11 C8 b), foot-gap clearance of the centre LEDs, `_sw1_box` size | port to `test_mech_outline.py::BoardCentre` |
| `test_rev8_profile.py`: both profiles exist, copy except the switch, default is active, unknown raises, netlist paths | mechanism |
| `test_rev8_profile.py`: TL3342 radius 6.4, r58 `_sw1_box` | r58 fact |

### Fixture ports (test ids unchanged)

The value `"r58"` was only a fixture for geometry that is equal on the board (F1); it now names the board profile: `test_mech_outline.py` and `test_led_cells.py` and `test_led_cells_kicad.py` (constant `BOARD = "r58r8"`), `test_pcb_power_check.py` (ring cases), `test_pcb_ring.py`, `test_pcb_quality.py`, `test_pcb_check_stitch.py` (radius), `test_pcb_fix.py` (mask), `test_board_p1.py` (U9 pairs), `test_dc_bias_caps.py`, `test_check_tolerance.py`. One expected value changed with a source: `test_led_cells_kicad.py::LandAndJ1Side::test_movable_part_courtyards_against_the_land` counts 58 movable parts (133 netlist parts minus 36 LEDs, 36 capacitors, J1, U9, SW1), not 69 (the old board's 144).

`test_fab_check.py`: the fixture package is now the board's (R_ILIM1 16.2k 0.1 % C728583, U5 TPS3808G01 SOT-23-6) and `check()` defaults to the board profile; `test_ilim_resistors_need_the_exact_values` checks R_ILIM1; `test_cli_exit_codes` runs on the board profile; `test_cli_profile_option_defaults_to_r58r8_and_refuses_unknown` (mechanism) now expects the board package to pass and r58 to fail.

`test_pcb_layout_check.py`: `test_a_missed_rule_alone_is_exit_1_on_the_board_profile` ports the r58 test. Deviation from plan S1a: it replaces `copper_checks` with two met rows (`unittest.mock`) instead of building a synthetic board that meets `strip` and `vias`; the property tested (the exit code of a missed or missing rule when copper is met) is the same.

Left for S1b and S2 (r58 fact or mechanism, in kept files): `test_pcb_power_check.py:72`, `test_pcb_check_stitch.py:285`, `test_pcb_layout_check.py:279,361`, `test_pcb_full.py:168`, `test_rev8_counts.py:60`, `test_rev8_room.py:89`, `test_lib_tables.py:156`, `test_netlist_profiles.py:19`, `test_mech_outline.py:46-54,482`, `test_layout_full_r58r8.py:143,150`, `test_fab_check.py:311-313,353,528`, `test_fab_p1_script.py:104,113`, `test_pcb_rules.py:542-574`; the hwq `board_profile` fixtures are Q5-held (S2 item 7).

### S1a verification

Record `build/golden-20-s1a` (same tool and environment as S0; tree `f2f98af` plus the S1a changes): 47 items, none NOT RUN, every exit item 0.

`golden_hw.py compare build/golden-20-s0 build/golden-20-s1a --id-map docs/verification/reports/plan-20/S1a-ids.tsv`:
- every item EQUAL except the two count items below. That includes the stored files, the generators, the layout and power checks, the rule tables, the fab package, `ci_mech`, `ci_hw` and the skips;
- `pytest.ids.root`, `pytest.ids.hw`, `pytest.ids.hw-r58`: EQUAL through the map (53 added ids, none removed: `test_pcb_full_build.py` 26, `test_layout_full_r58r8.py` 10, `test_mech_outline.py` 5, `test_pcb_rules.py` 5, `test_sourcing.py` 3 + 2, `test_pcb_layout_check.py` 1 + 1);
- `pytest.hw` 758 → 808 passed (+50 = the added ids of the default step); `pytest.hw-r58` 727 → 730 passed (+3), deselected 50 → 97 (+47 = the ports marked r58r8). These two count items are expected differences: the plan's "every item EQUAL" did not allow for the summary counts; the arithmetic above checks them.

Ruff (`scripts/tests/test_fab_check.py`, `hw/sim/scripts/test_dc_bias_caps.py`, `mech/analysis/test_check_tolerance.py`): no finding, formatted. `hw/kicad/tests` is outside the ruff policy (plan 20 S1b item 5).

## S1b Delete the `r58` profile (2026-12-07)

Code (scope: plan S1b item 1 grep): `pcb_rules.py`, `pcb_full.py`, `layout_full.py`, `mech_outline.py`, `pcb_power_check.py`, `scripts/fab_check.py`, `hw/sim/scripts/dc_bias_caps.py` hold the board's tables only. Every conditional on the profile name kept its `r58r8` branch; the tables are literals in the placer's input order (pin ties, blocks, rules), checked equal to the old `*_R58R8` values. `PROFILES` (and `pcb_rules.PROFILE_NAMES`, `fab_check.PROFILES`) keep the one key `r58r8` until S2. The `X`/`X_R58R8` pairs became one name (`ILIM_VALUES`, `MUST_PLACE`, `MULTI_VIA`, `_PIN_TIES`, `_BLOCKS`, `_LAYOUT_RULES`, `_INPUT_PATH_RULES`); `pcb_full.STAR` is empty (its only net went with the gate); `ILIM_REFS`, `TWINS`, `_SHEET_R58`, `SW1_COURT_MM`, `N_VBUS_BEHIND_R_R58`, `PROTECTION_R58` are deleted.

Deviation from plan S2 item 8: `mech_outline.SW1_COURT_MM` (the TL3342 courtyard) is deleted here, with `_R58`, the only record that used it; its two checks (`test_led_cells_kicad.py::...::test_sw1_courtyard`, one assertion in `test_mech_outline.py`) are r58 facts.

Found and fixed during the step: the first edit of `pcb_full.py` cut 142 lines of placer code between the rule tables and `BAND_MM` (`PLACE_MARGIN`, `rule_misses`, `part_sides` and others); the hardware suite stopped at collection (`AttributeError: PLACE_MARGIN`). The span was restored from HEAD; an AST comparison of the top-level names of every edited file against HEAD shows only the intended removals.

`layout_full.py`: the regenerated schematic and intent equal those of HEAD byte for byte (checked directly, before the golden record).

Tests deleted: `test_pcb_full_r58.py`, `test_layout_full_r58.py`, `test_profile_rules.py`, `test_rev8_profile.py` (their generic content was ported in S1a); the 19 tests marked `r58`; the r58 halves of kept tests (disposition r58 fact in the S1a table). `tests/data/full-r58.net` deleted. Mechanism tests that ran a tool under `P1_PROFILE=r58` now use the board profile (`test_profile_guards.py`, `test_mech_outline.py` "r58 is not a profile any more", `test_fab_p1_script.py`); they go in S2.

Configuration: the `r58` marker is gone (`pyproject.toml`; `test_ci_workflow.py` asserts that no hardware test uses it); `ci.yml` and `fab-release.yml` run the hardware suite once, without a marker filter (asserted by the rewritten `ProfileSteps` tests).

### S1b verification

Record `build/golden-20-s1b` (tree `93f62cb` plus S1b): 44 items, none NOT RUN, every exit item 0.

`golden_hw.py compare build/golden-20-s1a build/golden-20-s1b --id-map docs/verification/reports/plan-20/S1b-ids.tsv`:
- every non-test item EQUAL: stored files, `layout_full` schematic and intent, `pcb_full` board and placement, DRU, finish pass, layout and power checks, rule tables, LED cells, fab-check tables, `dc_bias`, `power_budget`, `ci_mech`, the fab package (BOM, CPL, `fab_check.txt`, panel), `ci_hw` lines;
- `pytest.ids.hw`, `pytest.ids.root`: EQUAL through the map (813 lines: 7 + 3 renames with edited bodies, 75 + 7 removed ids, and all 731 ids of `pytest.ids.hw-r58`);
- counts: `pytest.hw` 808 → 740 passed (808 − 75 + 7), 19 deselected → none; `pytest.root` 882 → 878 (− 7 + 3); `pytest.hw-r58` and `pytest.skips.hw-r58` exist only in S1a (the second step is gone).

Ruff check and format clean on the repository; `mypy scripts`: only the known host-only import errors in `panel_tabs.py` and `kelvin_coupon.py`; strict mypy on `led_cells.py` and `dc_bias_caps.py` clean; check_traceability 0 errors; reuse lint and the license map pass. CI duration of the single hardware step: not measured (not pushed).

## S2 Remove the profile machinery and the `P1` switch (2026-12-07)

Method: a one-off AST rewrite (session scratchpad, not committed) dropped the board-profile parameter from the 89 functions that `scripts/profile_scope.py` listed and from their calls. A call lost a `profile=` keyword, or a positional argument only when its value was a profile expression (`"r58r8"`, `profile`, `BOARD`, `R8`, `*.P1_PROFILE`); 428 edits. A second pass replaced the record reads (`prof().r_ring`, `p.r_ring` after `p = prof()`) with the module constants of plan S2 item 2. The rest was edited by hand:
- `mech_outline`: `Profile`, `PROFILES`, `_read_profile`, `P1_PROFILE` and `prof` are deleted. The board values are module constants (`R_PCB` ... `R_MOVE_MARGIN`, `MODULE_OFFSET_MM`; the SW1 courtyard is `B3U_COURT_MM`). `_refuse_p1_profile()` stops the import with exit 2 when `P1_PROFILE` is set (owner decision D20).
- `pcb_rules`: `PROFILE_NAMES`, `_check_profile`, `_active`, `DEFAULT_PROFILE`, `placement_profile`, `require_profile` and the `profile` command are deleted; `PLACEMENT_JSON` stays (`pcb_quality` reads the board centre). Every `require_profile` call is gone (`pcb_finish`, `pcb_fix` ×3, `pcb_layout_check`, `pcb_power_check`, `pcb_ring`, `pcb_stitch`).
- `pcb_full`: `p1_enabled` and the `P1=1` raise are deleted; `placement_info` has no `p1` and no `profile` key. `layout_full.SHEET` is one record.
- `pcb_layout_check.build_document(board, rules, board_path=None)`: the copper checks run on every board (HW-009 amendment criterion 3), and the document names the board by `board`, `board_sha256` and `revision`, with `revision` falling back to `"unknown"` (criterion 4; owner decision D22).
- `fab_check`: `_check_profile`, `PROFILES`, the `--profile` option and the `run_checks` parameter are deleted. `fab_p1.sh` reads no profile and passes no `--profile`. `run_in_kicad.sh` passes neither `P1`, `P1_PROFILE` nor `P1_DIAM`.
- hwq (owner decision D23): `layers.board_profile` is now `layers.board_file`, and a policy with the old key is refused. DQ-06 looks for the board path as a whole token in the evidence. The policy file is edited: the key, the description, and a dated note in `_comment`. `policy_sha256` changed from `dcc50bd946684b1c35235d49ed6ecb5504cb47c0275fde061b6c9386a638767f` to `7c1d05170edf8d4e687d4b8d989e32c5cf0311b67a5140bdea4245146200a6c2`.
- `housing_params.PROFILE_R58` is deleted (`HousingProfile` stays, plan F3); the mech tests check the module values.
- The `r58r8` marker is gone (pyproject and every decorator). Deleted mechanism tests: `test_profile_guards.py`; the `PlacementProfile` class of `test_pcb_rules.py`; the profile tests of `test_fab_p1_script.py` and `test_fab_check.py`; the P1 switch test; the unknown-profile tests.
- New tests: the refusal (`test_mech_outline.py::...::test_a_set_p1_profile_exits_2`); the board identity, the `unknown` fallback and copper on every board (`test_pcb_layout_check.py`); the old hwq key refused; the DQ-06 board-file token; no profile variable in the container (shown to fail on the old `run_in_kicad.sh`); the panel radius tied to `mech_outline.R_PCB` (owner decision D21; `test_panel_tabs.py`); `scripts/tests/test_profile_scope_repo.py` (the scope listing is empty).

Found and fixed: calls that passed `None` as the profile positionally (`LC.cap_centre_mm(None, ...)`) were not rewritten, and the board build failed. An AST arity check of every call against the new signatures found these and the four unknown-profile tests. Its other hits were name collisions with unrelated functions of the same name.

The stored `busy_light.placement.json` is not edited (plan F5); it keeps its `p1` and `profile` keys, which no tool reads.

### S2 verification

Record `build/golden-20-s2` (tree `b08ddad` plus S2): 44 items, none NOT RUN, every exit item 0. `profile_scope.py --expect-empty`: 0 functions, 0 reads.

`golden_hw.py compare build/golden-20-s1b build/golden-20-s2 --id-map docs/verification/reports/plan-20/S2-ids.tsv`:
- EQUAL: every other item. This covers the stored files, the schematic and intent, the placed board and `placement.json` (the tool strips `p1`/`profile`), the DRU, the finish pass, the power check, the rule tables, LED cells, the fab-check tables, `dc_bias`, `power_budget`, `ci_mech`, the fab package (BOM, CPL, `fab_check.txt`, panel) and the skips;
- `ci_hw.lines`: DIFF, the expected one only. The DQ-06 line now reads "no stored two-layer trial for hw/kicad/board/busy_light.kicad_pcb" (was "... for profile r58r8"); the gate count stays 19 fail, 4 pass;
- `layout_check.json`: DIFF, the expected one only. It gains `board`, `board_sha256` and `revision` (masked); the rule and copper rows are equal;
- ids EQUAL through the map (47 lines: 13 renames, 30 removed, 7 added);
- counts: `pytest.hw` 740 → 724 (− 23 + 7), `pytest.root` 878 → 874 (− 17 + 13).

Ruff check and format clean; `mypy scripts`: only the known host-only import errors (`panel_tabs.py`, `kelvin_coupon.py`); strict mypy on `led_cells.py` and `dc_bias_caps.py` clean. Not run: CI (not pushed).

## S3 Rename and lint (2026-12-07)

1. Test first: `scripts/check_version_names.py`, `scripts/version_names.toml`, `scripts/version-names-allow.txt`, and `scripts/tests/test_check_version_names.py` (44 tests). On the S2 tree the lint found **680 findings** (VN-01 24, VN-02 364, VN-03 52, VN-04 229, VN-05 11). Deviation from section 4.2: the lint's own rule file and allow list are outside its content scope, not allow-listed, because they hold the labels by design.
2. Renamed per the S3 table (26 files, `git mv`; the eight images `p1-*.png` → `board-*.png`), with `hw/kicad/path-map.tsv` rows. The map header now reads "Path map of the repository"; row 38 points straight to `render_board_readme_images.sh`; the old `spike-gate` paths of renamed files have one-step rows; the S1b and S2 deletions have `deleted@` rows.
3. `scripts/ref_closure.py` class (b) now also covers `docs/verification/test-cases-*.md`, `docs/standards/*`, `docs/regulatory/*` and `docs/process/*` (test added). The closure run on every old path leaves 9 class (b) hits, all resolved by the map (`ADR-0023`, `hw.md:96,280`, `deviations.md:74,104`, `test-cases-hw-mech.md:54,73,231,243`). Class (a) and (c) hits were fixed in 40 files; only the frozen golden tool and its test keep old names. `fab-release.yml` path globs are `scripts/fab*` and `scripts/panel*` (asserted). CI artefacts: `fab-package`, `fab-notes`, `pytest-hw.txt`.
4. Identifiers (one rename table checked for collisions): for example `P1_TAB_*` → `TAB_*`, `DNP_REFS_P1` → `DNP_REFS`, `set_p1_fields` → `set_sourcing_fields`, `candidate_p1` → `candidate_trim_t1`, `REV8_*` → plain names, `RADIUS_R58` → `BOARD_RADIUS_MM`, `SW1_POS_R58` → `SW1_POS`, the `R58*` test classes → plain names, and `_refuse_p1_profile` → `_refuse_profile_variable`. 37 test functions renamed. Prose: a phrase table, then hand edits. Found and fixed: `BOARD_P1` meant the 46 mm board in `button_zone.py` but the stored board folder in `test_pcb_sourcing.py` (`BOARD_DIR` there); `test_readme_images.py` still looked for `p1-*.png` names in the render script (its regex is not a lint finding).
5. `scripts/tests/test_s2_leftovers.py` deleted (VN-05 covers it); `scripts/tests/test_version_names_repo.py` asserts 0 findings. The allow list has 24 entries, each with a reason. They cover the frozen golden tool, the scope tool and their tests, the refused variable `P1_PROFILE`, the board text `busy-light P1` (D15), the plunger placeholder P1 of plan 17 (F4), a test net `P1`, the plan 18 path table, links to historical reports, the bring-up procedure (Q6), and tests that assert old names are gone.
6. Draft plans 12, 14, 16 and 17 have a dated note line; `docs/verification/p1-bring-up-procedure.md` has a historical-draft note (Q6). The s.9 naming rule went in with S0.

Lint on the S3 tree: **0 findings**.

### S3 verification

Record `build/golden-20-s3` (tree `bc2f1aa` plus S3): 44 items, none NOT RUN, every exit item 0. The fab items were made by the renamed `scripts/fab.sh`.

`golden_hw.py compare build/golden-20-s2 build/golden-20-s3 --id-map docs/verification/reports/plan-20/S3-ids.tsv`:
- EQUAL: every item except the root count. This covers the stored files, the schematic and intent, the placed board, the DRU, the finish pass, the layout and power checks, the rule tables, LED cells, the fab-check tables, `dc_bias`, `power_budget`, `ci_mech`, the fab package (BOM, CPL, `fab_check.txt`, panel) and `ci_hw.lines`. The policy name maps through `NORMALISE`;
- ids EQUAL through the map (220 renames from the file, class and function renames; 2 removed, `test_s2_leftovers.py`; 25 added);
- `pytest.hw` 724 → 724; `pytest.root` 874 → 918 (+44 lint tests, +1 repository lint test, +1 ref_closure test, −2 leftover tests).

Known limitation of the frozen golden tool, found here: `collected_ids` drops a parametrized id that contains a space (for example `test_vn02_finds_p1_as_the_board_stage[the P1 board]`), so 22 of the 44 lint test ids are not in the id items. The count items still carry them, and the arithmetic above includes them. The tool stays frozen until plan 20 ends; a later change may fix it.

Ruff check and format clean; `mypy scripts`: only the known host-only import errors; strict mypy on `led_cells.py` and `dc_bias_caps.py` clean; `check_version_names.py` 0 findings; `profile_scope.py --expect-empty` 0; check_traceability 0 errors; reuse lint, license map and docs style pass. Not run: CI (not pushed), the firmware build (no `west`), actionlint (not installed).

## Result

Plan 20 S0 to S3 are done. The tools hold one board with no profile and no `P1` switch. Live names carry no version label, and `check_version_names.py` with `test_version_names_repo.py` keeps it that way. Every golden comparison was EQUAL except the expected and listed differences: the DQ-06 message, the new layout-check fields, and the test-id and count changes, each accounted for by a committed map.
