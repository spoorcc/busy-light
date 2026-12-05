# RV-024 report 13: fourth implementation-readiness goldfish on plan 13 Draft 3 (NO-GO)

Raw, unedited subagent output (header lines added; the report is de-indented). Stateless subagent given only the plan and annex paths and the implementation-readiness instruction of the skill `egm-review` (GO or NO-GO; the instruction also asked it to split an answer of NO-GO into owner blockers and text defects). Date: 2026-12-05. Subject: the working tree (uncommitted) of `docs/plans/13-no-hardware-current-gate.md` (SHA-256 `32b57f0de4d8aa8f6edef801e26b286c8d7cd30389cd0b200d2589e1e6d837ce`) and `docs/plans/13-annex-requirement-drafts.md` (SHA-256 `8f52bf10991bc2d330c0e7b25820940f130912002c3ae666ea0a7402322be03c`), taken by the assistant before the subagent started; both files changed afterwards (pass 9 corrections). The report says that it re-checked its quotes after a context compaction, and it ran one scratch simulation in the scratchpad (not repository evidence). Not independent of the author's model family, and no human has read it.

---

READINESS REPORT, plan 13 (no hardware current gate), working tree of /home/user/busy-light, 2026-12-05
Files read: docs/plans/13-no-hardware-current-gate.md (256 lines), docs/plans/13-annex-requirement-drafts.md (247 lines), and the files they reference. No file was edited or created in the repository. One scratch simulation ran in the scratchpad.

VERDICT: NO-GO. This cannot be implemented exactly without asking questions.
- The plan itself says "there is **no GO verdict**" and "question 10 (approval) is not asked yet". CLAUDE.md rule 1 forbids changes under sw/, hw/ and mech/ before an Approved requirement exists, and only the owner approves.
- Part (b) lists text defects that would also force questions. Four of them (TD-1 to TD-4) stop a build or a test from being written as stated.

QUOTES: I re-checked every quote in this report against the files after the context compaction. Where I give a line number, it is the line in the working-tree file. Items marked "(earlier read)" come from my first pass. I did not re-extract their exact wording.

