# P1 revision 8 implementation log (plan 11)

One row per step: red and green runs, commands, what was not run. Written by the assistant; not an approval record.

| Step | Date | What | Red | Green | Not run |
|---|---|---|---|---|---|
| S1 item 1 | 2026-12-05 | Profile markers `r58`, `r58r8`, two CI steps (HW-008) | 3 failures, 1 error in `ProfileSteps` | `python3 -m unittest scripts.tests.test_ci_workflow`: 14 OK (host) | CI workflows |
| S1 item 2 | 2026-12-05 | Per-profile rule lists, markers | 7 of 8 new tests failed on old `src/` | container, default `-m "not r58r8"`: 691 passed, 1 failed, 1 skipped; `P1_PROFILE=r58r8 -m "not r58"`: 678 passed, 1 failed, 1 skipped. Same failure in both: `test_kikit_reads_the_outline...`, cause not confirmed | ruff, mypy |
| S1 item 3 | 2026-12-05 | `R_1206_Kelvin`, G-K1 coupon script | 1 failure, 9 errors | `tests.test_custom_fp_kelvin` OK; coupon DRC 0 violations, 0 unconnected (host) | library parity, `footprint_filters_mismatch` (need S2 symbol); JLCPCB preview (owner) |
| S1 item 4 | 2026-12-05 | `SOURCING["B3U-1000P"]`, B3U courtyard and pads | `test_sourcing`: 1 failed, 15 passed | 16 passed (host). `test_b3u_courtyard_and_pads` not red-first (pins existing constants) | pinned container image |
| S1 item 6 | 2026-12-05 | `src/rev8_room.py`, `tests/test_rev8_room.py` (room figures and floors) | **not run red**: module and test were written together | host, `python3 -m unittest tests.test_rev8_room` with `PYTHONPATH=src`: 12 OK | container run; ruff, mypy (not installed on the host) |

## Room figures (S1, stored board geometry, r58r8 keep-outs, placer margin 0.27 mm, grid 1.0 mm, one part alone, no part in the land read)

| Part | Rule limit (mm) | Room (mm2) | Legal centres on the grid | Legal states (2 rotations) |
|---|---|---|---|---|
| U8 | 8.0 to U9 +3V3 | 13.4 | 14 | 22 |
| C6 | 6.0 | 13.3 | 15 | 23 |
| C55 (C33 extent) | 4.0 | 6.4 | 6 | 11 |
| U6 | 4.0 to J1 VBUS | 11.5 | 9 | 18 |

Joint combinations of U8, C6, C55 (one state each, no rectangle overlap): 488. The reviewer of plan 11 C2 counted 15 / 15 / 6 / 9 centres and 639 combinations; U8 (14), C6, C55, U6 agree within one centre, the joint count differs (rotation handling and region details not compared). The same figures result under `r58`. Floors hold: every part has at least 1 centre and the joint count is at least 1. Packing against the parts already in the land is not read here; S4 reports it.

## S1 item 5: evidence reads (2026-12-05)

