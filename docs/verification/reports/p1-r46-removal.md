# Removal of the r46 profile (plan 08 section S, step S6b)

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner. Authority: plan 08 (Approved 2026-11-29), ADR-0027 (Accepted), owner go for S6a to S6c and commit per step (`docs/journal/2026-11-29-owner-decisions-plan-08-approved-s6a-go.md`). No requirement, ADR, rule limit or waiver changed.
- **What was removed:** the 46 mm board profile `r46` of before S6a and everything that only it selected. The stored board is the round 58.5 mm board (`p1-board.md`); the 46 mm board is in git history (`git show 0f999ea:hw/kicad/spike-gate/board-p1/busy_light_spike.kicad_pcb`) and, for the plan 09 button analysis, in `hw/kicad/spike-gate/tests/data/board-p1-r46.kicad_pcb`.
- **Not claimed:** the r58 board is unchanged by this step only as far as the check in section 2 reaches (one 16-seed placement of 20 000 iterations, byte-identical files); no new routing run, no bench, no housing fit.

## 1. Code and files
| Where | Removed |
|---|---|
| `mech_outline.py` | `PROFILES["r46"]`, `led_azimuths`, `led_cap_shift_mm`, `tab_half_intersection`, `slot_rect`, `slot_segments`, `in_slot`, `region_rect_ok`, `R_MOVE_P1`, `_need_r58`; the tab branches of `outline_segments` (no `tab_r` argument any more, three arcs) and `inside_pcb`; `P1_PROFILE=r46` now raises |
| `led_cells.py` | the uniform-ring branches of `cell_refs`, `chain_links`, `chain_order`, `_arc_group`; `_need_r58` |
| `pcb_full.py` | the two-sided path and the 46 mm P1 path of `build` (tab, slot, slot keep-out, tab pour polygon, underside capacitors, J1 mouth by LED pads), `place_led_cap_top`, `leds_nearest_j1`, `R_MOVE`, `R_MOVE_P1`, `SW1_POS`, `J1_MOUTH_R`, `J1_LED_GAP`, `J1_COURT_GAP`, `J1_TAB_BEHIND_MOUTH`, `LED_CAP_STEP`; `part_sides(ref)` has no `p1` argument; `build` still needs `P1=1` |
| `pcb_fix.py`, `pcb_stitch.py`, `pcb_ring.py` | the `tab_r` argument and attribute (the tab and slot masks); `Fixer(board)`, `reroute_nets(board, nets)`, `main(src, drc, dst)` |
| `pcb_quality.py`, `pcb_power_check.py`, `layout_full.py` | the r46 branches (cap layer B.Cu, empty ring cases, the A3 sheet) |
| `scripts/panel_tabs.py` | the R 23 feature set, `RADIUS_R46`, `EDGE_FEATURES_R58` (`EDGE_FEATURES` is the round board's set; another radius is refused) |
| `tests/data/full.net` | the 104-part netlist of the 46 mm board; `netlist_path` knows `r58` only |
| CI | `ci.yml` and `fab-release.yml` run the spike-gate suite once, with no marker and no `P1_PROFILE`; the markers `r46` and `r58` are removed from `pyproject.toml` and from every test |
| Kept on purpose | the MECH housing key table of `mech_outline` (its keys are shared with the housing work of plan 05); the `"tab_r": null` key of the placement.json stamp (the stored board has it); `pcb_rules.DEFAULT_PROFILE = "r46"` as the label of a board without a profile key, which every tool refuses (the 46 mm board of before S6a has no key) |

## 2. The r58 output is unchanged (before and after)
One placement with the batch environment (`P1_PROFILE=r58 P1=1 PLACE_RULE_PEN=3000 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5`, 16 seeds from 37, 20 000 annealing iterations, 4 layers) through `pcb_full.build` on `tests/data/full-r58.net`: two runs of the code before this step gave byte-identical `.kicad_pcb`, `.placement.json`, `.kicad_pro`, `.kicad_dru`, `fp-lib-table` and `CUSTOM.pretty`; the code after this step gives files **identical** to both (`cmp`). A full 160 000 iteration run, the router, the stitcher and the finisher were not repeated: their r58 code paths changed only by the removal of the `tab_r` argument (always `None` on r58).

## 3. Test counts
| Run | Before S6b | After S6b |
|---|---|---|
| Container, spike-gate suite (KiCad 10.0.8 image, `GATE_NET=tests/data/gate.net`) | 741 collected: 679 passed with `-m "not r46"` plus 62 marked r46 (717 passed under `P1_PROFILE=r46 -m "not r58"`) | **667 passed**, 0 failed, 0 skipped, one run, no marker |
| Host root `pytest` (`scripts`, `hw/kicad/src`, `mech/analysis`, `hw/sim/scripts`) | 346 passed (S6a) | **344 passed** (the R 23 panel cases, the r46 subset-netlist case and the 16-capacitor values were replaced; guards added) |

741 - 81 deleted + 7 new = 667. Of the 81 deleted test IDs 62 carried the marker r46 and 19 named r46 in an unmarked test; the 7 new IDs rewrite deleted ones for the single profile (section 5). No r46 test is counted as passed in the new total. What the deleted tests covered is not covered any more: the 46 mm geometry (tab, slot, underside capacitors, J1 mouth rule), the two-sided `pcb_full.build`, the r46 netlist and sheet, the r46 power case set, the 46 mm panel features. The r58 counterparts are the `test_board_p1.py` tests of the stored board, `tests/test_pcb_full_r58.py`, the r58 classes of `tests/test_mech_outline.py` and `scripts/tests/test_panel_tabs.py`.

## 4. Deleted test IDs (81; `hw/kicad/spike-gate/tests/`)
### test_button_zone.py (1)
- `Baseline.test_mech_outline_baseline_is_6p07_mm` (marked r46)

### test_layout_full.py (1)
- `FullBoard.test_sixteen_leds_in_one_chain` (marked r46)

### test_layout_full_r58.py (2)
- `LayoutR46Unchanged.test_r46_symbols_lie_inside_the_a3_frame` (names r46)
- `LayoutR46Unchanged.test_regenerated_netlist_equals_the_stored_one` (names r46)

### test_led_cells.py (4)
- `CapCentre.test_r46_has_no_cap_centre` (names r46)
- `Chain.test_r46_chain_is_d1_to_d16_in_order` (names r46)
- `Refs.test_new_references_are_not_in_the_stored_netlist` (names r46)
- `Refs.test_r46_cells_are_the_stored_ring` (names r46)

### test_led_cells_kicad.py (1)
- `AgreesWithPcbFull.test_cell_refs_r46_are_the_stored_board_cells` (names r46)

### test_mech_outline.py (18)
- `ProfileSwitch.test_r46_binds_the_constants_of_the_old_board` (names r46)
- `R58Profile.test_default_profile_is_r46_and_binds_the_module_constants` (marked r46)
- `R58Profile.test_led_azimuths_and_cap_shift_raise_under_r58_and_stay_under_r46` (marked r46)
- `R58Profile.test_profiles_hold_both_boards` (names r46)
- `R58Profile.test_r46_values_are_the_derived_ones_of_the_stored_board` (marked r46)
- `Table.test_antenna_strip_is_the_datasheet_length` (marked r46)
- `Table.test_every_number_has_a_source` (marked r46)
- `Table.test_housing_limit_is_66_mm_since_2026_11_28` (marked r46)
- `Table.test_led_azimuths` (marked r46)
- `Table.test_mouth_and_largest_dimension_match_the_mech_report` (marked r46)
- `Table.test_outline_is_closed_and_inside_the_limits` (marked r46)
- `Table.test_parts_are_kept_off_the_slot` (marked r46)
- `Table.test_points_in_or_near_the_slot_are_not_inside_the_pcb` (marked r46)
- `Table.test_posts_keepouts_and_cap_shift` (marked r46)
- `Table.test_region_excludes_module_and_antenna` (marked r46)
- `Table.test_slot_lies_between_antenna_end_and_the_ring_and_cuts_no_ring_led` (marked r46)
- `Table.test_top_side_tab_only_with_p1` (marked r46)
- `Table.test_values_from_the_mech_spike` (marked r46)

### test_pcb_full.py (42)
- `AntennaKeepout.test_no_movable_part_in_the_vendor_keepout` (marked r46)
- `Board.test_antenna_strip_is_free` (marked r46)
- `Board.test_board_matches_netlist` (marked r46)
- `Board.test_every_pad_is_inside_the_mech_outline` (marked r46)
- `Board.test_gate_layout_rules` (marked r46)
- `Board.test_led_ring_follows_the_mech_numbers` (marked r46)
- `Board.test_module_antenna_points_to_minus_x` (marked r46)
- `Board.test_module_pads_start_outside_the_antenna_strip` (marked r46)
- `Board.test_mouth_against_the_mech_limit_is_recorded` (marked r46)
- `Board.test_netlist_facts` (marked r46)
- `Board.test_no_mounting_holes` (marked r46)
- `Board.test_no_overlap_among_movable_parts` (marked r46)
- `Board.test_slot_is_cut_and_kept_clear` (marked r46)
- `Board.test_star_net_is_the_q3_gate` (marked r46)
- `Board.test_substitutions_are_the_documented_ones` (marked r46)
- `Board.test_t12_largest_dim_is_computed_and_limited` (marked r46)
- `Board.test_t1_led_footprint_and_pin_order` (marked r46)
- `Board.test_t2_led_ring_tolerance` (marked r46)
- `Board.test_t3_courtyards_of_led_cap_and_j1_do_not_overlap` (marked r46)
- `Board.test_two_builds_are_identical` (marked r46)
- `Board.test_usb_c_on_the_tab_facing_plus_x` (marked r46)
- `Board.test_without_p1_the_two_sided_rules_stay` (marked r46)
- `P1Board.test_bottom_paste_gerber_is_empty` (marked r46)
- `P1Board.test_dnp_spares_have_no_solder_paste` (marked r46)
- `P1Board.test_every_assembled_footprint_is_on_top` (marked r46)
- `P1Board.test_led_capacitor_long_axis_is_radial` (marked r46)
- `P1Board.test_led_capacitors_clear_j1_the_leds_and_each_other` (marked r46)
- `P1Board.test_led_capacitors_keep_out_of_the_tab_boxes` (marked r46)
- `P1Board.test_led_capacitors_sit_beside_their_led_on_top` (marked r46)
- `P1Board.test_no_movable_part_touches_the_u9_courtyard` (marked r46)
- `P1Board.test_placement_json_records_the_switch` (marked r46)
- `P1Board.test_ring_links_follow_the_capacitor_layer` (marked r46)
- `P1Board.test_sourcing_fields_on_every_footprint` (marked r46)
- `P1Board.test_spare_capacitors_are_dnp_and_out_of_the_bom` (marked r46)
- `P1Board.test_spares_are_1206_on_the_rule_that_keeps_them_at_u7` (marked r46)
- `P1Board.test_tab_azimuths_equal_the_order_script_default` (marked r46)
- `P1Switch.test_the_leds_beside_j1_are_derived_and_are_d1_and_d16_on_the_old_ring` (marked r46)
- `test_j1_footprint_has_no_silk_at_the_board_edge` (names r46)
- `test_project_switches_on_default_ignored_drc_checks` (names r46)
- `test_project_switches_on_default_ignored_erc_checks` (names r46)
- `test_u1_footprint_is_the_ti_drawing` (names r46)
- `test_u9_footprint_is_the_datasheet_land_pattern` (names r46)

### test_pcb_full_r58.py (1)
- `Guards.test_a_netlist_of_the_other_profile_is_refused` (names r46)

### test_pcb_power_check.py (1)
- `RingCases.test_the_cases_exist_for_r58_only` (names r46)

### test_pcb_quality.py (1)
- `ProfileCells.test_the_cap_layer_is_the_bottom_on_r46_and_the_top_on_r58` (names r46)

### test_pcb_ring.py (8)
- `Cells.test_r46_links_are_the_fifteen_chain_pairs_that_were_laid_before` (names r46)
- `Ring.test_cap_pads_sit_under_the_led_pads_of_the_same_net` (marked r46)
- `Ring.test_chain_links_exist_and_the_last_led_is_open` (marked r46)
- `Ring.test_data_chain_is_laid_before_the_power_stubs` (marked r46)
- `Ring.test_every_cell_completes` (marked r46)
- `Ring.test_no_clearance_or_hole_finding` (marked r46)
- `Ring.test_no_ring_via_touches_an_smd_pad` (marked r46)
- `Ring.test_two_sided_cells_link_to_the_bottom_capacitor` (marked r46)

### test_profile_guards.py (1)
- `Guards.test_a_board_of_the_other_profile_is_refused_by_every_tool_in_both_directions` (names r46)

## 5. New test IDs (7)
- `ProfileSwitch.test_r46_is_not_a_profile_any_more` in test_mech_outline.py
- `R58Profile.test_default_profile_is_r58_and_binds_the_module_constants` in test_mech_outline.py
- `R58Profile.test_the_only_profile_is_r58` in test_mech_outline.py
- `R58Profile.test_the_r46_helpers_of_the_old_board_are_gone` in test_mech_outline.py
- `RingCases.test_the_ring_cases_are_added_to_the_net_cases` in test_pcb_power_check.py
- `ProfileCells.test_the_cap_layer_is_the_top` in test_pcb_quality.py
- `Guards.test_a_board_of_the_old_46_mm_profile_is_refused_by_every_tool` in test_profile_guards.py

In addition three guards in `scripts/tests/test_ci_workflow.py` and `hw/kicad/spike-gate/tests/test_mech_outline.py` fail when r46 code, an r46 profile or a profile marker comes back (`test_the_r46_helpers_of_the_old_board_are_gone`, `test_r46_is_not_a_profile_any_more`, `test_no_profile_marker_is_registered_or_used`). Host tests of `scripts/tests/test_panel_tabs.py` and `hw/sim/scripts/test_dc_bias_caps.py` were rewritten for the single profile (the R 23 cases and the 16-capacitor values are gone).

## 6. Not run, not claimed
- GitHub CI of this commit is read after the push.
- No router run, no finishing run, no DRC on a new board: the stored board is untouched (`git diff --stat` of `board-p1/` is empty for this step).
- The frozen 46 mm board `tests/data/board-p1-r46.kicad_pcb` stays for the plan 09 button analysis until plan 09 revision 10.