======================================================================
VERIFIED CORRECT (checked against the repository)
- Netlist counts. hw/kicad/spike-gate/tests/data/full-r58.net gives 144 parts. The plan's list of 20 removed parts gives 124 parts, 91 to 85 nets and 78 to 68 named nets.
- Rule counts in layout_full.py and pcb_full.py (LAYOUT_RULES, INPUT_PATH_RULES): 22 down to 14.
- U7 limit table. R_ILIM1 16.2 kohm gives a design value of about 1687 mA and a bracket of [1.45] to [1.72] A. The minimum rows follow the unanchored equations of ilim_steps.py (1473.2 mA against the plan's 1475 for 16.2k). The anchored model differs slightly. This is informational (TD-24).
- Brightness table, tripwire values, and the 20-case arithmetic of the gate test port map (sw/app/tests/gate/src/main.c).
- Annex C impact list: 51 files, confirmed with git grep. A plain grep -rl gives 88 because of ignored __pycache__ files.
- Traceability check: 296 items. Docs-style check passes.
- Requirement statuses. HW-020, HW-021, SW-011, TC-111, TC-219 and RISK-057 to RISK-059 are free IDs. HW-010 is Approved. ADR-0030 does not collide.
- Paths for gate.c/gate.h, scripts/ci_sw.sh, sw/app/CMakeLists.txt, sw/app/prj.conf, hw/sim/scripts, hw/kicad/spike-gate/src/pcb_power_check.py, bulk_cap_bounds.py, dc_bias_caps.py and scripts/fab_check.py all exist.

NOT RUN
- KiCad, kicad-cli, ERC/DRC and the netlist/PCB generators.
- west build, west twister and any firmware build.
- Bench measurements.
- Any text of EN 62368-1, USB Type-C or USB-IF (the plan says they were not read either).
- The proposed scripts (check_power_budgets.py, check_led_choke_point.py, run_mutants.sh, u7_thermal.py, power_budget.py) do not exist yet.

======================================================================
(a) OWNER BLOCKERS (only the owner can clear these; editing cannot)

OB-1 [Blocker] Plan and annex are not approved, and Q10 has not been asked.
 Quote (plan line 3): "question 10 (approval) is not asked yet." and "so there is **no GO verdict**. No human has read it."
 Quote (plan line 244, Q10): "Do you approve this plan and the annex, by file and SHA-256, in `docs/journal/<date>-owner-approval-plan-13.md`".
 Effect: HW-020, HW-021, SW-011 and ADR-0030 stay Draft/Proposed. Nothing under sw/, hw/ or mech/ may change.
 Recommendation: after the part (b) fixes, regenerate annex C, take the hashes, and ask Q10 once. Do not set Approved or Accepted on anyone's behalf.

OB-2 [Blocker] Regulatory outcome (c): R1 and R2 need the owner's dated note.
 Quote (plan line 3): "R1 and R2 are outcome (c) of section 7 (EN 62368-1 and the USB Type-C text were not read), so the plan does not go to approval until the owner writes the dated note".
 Recommendation: the owner either supplies the standard texts or writes the dated note accepting the guidance-only state. The product must not be called "compliant" in either case (CLAUDE.md rule 7).

OB-3 [Blocker] Twelve open owner blockers from the previous readiness pass, 12-OB-1 to 12-OB-10.
 Quote (plan line 3): "owner blockers 12-OB-1 to 12-OB-10 (open; only the owner clears them)".
 Recommendation: put the full list with its status in plan section 7 or Q10, so the owner confirms them in one pass.

OB-4 [Blocker] Decisions taken under the assistant's reading, and not yet confirmed.
 Quote (plan line 244, Q10): "do you confirm or change the four answers taken under your rule (3, 6, 7 and 9), the term Superseded for HW-010, and the reading (ii) of answer 3 (the assistant's reading of \"+20 %\")".
 The Type-C tSinkAdj figure against the 100 ms firmware reaction time (plan A3, reading (ii)) is part of this. Reading (ii) puts the cap check at "the firmware reaction time is 10[0 ms]" and the fixed U7 limit at "at most 20 % above the 1.5 A advertisement". Only the owner can confirm that reading.
 Recommendation: ask once, with the numbers.

OB-5 [Blocker] Waiver of ADR-0004 item 4 (hardware backstop) and the U7 bound.
 Quote (plan line 48): "B gives up the 623 mA bound with firmware stopped or faulty and gives up the short-circuit bound at 500 mA; F keeps both for 10 fewer parts than today."
 Also (plan line 48): "the analysis in section 4 says it can (demand about 1.75 A, clamped by U7 to at most 1.7 A, against 500 mA); compliance-matrix F10 says the same."
 Effect: with option B, a faulty or stopped firmware leaves the USB input bounded only by U7 at about 1.7 A. That sits above the 1.5 A advertisement and above a 500 mA default source. Only the owner can waive ADR-0004 item 4 and accept compliance-matrix F10. ADR-0030 can only be Proposed until then.
 Recommendation: keep the one-time challenge (Q1) with the numbers. Record the waiver in a dated journal note and in ADR-0030.

OB-6 [Major] Evidence only the owner (bench or purchase) can produce.
 - Dark and per-channel LED current. hw/evidence/parts/ws2812b-2020-v6.yaml: "ADR-0004 and plan 13 assumed about 1 mA per LED for the dark current; this row does not support or refute that figure for a lit ring. Bench measurement (TC-219) decides." All claims in that file are marked unverified.
 - Part stock. The old WS2812B-2020 (C965555) shows stop_product with 0 stock (2026-11-29). The V6 replacement and the 16.2 kohm 0.1 % / 50 ppm/K resistor (R_ILIM1) are not confirmed in stock.
 - TPS2553 evidence. The plan cites a datasheet read (F17, F18). The hash of hw/evidence/parts/tps2553.yaml was not re-verified by me after the compaction.
 Recommendation: list each as an owner action with a date, and make the bench-dependent numbers (brackets in the annex) explicit hold points.

OB-7 [Major] The S1 budget table has to be approved before S2 can be built and tested to fixed numbers.
 Quote (plan line 140): "fails if `prj.conf` or a Kconfig default differs from the owner-approved budget table of the S1 report".
 The check runs with `--require-approved`. The hue-error limit that TC-111 (k) needs is set in S1 (plan line 138: "against a limit that S1 sets").
 Effect: S2 cannot be finished with real numbers until the owner approves the S1 report. S4 (netlist and PCB regeneration, impact list of 51 files) also waits for the approved plan.
 Recommendation: state it as a dependency in section 8. Allow S2 to start with placeholders only if they are clearly marked and fail the check.

======================================================================
(b) TEXT DEFECTS (editing can fix these)

TD-1 [Major] The SYS-020 (5) and HW-021 (3) derivation of the raise time says 1222 ms. The plan's own derivation (A.7 (1)) gives 794 ms.
 Quote (annex line 11): "(5) The cap is raised no later than [2] s after VBUS is applied (derived worst case 1222 ms: hold-off up to 600 ms, window 500 ms, read phase; timed with a GPIO and a logic analyser)."
 Quote (annex line 81): "keeps the raise inside the [2] s of SYS-020 (worst case 1222 ms)".
 Quote (annex A.7, line 105): "= 49 + 5 x 149 = 794 ms (assistant arithmetic, S1 recomputes it)".
 Effect: two different worst cases for one event. The [2] s limit holds in both, but the derivation and the tests disagree.
 Recommendation: in all three places (SYS-020 (5), A.1, HW-021 (3)) use one derivation and one number, and point to A.7 (1).

TD-2 [Major] The stimulus of TC-105 (k) does not reproduce the claimed 794 ms.
 Quote (annex line 211): "(k) worst case: loop passes [50] ms apart at every phase offset from 0 to 49 ms, the level is HIGH_LOCKED within [800] ms of the rising edge of GATE_OK_RB (794 ms at the worst offset, A.7 (1))".
 My scratch simulation of the SW-005 read rule as the plan describes it (not repository evidence): constant 50 ms spacing at phases 0 to 49 gives a worst case of 549 ms. A jitter pattern of 49/50/50 ms gives 794 ms. An adversarial search with spacing at most 50 ms gives 795 ms (1 ms above the formula; my model may differ from the intended one in a detail).
 Effect: a test that follows the text passes with a large margin and never shows the worst case. The [800] ms limit is then too close to the true worst case, by one search result.
 Recommendation: state the loop spacing as a bounded jitter (spacing from [49] to [50] ms), or change the claim to a bound with its derivation. Re-derive the formula once with `frame_ms` 50, `latch_ms` 1 and `read_period_ms` 100.

TD-3 [Blocker] `led_driver_send` has no definition for the app builds.
 Quote (plan line 120): "defined by the real driver (out of scope) or, in a test directory".
 Quote (plan line 200): "App and test builds work without `gate.c` | CI | `ci_sw.sh` | succeed".
 Quote (plan line 140): "the hookup of `led_out` to the driver".
 Effect: the app build for esp32c3_devkitm and native_sim links `led_out`, which calls the driver. No S2 deliverable defines the symbol (the real driver is "out of scope"). The "succeed" row cannot pass as stated.
 Recommendation: name the file and the mechanism: a stub in sw/app/src with a Kconfig guard (for example `CONFIG_BUSY_LIGHT_LED_DRIVER_STUB`), or a weak default. Add the CI build that proves it links. State which test directory defines the fake (the plan says `fakes.c` "defines replacements").

TD-4 [Major] SW-009 (6), the console and uart0 devicetree work, has no S2 producer. Also the `watchdog0` overlay wording is wrong.
 Quote (plan line 140): "`esp32c3_devkitm.overlay` defines `watchdog0`".
 Repository: boards/espressif/esp32c3_devkitm/esp32c3_devkitm.dts already has the `watchdog0 = &wdt0` alias and `&wdt0` with status okay. sw/app/boards/ is empty.
 Effect: an implementer cannot tell whether the overlay is needed, and nothing in S2 lists the console, uart0 or board overlay files.
 Recommendation: list the overlay and conf files in S2 as deliverables, or delete the overlay claim and say "uses the board's `watchdog0`". Add a build test for each.

TD-5 [Major] Annex A.9 (SW-009 clauses): no fate for fallback (b) or TC-107 (f). It also weakens the LED indication in a way Q10 does not list.
 Quote (annex line 127): "**a visible form of the lock on the ring at the DEFAULT cap, or ... the LED indication is defined with the user documentation") and is not verified by this requirement; TC-107 (b) checks the status and the log, not the LEDs.**"
 Recommendation: add a clause-fate row for fallback (b) and for TC-107 (f). Add the weakened LED indication to the Q10 confirmation list, since it changes an Approved text.

