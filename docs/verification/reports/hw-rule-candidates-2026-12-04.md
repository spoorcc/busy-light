# Candidate stricter rules for schematic checks, routing and layout guidelines (research note)

- **Date:** 2026-12-04. **Author:** assistant. **Status:** Draft research note for the owner. Nothing here is Approved; no rule, threshold or file under `hw/` or `scripts/hwq/` was changed.
- **Asked by:** the owner, after the stored P1 board failed 21 of 23 rules of the plan 12 gate (`hw-quality-gate-baseline-2026-11-30.md`): "find much stricter ERC rules to improve the quality, or other design guidelines".
- **Traces:** HW-019 (Draft), HW-010, ADR-0020, ADR-0029 (Proposed), plan 12 (Draft 2), RV-023; `docs/standards/hw-quality-rules.md`.
- **Not claimed:** that the stored board is bad or good beyond the numbers below. The numbers come from a scratch script that is not stored in the repository, so they are not reproducible from the repository yet (section 4).

## 1. Answer in short
1. **ERC does not judge routing.** ERC reads the schematic. Routing quality comes from DRC, custom rules and the router inputs. The stored project's ERC state is weak (section 2), and it can be tightened. That fixes schematic defects, not copper.
2. **Most missing routing rules need data the gate does not read.** The gate loader reads straight tracks, vias and pads; it does not read zones. Reference-plane, plane-void and rail-by-pour rules are not checkable until it does.
3. **Highest leverage is on the router side, not in more rejection rules.** The picker of `run_best.sh` ranks runs by unconnected items, strict FAIL, hard findings and power-check FAIL; tidiness is only the last tie-break. The gate then rejects the winner afterwards. A best-of-N picker that ranks by the RQ counts, plus hand-scripted pre-routes of the critical nets, changes what is produced.
4. **Do not add blocking rules yet.** The gate rules of plan 12 are not proven in KiCad (canary step S6 not done) and the owner has not answered plan 12 questions 1, 2 and 4. More rules on an unproven base is more unreviewed policy.

## 2. Verified facts (read in this session)
Source of the KiCad facts: KiCad `master` source files fetched from gitlab.com on 2026-12-04: `eeschema/erc/erc_settings.cpp`, `eeschema/erc/erc_item.cpp`, `pcbnew/drc/drc_rule_parser.cpp`, `pcbnew/drc/drc_rule.h`. **This is `master`, not the tagged 10.0.6 that CI uses.** `docs.kicad.org` was not reachable from this container, so the manual was not read.

| # | Fact | Label |
|---|------|-------|
| 1 | ERC has 59 severity keys (list in section 3, E1). Defaults in `master`: four are `ignore` (`footprint_filter`, `four_way_junction`, `simulation_model_issue`, `single_global_label`), most others `warning`, a few `error`. | [doc] source, `master` |
| 2 | The stored `board-p1/busy_light_spike.kicad_pro` states 4 of the 59 ERC keys, each `warning`: exactly the four `ignore` defaults raised to `warning`. It has no `pin_map` override (default matrix). DQ-01 requires every stated severity to be `error`; it does not check which ERC keys are stated. | [local] read of the file |
| 3 | The default pin-conflict matrix has `OK` between passive pins and every driver type. `unspecified` against any type except no-connect is `WARNING`; no-connect against anything is `ERROR`. A regulator output typed `passive` therefore never conflicts with another source (this is the SQ-03 finding for U7.6 and U8.5). | [doc] source table |
| 4 | Native DRC constraint names in `master`: `track_angle`, `track_segment_length`, `via_count`, `skew`, `length`, `diff_pair_gap`, `diff_pair_uncoupled`, `connection_width`, `via_dangling`, `courtyard_clearance`, `physical_clearance`, `min_resolved_spokes`, `hole_aspect_ratio`, `solder_mask_sliver`, `bridged_mask`, `creepage`, and, apparently newer, `net_chain_length`, `stub_length`, `return_path` (syntax `(constraint return_path (layer "B.Cu") (net "GND"))`). Units, argument forms and the version that introduced each were **not** read. Guardrails section 7 listed `track_angle` and segment length as unconfirmed; the names are now confirmed for `master` only. | [doc] source, `master`; syntax [unverified] |
| 5 | TI SPRAAR7J, "High-Speed Interface Layout Guidelines" (Nov 2018, rev. Feb 2023), sections 2 and 3 read (pages 1 to 6 and 9 to 15; Appendix A not read). Rules: keep high-speed pairs over a solid GND plane, not across a split or void (2.4); pair-to-other-signal keep-out 30 mil, 50 mil to clock or periodic signals, pair-to-pair 5 W (3.1, Figure 3-2 is the USB2 case); no probe or test points on the pair; no routing near crystals, oscillators, switching regulators, mounting holes (3.2); at least 1.5 W from reference-plane voids and 90 mil from the plane edge (3.2); keep the pair symmetric and parallel (3.3); equal via count on both legs (3.9); bends at 135 degrees or more (3.11); ESD parts as close as possible to the connector and flow-through routing (3.13, 3.14). | [doc] |
| 6 | **Scope limit.** SPRAAR7J covers USB3, SATA, PCIe, HDMI and CSI as well as USB2 high speed. This product uses USB full speed (12 Mbit/s) on the ESP32-C3. Whether full speed needs controlled impedance is [unverified] (guardrails section 7). The via-stub rule (15 mil, back-drill, 3.6 and 3.7) and the 5 W rule are not justified at 12 Mbit/s. | [doc] + judgement |