| Read | Source (page) | Result | Second reader |
|---|---|---|---|
| B3U land vs library | Omron catalogue A162-CN1-04, page 2 (rendered) | Vendor land: outer span 4.2, gap 2.6, pad height 1.7 (all +-0.1); pad length 0.8 and centre +-1.7 are derived, not printed. Library: pad 0.9 x 1.7 at +-1.7, courtyard 4.8 x 3.3, Fab 3.0 x 2.5. Differences: pad length, span and gap exactly 0.1 mm each (library pad wider by 0.05 mm per side), height and centre 0. None above 0.1 mm, so the step does not stop; three sit at the limit | A separate agent read the same page blind and got the same numbers; it derived pad length and centre the same way. Not the owner, not a recorded HW-012 verification |
| B3U reflow | Omron English catalogue A162-E1-03 (2006 print, chipdip copy; the Omron Japan URL answered Access Denied), page 3 | Peak 260 degC max, above 220 degC 60 s max, preheat 150 to 180 degC for 60 to 120 s (graph labels; only "260 max." is text). Twice at most, 5 min apart (page 5, general safety text). Cannot be washed. Added to `sw-b3u-1000p.yaml`; `used_in` stays empty | Second agent confirmed the graph numbers on page 3; it did not check page 5 |
| TUSB321 `Rp_ODext` and sink | `tusb321.pdf` page 5, rendered | 200 kohm stands in the TYP column; the table gives no min or max and no rule. VOL 0.4 V max at IOL = -1.6 mA is the only sink figure; no continuous or absolute sink current is stated. R1 and R28 in parallel (50 kohm) pull about 0.1 mA from 5 V when OUT1 is low, 1/16 of the test current. Existing claims already match; no file change | none |
| 3V3 layout text | `tlv757p.pdf` 7.4.1; `esp32-c3-hardware-design-guidelines.pdf`; `esp32-c3-mini-1.pdf` section 11 | TLV757P: "Place input and output capacitors as close as possible to the device." Espressif guide: 0.1 uF "close to the pin(s)" and 10 uF on VDD3P3 (chip level). **No distance in mm in any of the three.** The 8.0, 6.0 and 4.0 mm limits stay judgement | none |
| Stackup | `https://jlcpcb.com/impedance` fetched with curl (HTTP 200, 335 kB), text read | The "No requirement" 4-layer 1.6 mm stackup and `JLC04161H-7628` have the same numbers: copper 0.035, prepreg 7628 0.2104, L2 0.0152, core 1.065, L3 0.0152, prepreg 0.2104, copper 0.035 mm. Many other ids exist (1080, 2116, 3313 and letter variants). Recommendation for ADR-0028: `JLC04161H-7628`; the owner or ADR decides. No file change | none |

Not done: HW-012 `verified` status for any B3U claim; the HW-018 limits stay brackets; the S2 symbol checks. `check_part_evidence.py` run with a throw-away pylib: 71 errors, the same count as before my change; all are other files whose PDFs are missing from the datasheets folder. The B3U file adds none.

## S2 (plan 11 S2 = plan 13 S4), 2026-12-05

G-K1 skipped by the owner (journal `2026-12-05-owner-decisions-s2-start.md`). Commit per step when asked.