TD-6 [Blocker for TC-111 (k)] The status palette and the hue metric are not defined.
 Quote (plan line 138): "S1 and S2 compute the hue error of the status palette at each level ... against a limit that S1 sets".
 Quote (plan line 199): "(k) a report of the hue error of the status palette at each budget of the section 4 table, against the limit S1 sets".
 Effect: no list of palette colours (RGB values from SYS-001 and SYS-018 states), no metric (hue angle in which colour space, which tolerance), no limit. A test cannot be written without asking.
 Recommendation: define the palette (name, RGB) and the metric in the plan or the annex. Keep the limit as a bracket owned by S1.

TD-7 [Major] TC-001, TC-002 and TC-018 are missing from plan section 8 and annex B.
 Quote (annex line 39): "TC-002 and TC-018 are run at each power level (hand-off item of the plan); TC-032 (no procedure yet) gets".
 The files give no row for TC-001 (grep finds none; docs/verification/test-cases-sw.md shows "Procedure: TBD" for it). Annex B and plan section 8 give no row for TC-002 or TC-018 either.
 Recommendation: add rows to annex B and section 8 with the procedure change (power level axis) for each, and say whether the TBD procedure is in or out of scope.

TD-8 [Major] The risk register updates are listed by ID but not drafted.
 Quote (plan line 192): "**Risk register updates in S0** (texts proposed, owner accepts). RISK-003, RISK-025, RISK-029 (closed by removal, not by a control), RISK-042 and RISK-043 ..."
 Effect: there are no texts to accept, and no draft for the new RISK-057 to RISK-059.
 Recommendation: draft each changed or new risk with the template fields (docs/templates) in the annex. The statement "texts proposed" is true only then.

