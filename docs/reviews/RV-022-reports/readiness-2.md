# RV-022 pass 4: implementation readiness of plan 11 (draft 3)

- **Subject:** `docs/plans/11-p1-board-revision-8.md` (plan 08 revision 8), draft 3, and the files it references.
- **Question asked (egm-review step 4):** could the plan be implemented exactly, without asking questions? Paths, data structures, signatures, nets and dimensions verified against the repository; every deliverable checked for a test or verification that can fail.
- **Reviewer:** fresh subagent, same model family as the author (not independent of the AI-written plan). It had read the pass 3 report (`readiness.md`) to see which gaps draft 3 claims to close, and re-checked each claim against the repository itself. Date 2026-11-29.
- **Written early and extended as the checks ran;** this is the final text.

## Verdict: NO-GO (one blocking gap, easy to fix)

Draft 3 is much closer than draft 2. All six pass 3 blockers (B1 to B6) are resolved in the text and the resolutions fit the code (section 3). Every path, count, net and dimension I recomputed is right (section 2). The plan is **not** ready to implement exactly because of **one blocking gap** (section 1): step S2 tells the implementer to add the `used_in` references of the new parts to the evidence files, and the root `pytest` (host job `python-tools`) checks the committed evidence against the **stored** `full-r58.net`, which the plan keeps until S6. Following the sentence literally turns the root suite red at S2 and keeps it red to S6, which is what the profile design (section 4 of the plan) exists to prevent. I ran the check: it exits 1. The fix is two sentences.

Fifteen non-blocking gaps follow (section 4). An implementer can resolve them by running the suites or by precedent, but they should go into the same redraft.

Process precondition, not a plan gap: S0 ends with the owner approving the plan, HW-006, HW-009, HW-018 and the amendment texts and answering section 9 (nine questions, each with a recommendation). CLAUDE.md rule 1 bars any `hw/` change before that, so "without asking questions" holds only for S1 onward, on the recommended answers.

## 1. Blocking gap

### B1. S2 adds evidence `used_in` references that the root pytest checks against the stored r58 netlist
- **Concerns (plan sentences):** S2 Files column, "the `used_in` of the evidence files for R28, C55 to C59 and TP8 to TP12 (they fail against `full-r58.net`, so they are added here with the netlist)"; C8, last bullet, "`check_part_evidence.py` is not in CI ... the new 0402 parts and test points are covered by the netlist-and-evidence test of S2 only"; S2 gate, "the stored-board tests ... stay green"; section 7, "the stored `full-r58.net` stays for the stored board".
- **Evidence:**
  - `scripts/test_check_part_evidence.py::test_committed_evidence_checks_against_the_r58_netlist` runs `check_part_evidence` over the committed `hw/evidence/parts` with `--netlist hw/kicad/spike-gate/tests/data/full-r58.net` (not a subset netlist) and asserts exit 0. `pyproject.toml` has `testpaths = ["scripts", ...]`, and the `python-tools` job of `ci.yml` runs `pytest` once (`test_the_root_pytest_is_one_run` pins that). So the script is in CI through this test, and the plan's "not in CI" is wrong.
  - `check_part_evidence.py` (lines 449 to 460) raises an error for every `used_in` reference that is not in the netlist unless `--subset-netlist` is given.
  - **Dry run, repository untouched:** I copied `hw/evidence` to the scratchpad, added `R28` to the `used_in` of `resistors.yaml`, and ran `check_part_evidence.py --netlist full-r58.net --evidence-dir <copy>`. Baseline: "0 error(s)". With R28: "1 error(s)", exit 1.
  - The test cannot be deselected with a marker: the root `pytest` runs without `-m`, and the plan's two-step marker scheme applies to the spike-gate suite only.
  - The "netlist-and-evidence test of S2" that the plan names does not exist; the only such test is the one above, hard-wired to `full-r58.net`.