| Sub-step | Command | Result |
| --- | --- | --- |
| 1 counts test, red | `cd hw/kicad/spike-gate && P1_PROFILE=r58r8 PYTHONPATH=<pylib> python3 -m pytest -q -p no:cacheprovider tests/test_rev8_counts.py` (pytest 3.13 wheels from `scripts/requirements-fab-test.txt`, host run, no container needed) | 5 failed, 1 passed. Red for the intended reason: `full-r58r8.net` is still the 144-part copy of `full-r58.net`. The passing test checks that the stored `r58` netlist stays 144 parts and 78 named nets. |
| 2 and 3 profile data and additions (one pass; owner's commit split A = tables, B = new parts is still possible from the diff) | `layout_full.py`, `pcb_rules.py`, `pcb_full.py` edited; `tests/data/full-r58r8.net` regenerated in the KiCad container: `KC_MOUNT=<scratch> KC_PYTHONPATH=<pylib> P1_PROFILE=r58r8 sh run_in_kicad.sh sh -c "python3 src/layout_full.py <out>/full.kicad_sch <out>/intent.json && kicad-cli sch export netlist --format kicadsexpr -o <out>/full.net <out>/full.kicad_sch"` (kicad-cli 10.0.8, same text as the host kicad-cli 10.0.8) | `test_rev8_counts.py` 6 passed (133 parts, 70 named nets, 118 assembled). `r58` sheet rebuilt with the new code is byte-identical to the one built from `HEAD`. `P1_PROFILE=r58r8 SPIKE_ALLOW_KNOWN_OPEN=0 sh run_full.sh`: ERC 0 findings (strict), 70 intent nets = 70 drawn nets, deterministic. |
| 2 and 3 tests | host run, `PYTHONPATH=<pylib>`, one test file per process, `-m "not r58"` under `P1_PROFILE=r58r8` | New: `test_layout_full_r58r8.py` (22), `test_pcb_r58r8.py` (4, one annealing iteration, 21 of 21 rules resolve, R22 pad nets, TP8 to TP12 on B.Cu), 6 new tests in `test_profile_rules.py`. Gate-specific tests of `test_layout_full.py` (16), `test_gate_logic_full.py`, `test_readback_margin.py`, `test_ilim_steps.py`, `test_sourcing.py` now carry the `r58` marker. Result: `r58r8` every file passes; default `r58` every file passes except `test_board_p1.py` (1 failed, 11 passed: `test_panel_tabs_keep_3_mm_from_every_capacitor`, which also failed on the host before any S2 edit). The three `r58r8`-marked files are deselected under `r58`. |

Placements of the new parts (assistant's choice, `layout_full._PLACE_REV8`; the sheet is not a product drawing): R28 beside R1, C55 above U9, C56 beside U2, C59 above U10, R22 box symbol at (400, 150) with TP11 and TP12 on its sense pins, TP8 and TP10 beside the rail test points at x = 400, TP9 on the CC_OK_1A5 wire beside U2. Pin ties: C55 to U9 pad 3, C56 to U2 pin 5, C59 to U10 pin 5 (weight 4.0). R28 is in the U1 block. R28 is not in `fab_check.must_place` (sub-step 5, test `test_r58r8_must_place_drops_exactly_the_removed_gate_parts`).

Not checked by a tool: mypy and ruff do not cover `hw/kicad/spike-gate/src`, so the new code there is checked by the tests only.

Not run: sub-steps 4 (partly: the netlist is generated and strict ERC is 0, but the GPIO test is a netlist test and the library parity run is not done), container suite; CI; the full-board DRC of the new footprint.

### Sub-steps 5 and 6 (2026-12-06)

All runs on the host, `PYTHONPATH=<pylib>`, one test file per process.

| Item | Result |
| --- | --- |
| `scripts/fab_check.py`: `ilim_values(profile)`, `must_place(profile)`, `run_checks(..., profile)`, `--profile r58\|r58r8` (default `r58`, no environment variable) | `scripts/tests/test_fab_check.py`: 39 passed (was 32). The red run before the code: `AttributeError: module 'fab_check' has no attribute 'ilim_values'`. `r58` tables unchanged (a test compares them). `r58r8`: `R_ILIM1 = "16.2k 0.1%"` only; `must_place` = `MUST_PLACE` minus U3, U4, U14, U15, R_ILIM2, R_ILIM3; R28 not in it; every must-place ref is in `full-r58r8.net` (133 refs counted from the file). |
| `sourcing.py` entry `"16.2k 0.1%"`: Yageo `RT0603BRD0716K2L`, 0603 thin film 0.1 %, 25 ppm/K, **LCSC C728583** (added 2026-12-06 after a search and two page reads) | `test_sourcing.py` 15 passed under both profiles. The JLCPCB page was read in full and lists the part as Extended; the LCSC page agreed through a model summary of its second half. **Neither page showed stock or price**; "5,140 in stock" comes only from a search snippet of another LCSC page, so the stock stays an open check before the order (RV-024 OB-8). Earlier on 2026-12-06 the entry had no LCSC number; the test then pinned the empty value and now pins C728583. `full-r58r8.net` was regenerated for the new field (strict ERC 0, 70 = 70 nets, deterministic). |
| `scripts/test_check_part_evidence.py`, temp-copy case (copy of `hw/evidence/parts`, `used_in` refs of the removed parts dropped, checked against `full-r58r8.net`) | 2 new tests pass: the stored files name 14 stale refs against the `r58r8` netlist, all inside the removed set (R_ILIM2, R_ILIM3, R2 to R5, R14, R15, U3, U4, U14, U15); the temp copy has none. Stored evidence files are not edited (S6). **The file has 5 other failures that I did not cause**: `hw/evidence/parts/sw-b3u-1000p.yaml` does not parse (`mapping values are not allowed here`, line 84, column 156; file from commit 9aff5ed), so the tests of the committed evidence fail. Not fixed here. |
| Annex C disposition (freeze) | Dated header "HISTORICAL (frozen 2026-12-06, plan 13 S4)" in `readback_margin.py`, `gate_rework_levels.py`, `sw005_holdoff_timing.py`, `gen_gate.py`, `check_gate.py`, `run_gate.sh`, `amendment2_numbers.py`, `ilim_switch_leakage.py`; `tests/test_frozen_gate_files.py` (4 passed) keeps the headers, keeps `ilim_steps.py` unfrozen and keeps the tests of the frozen models in the tree. Their own tests still pass (8, 6, 5, 29 with `GATE_NET=tests/data/gate.net`, 4, 5). Deletion stays at plan 11 S6 on the owner's word. Annex C text itself is not edited (plan 13 is Approved). |
| `scripts/hwq/policy/busy-light-p1-r58r8.json` (new, provisional, owner reads it; not wired into `ci_hw.sh`) | `scripts/tests/test_hwq_policy_r58r8.py`: 6 passed (red first: 4 failed, file missing). Equal to the stored policy except that VDD_U14 and VDD_U15 are gone and `board_profile` is `r58r8`; every ref, rail, source pin, MCU pin name and diff-pair net exists in `full-r58r8.net`. All other `test_hwq_*` files pass. |

Not run: library parity of the Kelvin symbol and footprint pair; DRC of the Kelvin footprint on a full board; the container test suite; CI; `gate.py` with the new policy on an `r58r8` board (no such board exists before S6); `check_docs_style.py` and `readme-refresh` (no user text and no stored board changed).

## S3 (plan 11 S3: new checks, placer band, test points), 2026-12-06

Host runs, `PYTHONPATH=<pylib>`, one test file per process, under both `P1_PROFILE=r58` and `r58r8` unless stated. Red runs were seen first for `copper_checks`, the picker key, `MULTI_VIA`, the placer band, `BandSetup`, `pcb_testpoints` and the `fab_p1.sh` text test; `layout_gate.py` and its tests and `ReportCases` were written in one step (red run not observed).

| Item | Result |
| --- | --- |
| `pcb_layout_check.copper_checks` (`strip` 3.0 mm, `vias` at least 2), `build_document`, exit codes | `test_pcb_layout_check.py` 32 passed. The stored `r58` board is red on both checks by a direct call (strip gap below 1.0 mm; one connected via at U7 pad 6) and still exits 0 at the default profile. A missing copper item counts in `missing` and gives exit 2. |
| `pcb_pick` key `(unconnected, strict, hard, copper_failed, rule misses, power, tidy)`; `main` exit 0 needs indices 0 to 3 equal 0 | `test_pcb_pick.py` 17 passed. The old `main` test now mocks the measuring callables (its boards are text files). |
| `MULTI_VIA` (`pcb_rules.multi_via`, `Stitcher.joined_vias`, `stitch_multi`, unconditional job for listed pads) | `test_pcb_check_stitch.py` 32 passed: two distinct vias for a pad without one, exactly one more for a pad with one, none for a pad with two, failure when no room, the CLI gives U7 pad 6 two vias under `r58r8` and one under `r58` with distinct uuids after `normalise_uuids`. |
| Placer band (`Placer.band_rects`, `pcb_full.band_rects`, `band_pads`) | `test_pcb_place.py` 28 passed (pad edge 2.90 mm illegal, 3.05 mm and exactly 3.0 mm legal, both sides, rotation, no band under r58). The one-iteration `r58r8` build keeps `strip` met; that integration test is a smoke test, because one annealing iteration may not move a part near the strip anyway. |
| `layout_gate.py` and `fab_p1.sh` labels ("placement rules", "copper checks") | `test_layout_gate.py` 10 passed; `test_fab_p1_script.py` 9 passed. `fab_p1.sh` itself was not run (needs the KiKit container flow). |
| `pcb_power_check.report_cases` (U8 pin 5 to U2 and U10, key `report`), `trunk_length_mm` | `test_pcb_power_check.py` 27 passed; neither `fab_p1.sh` nor the picker reads `report` (a test with a failing report case). |
| `pcb_testpoints.check` (net, B.Cu, pad at least 1.0 mm, BOM and CPL exclusion, B.SilkS label, spacing 2.5 mm) | `test_testpoints_rev8.py` 9 passed; on the one-iteration `r58r8` build TP1 to TP12 pass all but label and spacing (not yet checkable). |
| `pcb_fix` keeps both U7 vias | `test_pcb_fix.py` 22 passed: a finding elsewhere removes no via; a finding that names one via removes only that one. This is a unit test of `ripup_clearance`, not a run of `pcb_fix auto` on a routed board. |

Not done in S3: the router lever (plan 11: three mechanisms to try with the pinned Freerouting jar on a toy board). It is only needed if `strip` fails on a routed board, so it waits for the S5 result.
Not run: the container suite and CI for these commits (CI results are in the pull request, not here), `fab_p1.sh`, DRC.