TD-9 [Major] `locked` and `supply_flag` share a store word, and the interrupt and the loop write words.
 Quote (plan line 91): "bool locked, supply_flag;        /* supply_flag: written by the interrupt, cleared by the boot */"
 Quote (plan line 107): "the glue writes the store word by word: the interrupt only shed_seq and supply_flag, the loop the other words".
 Effect: if the two bools sit in one 32-bit word, a loop write of `locked` races with the interrupt write of `supply_flag`. The text does not say they are separate words.
 Recommendation: put each interrupt-written field in its own word (or say the access is atomic). Add a host test that interleaves the two writes.

TD-10 [Blocker] The glue seam and the retention mechanism are not chosen.
 Quote (plan line 140): "the retained store, the reset cause (`hwinfo`), the watchdog, the main loop, a `k_msleep` loop and not a timer or an interrupt (SW-010)".
 Repository: drivers/retained_mem has no ESP driver. soc/espressif/esp32c3/default.ld has `.rtc_noinit` and the dtsi has `rtc_fast_ram`. `CONFIG_GPIO_GET_CONFIG` is needed for the "GPIO0 without pull" check and is not named. No `zephyr,retained-ram` node exists for the board.
 Recommendation: choose one mechanism (a section attribute in `.rtc_noinit`, or a retained-memory node plus a driver), name the Kconfig symbols, the devicetree node and the native_sim substitute. Add a test for the reset-cause path that each choice implies.

TD-11 [Major] The "Ported" claim of the gate-test map ignores store-magic validity.
 Quote (plan line 119): "**Store validity (new; `gate_store` has none):** a store whose magic and inverted magic do not match, read after a reset that is not a power-on reset, counts as one event (back-off, counter plus one)".
 Repository: sw/app/tests/gate/src/main.c uses literal stores such as `{0}` and `{.gate_flag = true}` in the "Ported" cases.
 Effect: a zero-magic literal store counts as a back-off event, so the ported cases change result.
 Recommendation: say in the map which ported cases need a valid-magic helper, and which expected results change.

TD-12 [Major] The per-board R_ILIM1 acceptance band is not defined. (earlier read; exact quote not re-extracted)
 The text sets the class (16.2 kohm, 0.1 %, at most 50 ppm/K; plan line 63 "The resistor class and its drif...") and the HW-020 bracket [1.45] to [1.72] A. It does not say how a built board's R_ILIM1 value, a different lot or a substitute is checked against the bracket.
 Recommendation: add a short incoming-check rule: the measured value range for R_ILIM1 and the action when it is outside. Link it to the fab_check.py checks.

TD-13 [Major] The choke-point check is blind to `led_strip_update_rgb`. (earlier read; exact quote not re-extracted)
 scripts/check_led_choke_point.py (plan line 182) is meant to prove that only `led_out` reaches the driver. A call to `led_strip_update_rgb` would pass the check.
 Recommendation: list every driver entry point the check searches for (`led_strip_update_rgb` and `led_strip_update_channels`), and add a mutant for each to `scripts/run_mutants.sh`.

TD-14 [Major] `check_power_budgets.py` does not check `report_sha256`. The mutant list is not machine-readable.
 Quote (plan line 140): "Command: `check_power_budgets.py [--budgets docs/verification/power-budgets.json] [--kconfig sw/app/Kconfig] [--prj sw/app/prj.conf] [--require-approved]`".
 Quote (plan line 182): "the patch names equal the mutant list of section 6".
 Effect: the budget file can name a report whose content changed after approval. The mutant list lives in prose, so a script cannot compare the names.
 Recommendation: add the `report_sha256` comparison (exit 1 on a mismatch) with a test. Move the mutant list into a data file that run_mutants.sh and its test both read.