Search results about review checklists (return-path check, ground via per decoupling capacitor, TI stitching via spacing about 200 mil) came from secondary pages (Microchip, Cadence, Altium, a Scribd copy). They are [secondary] and are not used for any number below.

## 3. Candidates
Columns: **Fit** is my recommendation (Adopt = put in a plan for owner approval; Defer = needs something first; Reject = does not fit this product). All thresholds are project choices until the owner approves them.

### ERC and schematic
| ID | Candidate | Evidence | Fit |
|----|-----------|----------|-----|
| E1 | Extend DQ-01 to the ERC keys: all 59 stated and `error`. Keys: `duplicate_sheet_names endpoint_off_grid pin_not_connected pin_not_driven power_pin_not_driven duplicate_pins wired_implicit_power pin_to_pin hier_label_mismatch four_way_junction label_multiple_wires label_dangling isolated_pin_label similar_labels similar_power similar_label_and_power single_global_label same_local_global_label same_local_global_power different_unit_footprint different_unit_net bus_definition_conflict multiple_net_names net_not_bus_member bus_to_bus_conflict bus_to_net_conflict ground_pin_not_ground stacked_pin_name field_name_whitespace empty_label_name empty_power_value duplicate_sheet_suffix ref_suffix_mismatch pin_map_bad_pad pin_map_unmapped_pin pin_map_duplicate_pad pin_map_stale_pin unresolved_variable undefined_netclass simulation_model_issue wire_dangling lib_symbol_issues lib_symbol_mismatch lib_part_not_released footprint_link_issues footprint_filter unannotated extra_units missing_unit missing_input_pin missing_bidi_pin missing_power_pin unit_value_mismatch duplicate_reference bus_entry_needed unconnected_wire_endpoint variant_symbol_invalid variant_symbol_incompatible`. | Fact 1 and 2. `kicad-cli sch erc --severity-all --exit-code-violations` already fails on warnings in CI, so this mainly hardens the GUI and stops a silent `ignore`. The 10.0.6 key set must be checked by a canary first. | Adopt (small) |
| E2 | Library lint: no `passive` or `unspecified` pin on an IC symbol power or output pin; every IC power pin typed `power_in` or `power_out`. | Fact 3; SQ-03 found 2 cases. SQ-03 covers rails with a policy-listed source only. | Adopt |
| E3 | Edit the pin-conflict matrix: unspecified and tri-state cells to `ERROR`. | Fact 3. Small gain over E1 and E2 (severity `error` for `pin_to_pin` turns the `WARNING` cells into failures). How one JSON key maps to the two codes (`ERCE_PIN_TO_PIN_WARNING` and `_ERROR` share the key `pin_to_pin`) was not read. | Defer |
| E4 | ERC exclusions list empty (analogue of `drc_exclusions`). | Where ERC exclusions are stored is [unverified]. | Defer until a canary shows it |
| E5 | Schematic review items of the existing standard section 5 (signal flow, block jobs). | Human review; not automatable. | Keep as is |

### Native DRC constraints in `strict.kicad_dru` (all need the KiCad canary first)
| ID | Candidate | Fit |
|----|-----------|-----|
| N1 | `track_angle` minimum 135 degrees on the USB pair, 90 degrees elsewhere (TI 3.11, RQ-03). | Defer: syntax and units [unverified]; exists in 10.0.6 [unverified] |
| N2 | `via_count` and `diff_pair_uncoupled` limits on the USB pair; `connection_width` neck minimum. | Defer: same |
| N3 | `return_path`, `net_chain_length`, `stub_length`. | Defer: appear only in `master`; may not exist in 10.0.6; the return-path constraint would answer the zone question without a zone loader |
| N4 | `via_dangling`, `courtyard_clearance`, `physical_clearance`, `solder_mask_sliver`, `bridged_mask`. | Adopt after canary: cheap, generic |

### Custom checks in `scripts/hwq` (loader reads tracks, vias, pads)
Measured on the stored P1 board (scratch script, 2026-12-04; signal nets = everything except GND, +5V, +3V3, VBUS*, VDD*):