- **Why blocking:** a literal reading gives a red root suite from S2 to S6 (CLAUDE.md rule 11 and the plan's own rule "no commit adds a failure"), and the replacement test is undefined. The choice (defer to S6, or make the test profile-aware) is a design decision of the plan.
- **Fix:** pick one and write it into S2 and C8. (a) Add the new `used_in` references at S6, with the netlist swap, and say that `scripts/test_check_part_evidence.py` keeps reading `full-r58.net` until then. (b) Put `scripts/test_check_part_evidence.py` into the S2 Files column and give it a second case for `full-r58r8.net` with the evidence set of that profile; say how the r58 case copes with refs that exist only in r58r8 (for example `--subset-netlist`). Replace "not in CI" by "runs in the root pytest through `scripts/test_check_part_evidence.py`".

## 2. What I verified (true unless a gap says otherwise)

| Claim in the plan | Check | Result |
|---|---|---|
| 144 parts, 91 nets, 78 named, 150 footprints on the board | parsed `full-r58.net` and the stored `.kicad_pcb` | exact |
| R max 27, C max 54, TP max 7; R28, C55 to C59, TP8 to TP12 free | netlist refs | exact |
| 134 assembled today; 140 after (155 - 12 TP - J1 - C4 - C32) | arithmetic on the refs | exact |
| 22 rules today (16 + 6), nine new gives 31, `("U6","J1:VBUS",8.0)` exists | `pcb_full.py` lines 221 to 236 | exact |
| 69 movable parts become 80 | 144 - 75 fixed (36 LEDs, 36 caps, J1, U9, SW1); 69 + 6 + 5 | exact |
| U2, U3, U4, U10 each have `+3V3` on pin 5 (so the C56 to C59 ties name pin 5) | netlist | exact |
| R1 pin 1 `VBUS_IC`, pin 2 `/CC_OUT1_N`; drawn at `layout_full.py` line 504 | netlist, source | exact |
| `PLACE_MARGIN` 0.27, `MARGIN_EXT` 0.25, `part_sides` puts every `TP*` on B | `pcb_full.py` | exact; TP8 to TP12 go to B with no code change |
| `_centre_radius` gives 4.2 (B3U), 6.4 (TL3342), 4.0 (4.0 x 3.5) | ran it | exact |
| No cap pose changes with the 4.8 x 3.3 courtyard | ran `led_cells.cap_assignment()` with both | identical (36 cells) |
| B3U footprint: pads "1" and "2" 0.9 x 1.7 at x = +-1.7; pad names equal the `SW1` pins 1 and 2 | library file from the pinned image layer | exact |
| `R_1206_3216Metric` land 1.125 x 1.75 at x = +-1.4625 (roundrect); comment in `pcb_full.py` line 228 says 1.475 | library file, source | exact; plan's "rectangular halves" is a stated choice |
| `TestPoint_Pad_D1.5mm` exists (circle 1.5 mm, no paste) | library file | exact |
| `Device:R_Shunt` is in the image (7 matches); pin meaning as pass 3 read it | grep of `Device.kicad_sym` | the box-symbol decision is right |
| Antenna strip x from -28.496 to -23.896; U9 pad 3 at 3.80 mm from its edge | `mech_outline.antenna_strip()` | exact |
| Stored board: 223 vias, TP1 to TP7 on B.Cu, minimum TP spacing 3.60 mm | parsed board text | exact |
| Room figures: C55 6 centres at d = 4.0; U8 16 at 8.0 and 7 at 6.0 on the 1.0 mm grid | my own pure-Python count with `movable_region_ok`; also with the U9 courtyard mask and with a 3.0 mm `+3V3` pad band | matches the reviewer's 6 and 15; the mask and the band remove no centre |
| `pcb_pick` key is lexicographic; `layout` is index 3 today; `main` exits 0 on `s[0..2]` | source, `test_pcb_pick.py` | the plan's index-3 insertion is consistent with the code |
| `pcb_power_check.main` fills `nets` from `cases()`; `fab_p1.sh` and `power_fails_from` read only `nets` | source | a separate `report` key is feasible |
| `pcb_layout_check.main`, `fab_p1.sh` (calls it, exit 2 dies, exit 1 labels "placement rules") | source | as described |
| `pcb_stitch.main`, `stitch_at` second branch, `via_ok`, `unconnected_pads`, `vialess_island_pads`, `RIPUP_KINDS` | source | as described |
| `pcb_rules.placement_profile`, `require_profile`; `fab_p1.sh` compares the board profile with `P1_PROFILE` | source | generic, accepts `r58r8` |
| `test_ci_workflow.py` lines 108 to 112 forbid markers; `check_one_run` forbids `-m "not` | source | exact (but see N2) |
| Owner answers A-1, A-4, A-7, A-9, A-10, A-11 and B-4 as cited | journal tables | exact |
| HW-001 parenthesis, HW-017 "footprint stays" sentence, `rlm12.yaml` line 86, TC-206 "TBD", ARCH-004 text | read | exact |
| HW-006 and HW-009 Draft; SYS-020, SYS-023, SYS-038 exist; ADR-0028 and HW-018 are free numbers | grep | exact |
| `python3 -I scripts/check_traceability.py` and `check_docs_style.py` with the plan in the tree | ran | 288 items, 0 errors, 0 warnings; no style findings |
| A6 environment: 4 CPUs, 15 GB RAM, about 8.2 GB free disk, Java 25, Docker daemon down | ran | as stated |

## 3. Pass 3 blockers: is the draft 3 resolution complete?

| Pass 3 gap | Draft 3 text | My check |
|---|---|---|
| B1 Kelvin symbol | generated box symbol, pins 1 and 2 current, 3 and 4 sense; agreement test | resolved; the S1/S2 split of the test is N11 |
| B2 `+3V3` placer exclusion | `band_pads` per part, check in `Placer.legal`, `pcb_place.py` and `test_pcb_place.py` in S3, synthetic test at 2.90 and 3.05 mm | resolved in behaviour; interface unnamed (N7) |
| B3 gating of the new checks | run only under `r58r8`; direct call for the red evidence; stored board still exits 0 | resolved |
| B4 report-only power cases | `REPORT_CASES`, `report` key, S3 | resolved; "trunk length" undefined (N8), no mechanism for the `fab_p1.sh` half of the test (N6) |
| B5 picker key | `copper_failed` at index 3, criterion among equal earlier elements | resolved |
| B6 room test | values pinned at 1 mm2, floors | resolved; my numbers agree with the reviewer's |

## 4. Non-blocking gaps (fix in the same redraft)

- **N1 `test_rev8_counts.py` (section 8, Counts row).** It is meant to derive the 140 from the netlist "by the `fab_check` exclusion rules". `fab_check.exclusion_reason(fp)` needs a `Footprint` with `attrs` (`smd`, `through_hole`, `dnp`) read from a board file; a netlist has only footprint ids. The attribute derivation (TP prefix, J1 by footprint, C4 and C32 from `pcb_full.DNP_REFS_P1`) is not given, and the file has no path and no Files entry in S1 or S2.
- **N2 `scripts/tests/test_ci_workflow.py`.** The plan names lines 108 to 112 and `check_one_run`. Line 104 (`assertNotIn("P1_PROFILE", WF.read_text())` in `test_the_root_pytest_is_one_run`, which reads the whole of `ci.yml`) also fails once step 2 carries `P1_PROFILE=r58r8`. Name it.
- **N3 S1 gate "tests green on both profiles".** `full-r58r8.net` appears only in S2. Under `P1_PROFILE=r58r8` at S1 every test that calls `netlist_path()` has no file. Say that S1 copies `full-r58.net` to `full-r58r8.net` (the two profiles are identical at S1).
- **N4 `SW1_COURT_MM` is profile independent.** S1 changes it for the stored r58 board, whose SW1 is still the TL3342 (8.5 x 6.0). Two r58 tests pin the old value: `test_mech_outline.py` line 125 and `test_led_cells_kicad.py::test_sw1_courtyard` (reads `SW_SPST_TL3342.kicad_mod`); `test_centre_radius_is_the_smallest...` hard-codes the 8.5 x 6.0 box. "The stored board and its tests stay on r58" is therefore not literally true for this constant. List the three tests and say they flip at S1.
- **N5 The `r58` marker list is incomplete.** The plan lists `test_board_p1.py`, `test_pcb_power_check.py`, `test_pcb_sourcing.py`, `scripts/tests/test_fab_check.py`. Other spike-gate tests read the stored board or hard-code r58 facts: `test_pcb_check_stitch.py`, `test_pcb_full_r58.py` (144, 22), `test_pcb_rules.py`, `test_layout_full_r58.py`, `test_led_cells_kicad.py` (`STORED_NETLIST`, `R58`, 69), `test_lib_tables.py` (`cls.p1 = netlist_path() == netlist_path("r58")` selects one annealing iteration, so under `r58r8` it would run 16 seeds of 160,000). `scripts/tests/test_fab_check.py` is listed, but it is never run with `-m` (the root job and `fab-release` run it unmarked), so its marker does nothing.
- **N6 `fab_p1.sh`.** (a) The plan says the "snippet of `fab_p1.sh` that turns the JSON of `pcb_layout_check` into labels moves" to `scripts/layout_gate.py`. No such snippet exists: today the label comes from the exit code (`rc == 2` dies, any other non-zero adds `placement rules`). The helper is new code. Its contract (arguments, output, exit codes, how the script appends to `failed[]`) is not given. (b) `test_fab_p1_script.py` asserts the literal `failed+=("placement rules")`; that assertion must change. (c) "A test with a failing report case shows both still pass" has no mechanism for the `fab_p1.sh` half: the power gate is an inline heredoc that no test can import.
- **N7 Placer interface.** `band_pads` is named, but how the strip or band rectangle reaches `Placer.legal` (constructor or `place()` argument, frame, side mirroring) is not. The synthetic test in `test_pcb_place.py` needs that interface.
- **N8 `REPORT_CASES` "trunk length in mm of track".** Not defined (total `+3V3` track, or the path from U8 pin 5 to the load). Also `case_result` treats any key with a colon as a ring case (no full-width rule); say whether that is intended for `+3V3:U3`.
- **N9 Test-point finished-board test.** Pad size, `B.Cu`, BOM and CPL exclusion, `B.SilkS` label and 2.5 mm spacing for TP1 to TP12. The S3 row mentions a "TP label and spacing test" with no file; it can only run on a finished r58r8 board, which exists at S5; it is not in the S5 acceptance list (a) to (i); no existing test reads these properties (`test_board_p1.py` checks only that parts on the bottom are `TP` or `FID`). A winner that lacks a label would be found only at S6. Add it as (j) and name the file.
- **N10 G-K1.** "The owner runs the JLCPCB preview (a one-part coupon board is enough)". No step produces a coupon board (Gerber, BOM, CPL with `R_1206_Kelvin`), and CLAUDE.md rule 12 forbids asking the owner for GUI work. The alternative branch ("accepts in writing the cost of a rerun") works, so this does not block; add a coupon generator under `scripts/` with a test, or drop the first branch.
- **N11 `test_custom_fp_kelvin.py` is an S1 file, but half of it needs the symbol.** The box symbol is drawn by `layout_full.py` / `layout_sch.box_symbol` (S2, not in the S1 Files column). Say which step owns the pin table (for example a constant in `custom_fp.py` that the test and `layout_full.py` both read).
- **N12 `tp9`.** "On any layer ... planes under the pad not counted": the text exempts inner zones only, so F.Cu and inner tracks or pads directly over the pad count by XY distance; say that is intended. There is no placement or router lever for it (only the S5 stop rule). The plan already records that In2 lies one prepreg layer under a B.Cu pad, so the 0.5 mm rule does not bound the plane leakage.
- **N13 Consumers of per-profile constants not named.** `pcb_quality.py` line 210 uses `pcb_rules.BLOCKS` (tie-break key); `test_pcb_full.py` lines 75 to 145 and `test_pcb_full_r58.py` line 357 use `INPUT_PATH_RULES`, `LAYOUT_RULES`, `PIN_TIES`, `BLOCKS`; `test_led_cells_kicad.py` keeps its own copy `J1_SIDE_RULES` with U6 at 8.0. None is in a Files column.
- **N14 `MULTI_VIA` second via.** `Stitcher.put_via` and `add_track` key their uuid by `"stitch:via:%s:%s" % (ref, num)`; two vias on U7 pad 6 get the same uuid, and `normalise_uuids` keeps duplicates (the dogleg uses a `:b` suffix for this reason). Also not stated: whether a missing copper item (exit 2) counts in `missing` or `copper_failed`, so that `pcb_pick` cannot rank a board without TP9 as 0.
- **N15 Smaller items.** CHANGELOG only at S6 (rule 13); the S4 "room per rule and per part already in each land" printout has no tool or file; the S3 router lever is an experiment with the jar not yet downloaded (the plan says so); `led_cells.py` is in the S1 Files column although the plan says it is not edited (if edited, it is under `ruff` and strict `mypy` by path in CI); `test_profile_guards.py` has no row for "an r58 board is refused under r58r8".

## 5. Deliverable to verification map (can it fail?)

| Deliverable | Verification in the plan | Can it fail? |
|---|---|---|
| Counts 155 / 80 / 140 / 31; 144 / 78 / 22 unchanged | netlist tests; `test_rev8_counts.py` | yes; the 140 method is N1 |
| R28 (connectivity; not in `MUST_PLACE`) | connectivity test with R1, then R28 removed | yes |
| C55 to C59; rules resolve (31) | netlist and resolution tests | yes |
| U6 limit 4.0; nine new rules | `pcb_layout_check` on every placed board | yes |
| Room test | pinned values and floors | yes (my numbers agree) |
| `R_1206_Kelvin` footprint | envelope, gap, courtyard, strict DRC | yes |
| Kelvin symbol and pin-to-pad agreement | `test_custom_fp_kelvin.py` | yes; step split N11 |
| Sense nets two pads each | netlist and geometry test | yes |
| `+3V3` pad exclusion (placer) | `test_pcb_place.py` synthetic part | yes; interface N7 |
| `strip`, `vias`, `tp9` checks | synthetic boards, red on the stored board by a direct call | yes |
| Stored board still exits 0 | test of the gate flow | yes |
| Picker key | `test_pcb_pick.py` | yes |
| `fab_p1.sh` labels | `test_layout_gate.py` on JSON | yes for labels; power half N6 |
| Report-only far-load cases | `test_pcb_power_check.py` pins the key | yes for the key; content N8 |
| Test points TP1 to TP12 | finished-board test | **not scheduled where it can run (N9)** |
| SW1 B3U (constants, golden `cap_assignment`, sourcing) | container and unit tests | yes; N4 |
| `MULTI_VIA` and `pcb_fix` keeps both vias | unit tests, red then green | yes; N14 |
| Evidence files (`used_in`, B3U, Kelvin name) | `check_part_evidence` | **no: breaks the root pytest (B1)** |
| Stackup block | conditional on the ADR; readback test | yes if written |
| S4 placement, S5 route | gates (31 of 31, all zero) with stop rules | yes (stochastic) |
| Records (HW-018, amendments, ADR-0028, DEV, procedure, TC-206) | `check_traceability.py`, owner approval | document checks only |

## 6. Not run

- No KiCad on the host (`import pcbnew` fails) and the Docker daemon is down: **no container test, ERC, DRC, placement, routing or fab package was run.** KiCad library facts were read from the pinned image layer on disk under `/var/lib/docker/containerd/...` (read-only).
- Pure Python only: counts, strip and pad geometry, `_centre_radius`, `cap_assignment`, room counts for C55 and U8, the evidence dry run, `check_traceability.py`, `check_docs_style.py`.
- Not reproduced: the joint packing count (639), the U6 grid count (9), the placement feasibility, the K1 paste behaviour, the B3U catalogue values (the PDF is not in the repository).
- The repository was not changed except this file and a scratchpad copy of `hw/evidence` used for the dry run.

## 7. What flips this to GO

Fix B1 as written in section 1. Then add N1 to N15 to the redraft (most are one sentence each: test names, line numbers, an interface name, an S-step). A third readiness pass is not needed if B1 is fixed and N1 to N5 are applied; a fresh reviewer can confirm in a few minutes.