TD-15 [Major] `.github/workflows/ci.yml` and `pyproject.toml` are missing from the S2 file list.
 Quote (plan line 182): "`sw/app/prj.conf`, `sw/app/CMakeLists.txt`, `sw/app/src/main.c`, `scripts/ci_sw.sh`, `scripts/check_power_budgets.py`, `scripts/check_led_choke_point.py`, ..." (no ci.yml, no pyproject.toml; grep finds neither in the plan, and one hit in the annex).
 Repository: .github/workflows/ci.yml runs the CI steps. pyproject.toml holds the pytest testpaths, ruff and mypy configuration, which the new scripts and tests need.
 Recommendation: add both files, and the CI step that runs `check_power_budgets.py` and `check_led_choke_point.py`.

TD-16 [Minor] Two maxima: 1.7 A and [1.72] A.
 Quote (plan line 48): "clamped by U7 to at most 1.7 A".
 Quote (plan line 63): "One maximum is used in every text".
 Recommendation: write the HW-020 maximum ([1.72] A) in every text, as line 63 itself requires.

TD-17 [Minor] Annex A.3 misstates docs/process/README.md.
 Quote (annex line 41): "`docs/process/README.md` gives Superseded for a replaced requirement".
 Repository: the lifecycle is `Draft -> In Review -> Approved -> Superseded | Withdrawn`. It does not say which state a replaced requirement takes.
 Recommendation: write "the lifecycle lists Superseded and Withdrawn; Q10 asks the owner to confirm Superseded for HW-010".

TD-18 [Minor] The HW-003 statement row and the HW-013 title in the annex do not match the Approved text. (earlier read; exact wording not re-extracted)
 The annex refers to HW-013 as in HW-020 (6): "(the HW-013 run at the HW-020 maximum, required to pass here)" (annex line 75).
 Recommendation: copy the title and statement from docs/requirements/hw.md.

TD-19 [Minor] The annex C regeneration command is not stated in the annex. Q10 has unbalanced bold markers.
 Quote (plan line 244): "**and do you confirm or change the four answers ... **and the design choices that the assistant made".
 Recommendation: state the exact command that generates annex C. Fix the bold markers in Q10.

TD-20 [Minor] The status dates are stale. The plan header says "Date: 2026-12-04" and "Status: Draft 3 (assistant, 2026-12-04)" while the text cites the pass 8 report of 2026-12-05.
 Recommendation: update the dates when the text changes.

TD-21 [Minor] HW-020 (7) has no entry in "Verified by".
 Quote (annex line 74): "**Verified by:** TC-219 (bench) and the S1 report `power-budget-no-gate.md` (analysis, criterion 1)." Criterion (7) begins "The added voltage d..." (annex line 75).
 Recommendation: say which check covers (7).

TD-22 [Minor] TC-219 row 7 has no ambient temperature, and "it" has no antecedent.
 Quote (annex line 188): "| 7 | HW-020 (6) cap not applied | build that sends full white at every level whatever the cap, a source that does not limit, closed housing, [10] min | part temperatures logged | every part at or below it".
 Recommendation: state the ambient temperature and name the limit the parts are checked against.

TD-23 [Minor] The `u7_thermal` pass criterion is not stated against the TPS2553 thermal shutdown.
 Quote (plan line 181): "`hw/sim/scripts/u7_thermal.py` and its test compute the junction temperature of U7 at the limit minimum and maximum over ambient [-40] to [70] degC".
 Recommendation: state the pass criterion (a margin to the 135 degC shutdown, as the datasheet gives it) and the source of the thermal resistance.

TD-24 [Minor, informational] The U7 table minimum for 16.2k is 1475 mA in the plan and 1473.2 mA in the anchored model of ilim_steps.py (`limits(..., anchored=True)`). The plan matches the unanchored equations.
 Recommendation: say in the table which model it uses.

======================================================================
SUMMARY
- Owner blockers (a): 7 (OB-1 to OB-5 Blocker, OB-6 and OB-7 Major).
- Text defects (b): 24. Blocker: TD-3, TD-6, TD-10. Major: TD-1, TD-2, TD-4, TD-5, TD-7 to TD-9, TD-11 to TD-15. Minor: TD-16 to TD-24.
- Every deliverable named in the plan section 6 table has a test or verification row, except where TD-7 (TC-001, TC-002, TC-018), TD-8 (risk texts), TD-12 (per-board R_ILIM1) and TD-21 (HW-020 (7)) record a gap.
- None of this was verified by running tools. Only the file reads, the netlist parse, the grep checks and the scratch simulation named above support it.