| ID | Candidate | Measured on the stored board | Fit |
|----|-----------|------------------------------|-----|
| G1 | Share of signal track at the minimum width (0.15 mm) at most a set limit. | 100 % of 877 mm of signal track is 0.15 mm; power uses 0.25 to 0.6 mm. The floor is an owner choice (ADR-0020, 2026-11-17); a ratchet, not a hard limit, because 150 parts sit on a 58.5 mm round board. | Adopt as ratchet |
| G2 | USB pair keep-out: other-net copper on the same layer at least 0.76 mm (30 mil) edge to edge; 1.27 mm (50 mil) to clock, switcher and similar nets in the policy. | 57 segment pairs of the pair are closer than 0.76 mm to another net: VBUS 15 (F.Cu), GPIO20 RX 10 (In2.Cu), CC_OK_1A5 6 (B.Cu), CC1 4 and `+5V` 3 (In2.Cu), LED chain nets. No keep-out rule exists. | Adopt (full speed makes the number conservative; owner chooses it) |
| G3 | Pair corners at least 135 degrees. | 2 of 15 pair corners are below 135 degrees; none below 90 degrees. RQ-03 only tests 90 degrees. | Adopt for the pair |
| G4 | Pair via count equal (RQ-06 has it) and at most 2 per leg. | DP has 2 vias, DN has 4. | Adopt (RQ-06 covers equality) |
| G5 | No test point or probe pad on the pair nets. | Not measured. | Adopt (cheap) |
| G6 | RQ-05 extended to nets with more than two pads, by a Steiner estimate. | Half-perimeter proxy, not a rule: `+3V3` 2.1 times, `Net-(U9-EN)` 1.8, `VBUS_IC` 1.8, `ILIM_STEP2_EN` 1.6. | Adopt (needs a proper tree estimate) |
| G7 | Rail built by pour, not tracks: nets with 10 or more pads need a zone for most of their connection; reference-plane void checks (TI 2.4, 3.2). | `+5V`: 81 pads, 537 segments, 372 mm of track, 70 vias; 207 mm of it on In2.Cu. | Defer: the loader must read zones first |
| G8 | Decoupling pairs: a policy table that names each capacitor and the IC pin it serves, with a distance limit. | Nearest-IC-pin guessing is meaningless here (the LED bypass capacitors serve LEDs, not U7). Module capacitors measured 1.4 to 3.5 mm. | Adopt as a policy table, not as a guess |
| G9 | Via stub limit (15 mil) and back-drill. | All vias are through vias on a 4-layer board; every layer change leaves a stub. | **Reject** at 12 Mbit/s |
| G10 | 5 W pair-to-pair spacing, fibre-weave zig-zag. | One pair on the board; SPRAAR7J is for GHz interfaces. | **Reject** |

### Process and router inputs
| ID | Candidate | Fit |
|----|-----------|-----|
| P1 | Rank best-of-N runs by RQ counts (and G2 to G4) before the power-check and tidiness tie-breaks, so the router run that is kept is the tidier one. | Adopt |
| P2 | Pre-route and lock the critical nets (USB pair, CC lines, LED data) through the pcbnew API before Freerouting runs; give Freerouting net-class widths, via cost and layer direction. Today the USB pair is autorouted: 38 mm (DP) and 34 mm (DN), mostly on In2.Cu; TI advises outer layers with an adjacent GND layer (3.2). | Adopt (needs its own plan; touches the generators) |
| P3 | Placement rules first: ESD part next to the connector (RQ-07 passes today), decoupling pairs (G8), block clustering. Routing follows placement. | Adopt with G8 |
| P4 | Pre-merge visual read of the rendered layers by someone who did not generate the board. | Keep (standard section 5) |

## 4. What this note does not support
- The gate rules are not proven to load in KiCad (plan 12 step S6). No `kicad-cli` is in this container, so ERC, DRC, the strict rule file, E1 against 10.0.6 and every native constraint were **not run**.
- The measurements of section 3 come from a scratch script that is not in the repository. It splits power and signal nets by name, measures edge-to-edge gaps by segment geometry, and ignores zones and arcs. Turning any of them into a rule needs code with tests (CLAUDE.md rule 6) in a plan that the owner approves.
- A threshold set from numbers measured on the stored board passes that board by construction. The thresholds of G1 to G4 must come from a source or an owner choice, not from these numbers.
- TI SPRAAR7J Appendix A (device-specific rules) and the KiCad manual were not read. No Espressif or JLCPCB page was read again in this session.
- Several candidates conflict with Approved or Accepted text if turned into blocking rules; plan 12 section 7 already lists five such conflicts. The candidates here add none of their own, but G1 touches the owner choice recorded in ADR-0020.

## 5. Questions for the owner
1. Do E1, E2, G2 to G5 and P1 go into a new plan (plan 14), with P2 as a separate plan because it changes generators?
2. Should the plan 12 questions 1, 2 and 4 be answered first, so the new rules have a settled base?
3. Is the USB pair a full-speed-only design, so that G9 and G10 stay rejected?
4. May the container get access to `docs.kicad.org`, or may a KiCad 10 run (a canary) happen on the owner's side, so that N1 to N4 can be verified?
