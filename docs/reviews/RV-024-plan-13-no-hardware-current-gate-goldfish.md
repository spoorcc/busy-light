# Review Record RV-024

- **Subject:** `docs/plans/13-no-hardware-current-gate.md` (Draft 1 reviewed; Draft 2 written from the findings) and, for Draft 2, `docs/plans/13-annex-requirement-drafts.md`.
- **Type:** Design (removal of the hardware current gate, firmware brightness cap): comprehension, antagonistic and implementation readiness.
- **Date:** 2026-12-03. **Reviewers:** one comprehension goldfish, three antagonistic goldfish (failure modes, safety and regulatory; hidden dependencies and integration; testability, auditability and consistency of records), one implementation-readiness goldfish on Draft 2 (section "Pass 3"), one implementation-readiness goldfish on Draft 3 (section "Pass 5"), and a second one on the corrected Draft 3 (section "Pass 7"). All are stateless AI subagents (EGM, skill `egm-review`) given the plan path and a lens only. They are **not independent of the author** and no human read the plan.
- **Raw reports:** `docs/reviews/RV-024-reports/01-comprehension.md`, `02-antagonistic-failure-modes-safety-regulatory.md`, `03-antagonistic-integration-and-hidden-dependencies.md`, `04-antagonistic-testability-and-records.md` (unedited model output, header lines added). The readiness report is `05-implementation-readiness.md` (section "Pass 3").
- **Draft 3 passes (addendum):** reports 06 to 09 in the same folder; section "Pass 4". The readiness pass on Draft 3 is report `10-readiness-draft3.md` (**NO-GO**); section "Pass 5". The second readiness pass is report `11-readiness-draft3-pass2.md` (**NO-GO**); section "Pass 7". The third readiness pass is report `12-readiness-draft3-pass3.md` (**NO-GO**); section "Pass 8". The fourth readiness pass is report `13-readiness-draft3-pass4.md` (**NO-GO**); section "Pass 9".
- **Reference keys:** C-n are the numbered items of report 01; S-n the rows of report 02; I-n the rows of report 03; T-Fn the findings of report 04.
- **What the reviewers ran:** reading of the plan, the journal note, the requirements, ADRs, risks and generator; parsing of the stored netlist; `check_traceability.py` and `check_docs_style.py` (both clean on Draft 1); a scratch removal of the plan's parts from a copy of the netlist (report 04: `check_part_evidence` 0 to 20 errors, schematic against netlist 0 to 28 differences). **Not run by anyone:** KiCad, the generator (no `kiutils`), `west twister` (no Zephyr workspace, `ply` missing), any bench test, any datasheet re-read.

## Pass 1: comprehension (Draft 1)
The goldfish restated the intent, the hardware delta, the firmware module, the failure behaviour and the work order as intended. It listed 18 points it could not understand or reconcile (C-1 to C-18). Fourteen are ambiguities of the text (reference point of "within 100 ms", "unreadable", the 500 ms clause, the fate of SW-007, SW-010 and the rest of SYS-020, module interface, FAULT_N, where the cap numbers become normative, plan 11 C1, S3 against the stored netlist, the S3 file list, minor pointers). Four are statements that contradicted the files (A10, R_SU1 and DZ1, the 540 mA against 1296 mA basis, the empty `technical-file/03-risk-and-safety`) and the S2 "edit" of a stub. The intent matched. Resolution: Draft 2 (the table below names each point).

## Pass 2: antagonistic (Draft 1)
Counts: 18 (S), 22 (I), 24 (T-F) reported. Three reviewers reached the same blocking findings independently (A10, R_SU1 and DZ1, plan 11 C1, S3 and CI, the file lists, SW-011 untestable timing, the brightness arithmetic). "Verified" is what the assistant checked itself in this session against the files or by recomputation.

| Theme | Raw findings | Severity (reviewer) | Verified | Resolution in Draft 2 | Status |
|-------|--------------|---------------------|----------|------------------------|--------|
| A10 false: the stored schematic already connects GPIO0 (CC_OK_1A5 via R23), GPIO6 (GATE_OK_RB), GPIO3 and GPIO10 (selects), GPIO20 and GPIO21 (readbacks); R23 undecided; no overlay | C-14, S-4, I-1, T-F2 | High | Yes (`layout_full.py` 677 to 693; stored netlist) | A10 rewritten; no pin moves; GATE_OK_RB carries FAULT_N so Draft 1 question 5 is answered; R23 kept with its reason; overlay, `prj.conf` and Kconfig in S2 | Resolved in text |
| The remove list included R_SU1, DZ1 (U1's surge protection) | C-15, S-3, I-2, T-F1 | High | Yes (`/VDD_U1` holds U1.12, R_SU1, DZ1, C26) | Removed from the list; exact 20-part list computed from the stored netlist (144 to 124 parts, 10 named nets); U1 with R_SU1, DZ1, C26 stays | Resolved in text |
| Plan 11 change C1 (R28) dropped as "gone with the gate" | C-10, S-5, I-3, T-F3 | High | Yes (RV-021 G2, RISK-055) | Change C1 stays; R1-open row in TC-219; name collision with part C1 stated | Resolved in text |
| A dead or unpowered IC reads "1.5 A or more"; "unreadable gives default" untestable; no validity signal after removing the hold-off | C-2, S-1, T-F4 | High | Yes (hw.md HW-010 rationale; ADR-0016 table) | U5 and U10 kept as a supply-valid qualifier (option B, not B'); "unreadable" replaced by "GATE_OK_RB low"; HW-021 and TC-219 fault rows | **Open: owner question 2** (deviates from "TUSB321 only") |
| Fault current on a default source rises from 623 mA to about 1.5 to 1.7 A; A-6 covers only a hang; ADR-0004 item 4 trigger and finding F10 not cited; HW-003, HW-013 and the power check use the old basis | S-2, T-F9, T-F13, T-F14, T-F12, S-14 | High | Yes (hw.md; ADR-0004 lines 61 to 62, 86; compliance-matrix F10; power paper) | Plan section 1 states it first; option F (two-step gate) added; the challenge is made once with numbers; ADR-0030 must quote the owner's waiver; annex A.6 lists the re-checks; "Owner accepts" written for no risk | **Open: owner question 1** |
| U7 limit bracket ignores resistor tolerance; 15 kohm is the lowest recommended value | T-F12, I-19, S-16 | Medium | Yes (recomputed from ADR-0010 E3) | Table of four E96 values; 16.2 kohm proposed (1475 to 1692 mA); HW-020 bracket [1.47] to [1.70] A; TCR in S1 | **Open: owner question 4** |
| The high cap is unlocked without TC-213; SYS-020 step-2 rule dropped | S-6 | High | Yes (SW-005 criterion 3; SYS-020 criteria) | Third level HIGH_LOCKED and an unlock flag; annex A.1, A.7, A.13 | Resolved in text |
| S3 turns CI red; fixtures need KiCad and kiutils; evidence YAML `used_in`; contradicts plan 11 and plan 12 A3 | C-11, S-7, I-4, T-F6 | High | Partly (the 20 errors and 28 differences are the reviewer's scratch run; the missing `kiutils`, `kicad-cli` and Zephyr workspace were seen in this session) | The change goes under plan 11's `r58r8` profile; stored fixture, board and guards stay on `r58` until plan 11 S6; `used_in` edits at S6; evidence only in CI | Resolved in text; **not run** |
| File lists of S3 and S4 incomplete; S1 path outside the collected tests | C-12, S-8, I-5, I-13, T-F6, T-F21 | High / Medium | Yes (grep: 51 files in `hw`, `scripts`, `sw`; 35 non-history documents) | Annex section C holds the generated list and the command; S1 files under `hw/sim/scripts/` | Resolved in text |
| SYS-020 amendment contradicts the rest of the Approved text; unflagged deletions; no clause-by-clause diff | C-6, I-6, T-F7, S-18 | High | Yes (system.md criteria) | Full replacement text and a fate table per clause (annex A.1); the dropped "firmware stopped" case is flagged for the owner | Resolved in text |
| SW-005 to SW-010: SW-007 half carried over (60 s back-off, watchdog rule), SW-009 console and GPIO rules lost by withdrawal, SW-008 and SW-010 unhandled | C-4, C-5, S-9, S-18, I-10, I-11, T-F15, T-F16 | High / Medium | Yes (sw.md read in full) | Amend in place with a clause table each (annex A.7 to A.12); SW-009 kept for console and pin rules; SW-010 loop named and conditional; lock does not catch a clean shutdown; retention in "not run" | Resolved in text |
| Timing of SW-011: start of the 100 ms; "+20 %" incoherent; SW-006 relaxed from 50 ms without a reason | C-1, S-10, I-7, I-15, T-F10 | Medium | Yes (arithmetic: 1350 to 500 mA is +170 %; 1.8 A is exactly 1.2 x 1.5 A) | Reading (ii) of A-5: fixed limit at most 20 % above 1.5 A; 100 ms from the edge at the pin with an edge latch; end-to-end time reported only; 4.5 V rail criterion kept | **Open: owner question 3** (the owner's A-5 changes meaning) |
| Requirement shape: no parent, category or verification; two "shall"; reverse current missing; OUT1 edge values; cap numbers in no text | C-9, I-7, T-F11, S-11, S-18 | Medium | Yes | HW-020 and HW-021 split with all fields; OUT1 pass values 0.55 V and 0.75 V; cap numbers bracketed in SW-011 and gated on the owner's approval of S1 | Resolved in text |
| Brightness arithmetic leaves out LED dark current; SYS-001 basis 540 mA against 1296 mA and "does not dim"; 1 % granularity | C-16, S-11, I-8, T-F5, T-F17, I-18 | High / Medium | Yes (recomputed: 0.8 to 2.2 % at 1 and 0.5 mA per LED, channel value 2 to 5) | Plan table with dark current, "budget below dark current" case, SYS-001 amendment, 1/256 scale, S1 inputs (datasheet quiescent and PWM phase, limiter spike, plan 07 lever) | **Open: owner question 5**; the dark current is an estimate (ADR-0004) |
| No single choke point for the cap; SW-012 and "dark start" conflict with SYS-011 and ADR-0004 item 5; no watchdog feeder | S-13, T-F9, T-F16 | Medium | Yes | `led_out` function with a recording driver stub; SW-012 dropped; first-frame criterion cites ADR-0004 item 5; integration with the real driver stated as not verifiable | Resolved in text |
| Safety-software test coverage regresses; module spec below the plan template; S2 environment; weak grep test | S-17, I-9, I-14, T-F8, T-F24, C-7, C-18 | High / Medium | Yes (20 gate cases listed) | Port map (18 ported, 2 dropped); signature sketch; overlay, `prj.conf`, Kconfig; coverage, static analysis, mutation and power-fail gates; "app builds without `gate.c`"; twister is CI only | Resolved in text; **not run** |
| Alternatives and ADR bookkeeping: E understated (6 parts), option F missing, no partial-supersession form | S-12, I-17, T-F18 | Medium | Yes (netlist) | E recounted, F added, B' split from B; ADR-0030 holds survival lists; ADR-0025 no longer listed as superseded (U5 stays) | **Open: owner question 8** |
| Regulatory and security statements thin; `technical-file/03-risk-and-safety` empty | S-14, T-F19, C-17 | Medium | Yes | Questions R1 to R6; file references fixed; security NFR says firmware is the only limiter | Resolved in text; `regulatory-check` **not run** |
| Risk and impact lists incomplete; RISK-002 already exists | S-15, I-12, I-16, I-22, T-F7 | Medium | Yes | Lists extended (annex C and plan sections 5 and 8); RISK-002 reused; one new risk | Resolved in text |
| Audit trail: owner words, "Owner accepts" overstated | T-F14, C-13 | Medium | Yes | O-0 and A-n defined; Q1 asks the explicit question | **Open: owner question 1** |
| Rollback instructions conflict with the journal rule and ignore the approved state | T-F20 | Medium | Yes | Dated status line, new owner decision and a new requirement for HW-010 | Resolved in text |
| Policy claim wrong (R14, R15); net count 10 against 14; wrong or loose statements (ADR-0021 "open", plan 11 step names) | T-F21, I-20 | Low | Yes | Corrected; 10 named nets counted from the netlist; name-exists test in S4 | Resolved in text |
| CLAUDE.md rules 8 and 9 and DFT; R22 called a shunt; no CC_OK_1A5 test point | T-F22 | Low | Yes | User-documentation and diagram tasks; inline meter; CC_OK_1A5 test point under plan 11 C6; R22 is the damping link | Resolved in text |
| NFRs without a test (logging); FAULT_N handling without requirement | T-F23, C-8 | Low | Yes | FAULT_N reaches the firmware through GATE_OK_RB (SW-009); the logging claim is replaced by the `cap_changed` callback, which TC-111 tests | Resolved in text |
| Brown-out loop while LEDs hold the frame (RISK-050); timing clause "500 ms after power-up" | I-16, C-3, I-21 | Medium / Low | Yes | RISK-050 in the update list; reset-loop host case; the 500 ms clause dropped | Resolved in text |

**No finding was rejected outright.** Four were adopted in a different form: the "+20 %" is read as the limit tolerance instead of dropped (S-10, I-15); a lower fixed limit or a single raise switch (S-2, S-12) became option F and a question, not the recommendation, because the owner decided against a hardware backstop; the "keep a VBUS-good qualifier" advice (S-1, I-3) became keeping U5 and U10, which deviates from the owner's answer 3 and is therefore a question; the "merge into plan 11 S1 to S2" advice (I-4) became the shared `r58r8` profile.

## Pass 3: implementation readiness (Draft 2)
Raw report: `docs/reviews/RV-024-reports/05-implementation-readiness.md`. **Verdict of the goldfish: NO-GO** for "implement exactly, without asking questions": five blocking gaps and twelve groups of non-blocking gaps. It reproduced the part and net lists (20 parts, 144 to 124, 10 named nets), the keep list, the GPIO map, the 20 gate test names and the port-map arithmetic, the U7 table and the brightness percentages. Verified by the assistant against the files and by recomputation where a number was disputed.

| # | Gap | Resolution (corrected Draft 2) | Status |
|---|-----|--------------------------------|--------|
| B1 | No approval exists, so S1 to S4 cannot start and S0 can only draft | Not a drafting defect: CLAUDE.md rule 1. The plan says so; nothing is hashed until the owner has seen this record | **Open: owner** |
| B2 | Ten owner questions change the design | Unchanged by design (each has a recommendation). S0 gate now says the owner has answered Q1 to Q5 first | **Open: owner** |
| B3 | The proposed 16.2 kohm limit fails HW-020's own bracket when the TCR is counted | Recomputed: 1 %, 100 ppm/K gives 1463 to 1705 mA (outside); 0.1 %, 50 ppm/K gives 1482 to 1684 mA (inside). Proposal is now 16.2 kohm, 0.1 %, at most 50 ppm/K (the class R_ILIM1 has today); HW-020 criterion 1 says so; sourcing, `fab_check.py` `ILIM_VALUES` and a new evidence entry are listed in S4 | Resolved in text; no part, MPN or evidence exists yet |
| B4 | S3 depends on an unapproved plan 11 profile that has no code; counts are on the wrong base | Steps swapped: S3 is the plan 11 redraft, S4 the generator; S4 needs plan 11 S0 and S1; counts given per base (`r58`: 124 parts, 68 named nets; `r58r8`: about 133 parts, 70 named nets, 118 assembled references, arithmetic) | Resolved in text; counts not run |
| B5 | S2 is not specified well enough (ops struct without `wdt_feed`, undefined types, no glue file, no Kconfig or overlay names, `ci_sw.sh` unchanged, no store validity, no SW-006 time budget) | Full header sketch with `wdt_feed`, types and `power_cap_init`; store magic and a torn-store case; glue module `power_cap_zephyr`, aliases, proposed Kconfig symbols and their file; `ci_sw.sh` in the file list with coverage, host compile, clang-tidy and sanitizers; time budget split for SW-006 | Resolved in text; board name left to S0 |
| N1 | HW-014 and HW-015 labelled Approved | They are Draft; plan header and annex A.6 corrected | Resolved |
| N2 | Impact lists incomplete (HW-006, HW-012, HW-017; RISK-027, 045, 048, 051; DEV-008; evidence YAML, sims, tests; the order condition for the gate review) | Added to plan sections 5 and 8 and annex C | Resolved in text |
| N3 | Scratch-removal counts do not reproduce (20 and 28 against 14 and 22) | Both are stated with their removal sets (24 parts in report 04, 20 parts in the readiness pass); the direction is the same | Resolved |
| N4 | Brightness table omits HIGH_LOCKED and uses exact division | HIGH_LOCKED row added; `scale_q8` and the floor channel maximum (8, 4, 1 and 176, 172, 168; 77 for HIGH_LOCKED) | Resolved; recomputed by the assistant |
| N5 | SYS-001 acceptance fails by construction at the default level | Annex A.2 says so and asks for one value per level or an owner exception | **Open: owner question 5** |
| N6 | HW-020 and HW-021 acceptance weak (rise time conditions, no reverse-current number, analysis without a test, "PORT open (tied to GND)") | Board rise time recorded instead of the datasheet range; reverse-current figure read in S0; analysis verified by the S1 report; PORT criterion reworded (reworked board only) | Resolved in text; the figure is still open |
| N7 | S1 file list misses `test_bulk_cap_bounds.py` and `test_dc_bias_caps.py`; `dc_bias_caps.py` depends on the C24 and C25 count | Added with the reason | Resolved |
| N8 | S3 tests are thin | Tests for R_ILIM1, the CC_OK_1A5 to R23 to GPIO0 path, the U5 and U10 chain and the four unconnected pins | Resolved in text |
| N9 | TC-111 duplicates TC-105 to TC-110 and has no `Verifies` link | TC-111 verifies SW-011 only; the ported and new `power_cap` cases are added to TC-105 to TC-110 | Resolved in text |
| N10 | RV-024 file missing | This record | Resolved |
| N11 | Smaller inconsistencies (line numbers 677 to 709, ADR-0009 superseded for sensing, test point name, workspace wording) | Corrected | Resolved |
| N12 | Unconsidered: SW-010 repeated-hang criterion, pull on unused pins, sanitizers, unverified LED and TPS2553 claims | Criterion kept, pull-down chosen (design choice), sanitizers in S2, unverified status stays stated | Resolved in text |

**No second readiness pass ran on the corrected text, so there is no GO verdict.** The corrected text is checked by `check_traceability.py --strict` (291 items, 0 errors, 0 warnings) and `check_docs_style.py` (no findings; it scans `docs/user/**` only, so it says nothing about the plan or the annex).

## Pass 4: Draft 3 (comprehension, three antagonistic passes)
- **Reports:** `06-comprehension-draft3.md` (18 points), `07-antagonistic-failure-modes-draft3.md` (F1 to F20), `08-antagonistic-testability-records-draft3.md` (T1 to T27), `09-antagonistic-integration-draft3.md` (I1 to I17). Raw, unedited subagent output with header lines. Keys below are `07-F1`, `08-T1`, `09-I1`.
- **Text reviewed:** the working tree of 2026-12-04 after commit `a2567af` and the comprehension edits (those edits were not committed when the passes ran, and no hash was taken). The text of this record's resolutions is the later working tree; the owner's hash covers the commit that Q10 names. Reviewers are stateless AI subagents, **not independent of the author**; no human has read the plan.
- **Counts:** report 06: 18 points, all resolved by text (step semantics, loop and read rule, init check, limiter configuration, no-budget return, Kconfig names, time-bound relation, option F detail, ADR-0030 timing, failure-table end state, bracket origin; point 15, what U5 supervises, is answered by ADR-0025: U5 times the hold-off from VBUS_IC). Reports 07 to 09: 64 findings (20 + 27 + 17), no Blocker in 08 and 09, one Blocker for Q10 in 07 (07-F1).
- **Rejected or changed against the recommendation:** 08-T1 widening the bracket towards 1.8 A (rejected in pass 4; reopened in pass 5 as Q12, widening to [1.45] to [1.72] A is the recommendation); 07-F3 treating an unanswerable R1 as "trigger fired" (changed: outcome (c) stops the plan unless the owner decides in a dated note); 08-T4 largest-remainder rounding as the first choice (kept as the fallback); 07-F9 lowering the cap from the interrupt (changed to a latch that the budget getter reads, which gives the same effect without a driver call in an interrupt).
- **Facts this record checked (not only relayed):** the U7 limits with the repository model (`ilim_steps.limits`, `tol_eff`): 1481 to 1684 mA at 0.1 % and 50 ppm/K, 1478 to 1687 mA with AT-class drift of 0.15 % (corrected in pass 5: the first run used 0.40 %, the whole stack, as drift and gave 1475 to 1691 mA), 1466 to 1701 mA with RT-class drift; the limiter figures (tripwire at about 1.008 mA dark current per LED for white and 1.054 mA for a single colour, corrected in pass 5 from 1.15 mA for white, level-mode scales 30, 18, 6 of 256) with integer arithmetic; the Zephyr tree facts of 09-I6; `check_traceability.py` (295 items, 0 errors) and `check_docs_style.py` (no findings) on the redraft. **Not run:** KiCad, the generator, twister, any bench test, any datasheet re-read, the USB-IF, Type-C and EN 62368-1 texts.
- **Open after this pass:** Q11 (level display); a second readiness pass (GO or NO-GO) on the final text; the S0a reads (LED dark current and channel maximum, TPS2553 reverse current, USB-IF inrush); `regulatory-check`; the owner reading Draft 3.

| Key | Severity | Fate | Where |
|-----|----------|------|-------|
| 07-F1 | Blocker for Q10 | Resolved by an owner question | SYS-032, SYS-002, SYS-018 added to the IDs touched; A.2a; Q11 (option A recommended); reference frame in section 4 and SW-011 (10). The owner's answer to Q11 is open |
| 07-F2 | High | Resolved | event rule (shed edges count, back-off after one): plan section 4 rules, A.9, failure table, RISK-050 text. Panic, software and power-on resets stay uncaught, stated |
| 07-F3 | High | Resolved | three outcomes of condition 3 (plan section 7); outcome (c) stops the plan unless the owner decides in a dated note; texts read are named |
| 07-F4 | High | Resolved in part | S1 derives HW-014 at both corners, 100 uF not relaxed; HW-020 (3) pass value is bracketed; the USB-IF text is still unread (S0a) |
| 07-F5 | High | Resolved | "owner's tolerance" removed; the 1.8 A is the assistant's reading, Q10 confirms; acceptance wording quotes [1.70] A and 3.4 times |
| 07-F6 | High | Resolved in part | HW-020 (5) [1] h, (6) [10] min with part temperatures as a pass criterion, TC-213 step 4 rewritten, R2 and R3 extended; pass values are bracketed, nothing is measured |
| 07-F7 | Medium | Resolved | class named (AT or MCT, drift 0.15 %), drift in criterion (1), margins recomputed with `ilim_steps.limits` (1478 to 1687 mA after the pass-5 correction), one maximum |
| 07-F8 | Medium | Resolved | A.3 has one row per clause and criterion (25 rows); HW-021 (3), (4), (6), (7), (8); per-board R_ILIM1 in HW-020 (2); HW-020 (7) |
| 07-F9 | Medium | Resolved in design, unverified | the budget getter follows the interrupt latch, loop bound [50] ms in SW-011 (11), measured in TC-109, fallback thread named; "lower the cap from an ISR" changed to latch plus getter (no driver call from an interrupt); the Type-C sink time is in R2 |
| 07-F10 | Medium | Resolved | SW-011 (9), budget CI check, security NFR, R4 asks the ADR-0007 stage |
| 07-F11 | Medium | Resolved | SW-011 (12) and the budget CI check in S2 |
| 07-F12 | Medium | Resolved in part | measurement definitions in SYS-020 (1), TC-020 and plan section 6 (window, accuracy, reference load, scope on R22, forced Wi-Fi build); numbers bracketed |
| 07-F13 | Medium | Resolved | "colour ratios stay" removed; hue report (k); minimum distinguishable scale from S1; the no-budget case is reported; margin on the dark current stated |
| 07-F14 | Medium | Resolved in part | S0a reads the dark current and channel maximum before Q10, or states it unreadable; tripwire redefined (about 1.05 mA); the read has not been done |
| 07-F15 | Medium | Resolved | rows added: cable, U2 or R23 or GPIO0, U10 stuck high, R_ILIM1 at assembly, crash, FAULT_N shed, CC IC temperature |
| 07-F16 | Medium | Resolved | HIGH_LOCKED is "assumed, not evidenced"; TC-213 at HIGH_LOCKED before unattended use |
| 07-F17 | Low | Resolved | port map: 9 Ported, 9 Changed, 2 Dropped; the old report does not carry over for timing |
| 07-F18 | Low | Resolved | volatile single-writer counters, review item, host case with a call from an ops callback |
| 07-F19 | Low | Resolved | RISK-057 to RISK-059 |
| 07-F20 | Low | Resolved | count 295; R6 pointers by search; F10 closed by a dated note in S0b; ADRs get a status-line pointer only; the commit of the hash is named at the gate |
| 08-T1 | High | Resolved, alternative rejected | as 07-F7; widening the bracket towards 1.8 A was rejected: it would change a number the owner chose without a decision, S1 reports the margins; pass 5 dropped the [1] % rule (the plan's own margins were below it) and Q12 asks the owner whether to keep or widen the bracket |
| 08-T2 | High | Resolved in part | as 07-F14 |
| 08-T3 | High | Resolved | tripwire at about 1.0 mA for white and 1.054 mA for a single colour (pass 5 corrected the white figure), the no-budget result also for a lit request that floors to dark, test (f); the product behaviour is a hand-off item, not designed |
| 08-T4 | High | Resolved, alternative kept as fallback | as 07-F13; largest-remainder rounding is the fallback if the hue report is bad |
| 08-T5 | High | Resolved | as 07-F1 |
| 08-T6 | High | Resolved in part | as 07-F12 |
| 08-T7 | High | Resolved | edge handler writes counter and retained flag from the interrupt; reclassified tests; RV32IMC has no atomic read-modify-write, so single-writer counters |
| 08-T8 | High | Resolved | as 07-F8 |
| 08-T9 | High | Resolved in part | TC-219 table (24 rows) and the TC-105 to TC-110 deltas are in annex B; the full procedures are S2 work |
| 08-T10 | Medium | Resolved | microamps end to end |
| 08-T11 | Medium | Resolved | structural CI check, release condition for the driver integration test |
| 08-T12 | Medium | Resolved | 10 million random frames, one-LED exhaustive grid, 100 % statement and branch for the safety paths, named mutants |
| 08-T13 | Medium | Resolved | init checks the chain, read rule with samples every pass, TC-109 under load |
| 08-T14 | Medium | Resolved | the loop is a `k_msleep` loop |
| 08-T15 | Medium | Resolved | `power_cap_set_inputs_valid`; one no-budget mechanism (return code); the consumer is a hand-off item |
| 08-T16 | Medium | Resolved in part | bench step in TC-107, swap behaviour stated; retention not verified |
| 08-T17 | Medium | Resolved in part | range, 70 degC, [1] h, statement split; the reverse-current value is still open until S0a |
| 08-T18 | Medium | Resolved | as 07-F3 |
| 08-T19 | Medium | Resolved | plan header corrected; this addendum |
| 08-T20 | Medium | Resolved | failure row and TC-219 row 24 |
| 08-T21 | Low | Resolved | as 07-F4 |
| 08-T22 | Low | Resolved | A.6 rows (OUT2, non-compliant cable) |
| 08-T23 | Low | Resolved | Superseded (Q10 confirms), RISK-057 to RISK-059, count 295 |
| 08-T24 | Low | Resolved | no-connect flag per pin in S4 and a test |
| 08-T25 | Low | Resolved | annex C lists hand-added files; TP9 dropped, TP7 stays, one-for-one swap conditional |
| 08-T26 | Low | Resolved | "typical current, no spread margin" on the headline numbers; HIGH_LOCKED assumed |
| 08-T27 | Low | Resolved | no test name in the SYS-020 statement, no symbol in SW-011 (6), non-LED assumption stated, HIGH host-only stated |
| 09-I1 | High | Resolved by an owner question | as 07-F1 |
| 09-I2 | High | Resolved | S4 names the 8 rules, the tables, 22 to about 14 and 31 to about 21 (arithmetic, S4 recounts) |
| 09-I3 | High | Resolved | `fab_check.py` becomes per-profile tables, `r58` tables and the `r58` test stay |
| 09-I4 | High | Resolved | as 07-F7; recomputed here: AT class 1478 to 1687 mA (corrected in pass 5), RT class 1466 to 1701 mA |
| 09-I5 | Medium | Resolved | S4 is one change set with plan 11 S2, Docker and KiCad prerequisite, re-plan if plan 11 changes |
| 09-I6 | Medium | Resolved | checked in the Zephyr tree here: `native_sim` has a GPIO emulator and a counter, no watchdog node, `hwinfo` only power-on and software; the ESP32 driver maps brown-out and watchdog; glue tests use fakes and per-test overlays |
| 09-I7 | Medium | Resolved | the skill's trace rule is edited in S0b; annex C lists the files |
| 09-I8 | Medium | Resolved | disposition paragraph of annex C: freeze at S4, delete at plan 11 S6 on the owner's word |
| 09-I9 | Medium | Resolved | as 07-F2 |
| 09-I10 | Medium | Resolved | plan 14 and plan 17 order in section 7; PWR_FLAGs and captions in S4 |
| 09-I11 | Medium | Resolved | missing clauses added to A.7 and A.11, meaning of [X] stated |
| 09-I12 | Medium | Resolved | `pcb_power_check.py` and its test in S1; HW-013 hung-firmware run reworded |
| 09-I13 | Low | Resolved | header names the reviewed text; the hash covers a named commit |
| 09-I14 | Low | Resolved | total nets 91 to 85, `unconnected-` nets 13 to 17 (reviewer count, S4 recounts) |
| 09-I15 | Low | Resolved | README row and `readme_facts.py` move to S2 |
| 09-I16 | Low | Resolved | status-line wording "Accepted (partly superseded by ADR-0030; survivors listed there)"; `readme_facts.py` rerun in S0b |
| 09-I17 | Low | Resolved | the chain is latch [1] + loop bound [50] with the frame transmit inside it; the loop bound is in SW-011 (11) |

## Pass 5: Draft 3 readiness (NO-GO)
- **Report:** `10-readiness-draft3.md` (B1 to B6, N1 to N9; checks that passed are in its section C). Raw, unedited subagent output with header lines. Keys below are `10-Bn` and `10-Nn`. Stateless AI subagent, **not independent of the author**; no human has read the plan.
- **Text reviewed:** the working tree of 2026-12-04 after commit `a2567af`, with reports 06 to 09 untracked. No hash was taken.
- **Verdict:** NO-GO. Blockers B1 to B3 and B5 cannot be cleared by editing: the plan is not approved, the gate to Q10 is not met, Q11 is open and S4 depends on an unapproved plan. B4 and B6 and the defects N1 to N9 are handled below. **A second readiness pass on the corrected text has not run; there is no GO verdict.**
- **Facts this record checked (not only relayed):** the white tripwire at 1.008 mA (10-N1, integer rules); the retained-flag rule of `gate_boot` (`gate.c` lines 77 to 78: `counted` needs the cause, GATE_OK_RB high and no flag), so an edge then a reset counts nothing (10-N2); the U7 limits with `ilim_steps.limits` and `tol_eff` over -40 to 105 degC: 1481 to 1684 mA (no drift), 1478 to 1687 mA (`vishay_mct_class025`, 0.15 %), 1466 to 1701 mA (RT, 1.0 %), 1461 to 1705 mA (1 %, 100 ppm/K); the default `T_RESISTOR_C` is -20 to 85 degC and `tol_eff` takes the largest excursion from 25 degC, so 60 K at the default and 80 K here (10-N3); the status words of SYS-001, SYS-002, SYS-018, SYS-020 and SYS-032 in `system.md` (10-N6); the status lines of the eight ADRs (all Accepted); `sw/app/boards/` holds only `.gitkeep`; the target build of `docs/verification/reports/sw-target-build-2026-11-18.md` used `esp32c3_devkitm` (10-N4). `check_traceability.py` (295 items, 0 errors, 0 warnings) and `check_docs_style.py` (no findings; it scans `docs/user/**` only) rerun after the fixes. **Not run:** KiCad, the generator, twister, any bench test, any datasheet or standards read.
- **Open after this pass:** Q11 and Q12 (owner); ADR-0030; `regulatory-check` R1 to R6; the S0a datasheet and USB-IF reads (they need network access); a second readiness pass returning GO; the owner reading Draft 3; a named commit to hash (only when the owner says "commit").

| Key | Severity | Fate | Where |
|-----|----------|------|-------|
| 10-B1 | Blocker | Open (process) | the owner approves plan and annex by file and SHA-256 (Q10); nothing under `sw/`, `hw/` or `mech/` changes before |
| 10-B2 | Blocker | Open (process) | the gate to Q10 lists the six conditions; Q11 and Q12 are now named in it; ADR-0030, `regulatory-check`, the S0a reads and a GO pass are S0a work |
| 10-B3 | Blocker | Open (owner) | Q11 recommends option A; the annex writes A marked "pending Q11" |
| 10-B4 | High | Resolved by text, owner question added | the margins are 8 mA and 13 mA (0.6 % and 0.8 %), the "[1] %" rule is dropped because the plan's own figures broke it, Q12 asks to keep or widen the bracket (recommended: [1.45] to [1.72] A, margins 28 and 33 mA); the leakage sensitivity is a line of HW-020 criterion (1) |
| 10-B5 | Blocker (S4) | Accepted as stated | the plan already orders S4 after S3 and plan 11; not an editing defect |
| 10-B6 | High | Accepted as stated | the plan says twister and CI did not run; `pip install ply pyelftools` is in S2; S2 evidence comes from CI until then |
| 10-N1 | Medium | Resolved | white goes all dark at about 1.008 mA, a single colour below 4 of 255 at 1.054 mA and all dark at 1.196 mA; plan 145 and 193, annex A.2, A.2a |
| 10-N2 | Medium | Resolved | `shed_seq` (interrupt) and `shed_counted` (loop) in the store; boot and step count the difference; new host cases (edge above DEFAULT then reset, edge at DEFAULT then reset, power-on clears both); annex A.9 and TC-107 |
| 10-N3 | Medium | Resolved | drift 0.15 % (soldering 0.05 % plus life 0.10 %), bracket 1478 to 1687 mA, design value about 1687 mA, `t_range` -40 to 105 degC stated with the 80 K excursion; plan 63, 210, annex A.4 |
| 10-N4 | Medium | Resolved | `led_out.h` sketch, `power_cap_ctx` fields, `led_out_poll()` without a parameter, boards `native_sim` and `esp32c3_devkitm` with their overlays, test letter (f) only |
| 10-N5 | Medium | Resolved | `scripts/check_led_choke_point.py` and its test, the test of `scripts/check_power_budgets.py`, each with failing trees; the S2 list and the CI row name them |
| 10-N6 | Low | Resolved | SYS-002 and SYS-018 are Draft; plan header and annex A.2a |
| 10-N7 | Low | Resolved | ADR-0030 supersedes four (ADR-0010, 0016, 0023, 0024; status-line pointer) and names four (ADR-0004, 0018, 0021, 0025; not edited); header, S0b and section 8 agree |
| 10-N8 | Low | Resolved | SW-011 (3) and the `led_out` text say "when no reference frame is set" |
| 10-N9 | Low | Open (owner) | the commit to hash is named when the owner asks for a commit; Q10 names it |

## Pass 6: S0a datasheet read (not a review pass)
- **Done by the assistant, 2026-12-04:** the WS2812B-2020-V6 datasheet was downloaded from the URL in `hw/evidence/parts/ws2812b-2020-v6.yaml`; its SHA-256 equals the recorded `f40ae448...da49`. Result: quiescent current at most 1 uA per LED (page 3, no data, channels off, 25 degC, 5 V); no channel-current minimum or maximum; no temperature figure. Recorded as claim `WS2812B-2020-V6.i_quiescent` (unverified; quote checked against page 3 with `check_part_evidence.py`). Closes the read part of blocker 10-B2 (4); the dark current of a lit ring and the channel maximum stay open as bench items (plan 13 A7).
- **Found on the way:** the existing claim `WS2812B-2020-V6.vil` fails the quote-on-page check (the quote omits the empty maximum cell of the table row). The check had never run for this file (no datasheets folder in CI). Not fixed here.

## Pass 7: second readiness pass on Draft 3 (NO-GO, text defects corrected)
- **Report:** `11-readiness-draft3-pass2.md` (O1 to O5, T1 to T10; section C of the report lists what it checked and found correct). Raw, unedited subagent output with header lines. Keys below are `11-On` and `11-Tn`. Stateless AI subagent, **not independent of the author**; no human has read the plan.
- **Text reviewed:** the working tree after commit `24b7477` (plan, annex, ADR-0030 Proposed, matrix section R1 to R6). No hash was taken.
- **Verdict:** NO-GO. Owner blockers O1 to O5 cannot be cleared by editing. T1 to T10 were checked against the files by the assistant (all ten hold, T3 only in part) and corrected in the Draft texts. **A third readiness pass on the corrected text has not run; there is no GO verdict.**
- **Facts this record checked (not only relayed):** plan line 8 and section 3 said ADR-0030 does not exist (it exists, Proposed); the annex TC-219 row still carried the first window [1.47] to [1.70] A; annex A.4 (4) and ADR-0030 still called the TPS2553 reverse-current figure unread although matrix F18 holds it; annex C asked for a note or an amendment in 14 ADRs, against `docs/process/README.md` ("ADRs are immutable once Accepted"); annex A.11 had a clause with no test; the S2 row had no MISRA statement; TC-108 has `Procedure: TBD`; `check_traceability.py` now reports 296 items. Not run: KiCad, generator, twister, bench, any standards or Type-C read.

| Key | Severity (reviewer) | Fate | Where |
|-----|---------------------|------|-------|
| 11-O1 | Blocker | Open (owner) | approval of plan and annex by file and SHA-256 (Q10); do not hash before this record is read |
| 11-O2 | Blocker | Open (owner) | R1 and R2 note (matrix, outcome (c)) |
| 11-O3 | Blocker | Open (owner) | Type-C adjustment time against the [100] ms of A-5 (matrix F16, the figure is from memory) |
| 11-O4 | Blocker | Open (owner) | U7 above its 1.5 A row at [1.72] A (matrix F17), R3 evidence |
| 11-O5 | Medium | Open (owner) | re-hash of `tps2553.yaml` or keep the old hash with a note (matrix F18); ADR-0030 and annex A.4 now mark the TPS2553 figures unverified |
| 11-T1 | High | Resolved | plan status line, section 3 heading and the S0a row say ADR-0030 exists and is Proposed |
| 11-T2 | Low | Resolved | plan section 8: 296 items, 0 warnings |
| 11-T3 | High | Resolved in part | the two sentences did not contradict each other (interrupt sets, boot clears); the gap was the steady-state clear. The step semantics now say who clears `supply_flag` (boot after use, step when the inputs are valid again), ported unchanged from `gate.c` lines 79, 80 and 208 to 210, with the port cases `_d_flag_not_counted_and_cleared` and `_g_stale_flag_cleared` |
| 11-T4 | Medium | Resolved | annex TC-219 row: [1.45] to [1.72] A. The other copies of the first window are history notes of Q12 and stay |
| 11-T5 | Medium | Resolved | annex A.4 (4) carries [1 uA] with its condition (6.5 V and 0 V, not 5.0 V) and the unequal SHA-256; ADR-0030 lines on "not known yet", item 4 of ADR-0010 and the evidence list say what was read and that the datasheet is silent on an open or shorted ILIM pin |
| 11-T6 | Medium | Resolved | the unused-pin clause is verified by TC-109 (e) (readback on the `native_sim` GPIO emulator) |
| 11-T7 | High | Resolved | annex C: ADRs get no edit except the status-line pointer on ADR-0010, 0016, 0023, 0024; S0a checks ADR-0009, 0012, 0017, 0019, 0020 and 0022 for a decision that depended on the gate (**not done yet**) |
| 11-T8 | Low | Resolved | S2 row: no MISRA report, no MISRA claim |
| 11-T9 | Low | Resolved | S1: the channel-current margin is a stated parameter until the TC-219 bench sample replaces it |
| 11-T10 | Low | Resolved | S2 row: the TC-108 procedure is written before any SW-008 code |

## Pass 8: third readiness pass on Draft 3 (NO-GO, partly corrected)
- **Report:** `12-readiness-draft3-pass3.md` (owner items OB-1 to OB-10, text defects TD-1 to TD-18; its "what I verified" part lists what it found consistent). Raw output with header lines. Keys below are `12-OB-n` and `12-TD-n`. Stateless AI subagent (it stopped once on a rate limit and was resumed with the same task), **not independent of the author**; no human has read the plan.
- **Text reviewed:** the working tree at commit `de82f49` (tree clean). SHA-256 of the plan `9cc559c3e280cde28cc3d9a78a2d2b35d0536038e0d2906acdae14f433c5f1b1` and of the annex `a25bed404dccd3a675bbca3a90a4360a9e7e161fe038c7cbe6d334b12038c507`, recomputed by the assistant and equal to the reviewer's. **The plan and the annex changed after this pass** (the corrections below), so neither hash is the one above.
- **Verdict:** NO-GO. OB-1 to OB-4 are blockers that only the owner can clear (they repeat 11-O1 to 11-O4; OB-5 repeats 11-O5). **A fourth pass has not run; there is no GO verdict.**
- **What the assistant checked against the repository (not only relayed):**
  - 12-TD-1 holds. `gate.c` lines 77 and 78 give `counted = ... && gate_ok_first_read && !ctx->store.gate_flag`, so a reset with the flag set is not counted; lines 205 to 213 clear the flag when the gate is ok again. The plan said "a reset with the flag set and a cause that counts is one event". **Corrected** (plan, section 4).
  - 12-TD-2 holds in part: `sw/app/tests/gate/src/main.c` asserts on `fk.sel2` and `fk.sel3` (lines 123 to 171 and elsewhere), which no longer exist. **Not checked:** which three cases the reviewer means, and so the new Ported and Changed counts. Open.
  - 12-TD-3 holds in part: `led_driver.h` appears in the plan only at line 126 and not in the S2 file list. Whether the seam contradicts itself is a design choice. Open, owner or design decision.
  - 12-TD-4 holds in part: annex C lists `ilim_steps.py` and its test for deletion at plan 11 S6, and HW-020 (1) names `ilim_steps.limits` and `tol_eff`; section 5 S4 says it stays as the `r58` model until then. `amendment2_numbers.py`, `pcb_power_check.py` and `fab_check.py` import it. Open.
  - 12-TD-11 holds in part: `test_pcb_power_check.py` asserts `RING_CURRENT_A * 1000.0 == ilim_steps.STEP3_MAX_MA` (line 81). **Not run:** the power check on the stored board. Open.
  - 12-TD-14 holds (plan section 6, `led_out` row, items (c) and (d)). **Corrected:** "with no reference set".
  - 12-TD-15 holds for two items: Q12 said "Draft 4 writes W" while the status is Draft 3, and section 4 said "S0a checks the stock before the owner fixes the value" after the owner fixed 16.2 kohm. **Corrected.** The garbled header fragment, the "names no drift class" sentence and the ADR-0004 quote were **not checked**. Open.
  - 12-TD-16 holds in part: the annex has a `Regulatory` field in two requirement statements (lines 73 and 79); SW-011 was not read for it. Open.
  - 12-TD-17 holds in part: only the S0a row lists `CHANGELOG.md`. **Corrected** for S1, S2 and S4. The `pip install ply pyelftools` item was **not verified** (`scripts/ci_sw.sh` runs `west packages pip --install`; whether that installs `ply` and `pyelftools` was not read). The twister timeout item is open.
  - 12-OB-7: `grep -rIl r58r8 sw hw scripts` finds only `scripts/tests/test_hwq_rules_dq.py`, so no generator code carries the profile today.
  - **Not checked at all by the assistant:** 12-TD-5 to 12-TD-10, 12-TD-12, 12-TD-13, 12-TD-18 and 12-OB-5 to 12-OB-10 (the owner items stand as reported). Not run: KiCad, the generator, twister, bench, any standards or Type-C read.

| Key | Severity (reviewer) | Fate | Where |
|-----|---------------------|------|-------|
| 12-OB-1 | Blocker | Open (owner) | approval of plan and annex by file and SHA-256 (Q10); same as 11-O1 |
| 12-OB-2 | Blocker | Open (owner) | R1 and R2 note (matrix, outcome (c)); same as 11-O2 |
| 12-OB-3 | Blocker | Open (owner) | Type-C sink-adjust time against the [100] ms of A-5 (matrix F16); same as 11-O3 |
| 12-OB-4 | Blocker | Open (owner) | U7 above its 1.5 A row at [1.72] A (matrix F17); same as 11-O4 |
| 12-OB-5 | Major | Open (owner) | TPS2553 evidence hash (matrix F18); same as 11-O5 |
| 12-OB-6 | Major | Open (owner) | owner confirmations: answers 3, 6, 7, 9, the term Superseded, reading (ii), the ADR-0004 item 4 waiver, ADR-0030 status |
| 12-OB-7 | Major | Open (owner) | S4 needs plan 11 (Draft 4, unapproved), KiCad in Docker and an order against plan 17 |
| 12-OB-8 | Major | Open (owner) | 16.2 kohm, 0.1 %, at most 50 ppm/K part: no MPN, no stock (the session proxy refused `lcsc.com`, reviewer's statement) |
| 12-OB-9 | Major | Open (owner) | evidence only a bench, a text or the owner can give (dark current of a lit ring, RTC retention, USB-IF inrush text, ADR-0007 stages): which must exist before S2 and which before a unit leaves the owner |
| 12-OB-10 | Minor | Open (owner) | behaviours approved only with the annex: wobble above DEFAULT counts as an SW-007 event, HIGH_LOCKED placeholder, pull-downs on unused pins; list them in Q10 |
| 12-TD-1 | Major | Resolved | plan section 4: a reset with the flag set is not counted; the step clears the flag when GATE_OK_RB reads high |
| 12-TD-2 | Major | Corrected | reclassify the cases that assert `fk.sel2` as Changed, recount 9 / 9 / 2 in the plan header, section 6 and annex B |
| 12-TD-3 | Major | Corrected (assistant's choice) | choose one `led_driver` seam, define what the choke-point script scans, add `led_driver.h` to the S2 files |
| 12-TD-4 | Major | Corrected | keep `ilim_steps.py` as a shared model, or give `power_budget.py` its own copy with a test |
| 12-TD-5 | Major | Corrected (Drafts written) | full Draft statements and criteria for SW-007 and SW-009, final SYS-001 text, a testable indication or no LED indication in SW-007 |
| 12-TD-6 | Major | Corrected (assistant's choice) | SW-008: state that SW-005's six-read rule satisfies it, or write TC-108 and add the config fields |
| 12-TD-7 | Major | Corrected (text; no build run) | host build of the glue without a watchdog node, a target-build step, the glue header and test seam |
| 12-TD-8 | Major | Corrected | machine-readable approved-budgets file, CLI of both check scripts, mutation procedure |
| 12-TD-9 | Major | Corrected (assistant's definitions) | define the temperature quantity and "rating", state the U7 excursion, add a thermal script to S1 |
| 12-TD-10 | Major | Corrected (assistant's choice) | state per `power_edge` value what each edge touches, add host cases |
| 12-TD-11 | Major | Corrected | name all affected `pcb_power_check` cases and tests, define the ampacity check, protect the frozen `r58` run |
| 12-TD-12 | Minor | Corrected | SW-005 (1) [700] ms against a worst case of about 795 ms (reviewer arithmetic, not recomputed) |
| 12-TD-13 | Minor | Corrected | A.6 rows for HW-014 (2) and (3), HW-015 wording, HW-017 criteria |
| 12-TD-14 | Minor | Resolved | plan section 6, items (c) and (d): "with no reference set" |
| 12-TD-15 | Minor | Corrected | two items corrected (Q12 wording, stale stock parenthesis); three items not checked, open |
| 12-TD-16 | Minor | Corrected | split the two-"shall" statements or justify them, `Regulatory` field of SW-011 |
| 12-TD-17 | Minor | Corrected | `CHANGELOG.md` added to S1, S2 and S4; `pip` item not verified; twister timeout open; HW-020 (7) has no S1 activity, open |
| 12-TD-18 | Minor | Corrected (assistant's choice) | exact `power_cap_ctx`, fate of `unknown_count`, window and `cap_changed` rules, `power_cap_init` return type |

**Follow-up of 2026-12-05 (the assistant corrects every text defect).** The fates "Corrected" above mean: the plan and annex now carry a text for the finding. They are **not** reviewed by a goldfish yet and they add claims that a fourth readiness pass has to attack: the SW-005 worst case of 794 ms and the bracket [800] ms (arithmetic of the assistant), the ampacity check and `u7_thermal.py` of S1, the link-time `led_driver_send` seam and its scan rule, the `power-budgets.json` schema and the two scripts' command lines, the full Draft statements and criteria of SW-007 and SW-009 and the SW-008 design (no new mechanism), and the per-edge rules. Facts the assistant checked while correcting: `gate.c` lines 77 and 78 and 205 to 213; the gate tests that assert on `fk.sel2` or `fk.sel3` are `test_tc107_a_backoff_blocks_raise`, `_b_three_resets_lock` and `_h_elapsed_time_survives_clock_restart` among the Ported cases (port map now 6 Ported, 12 Changed, 2 Dropped, total 20); HW-015 has no "step" wording; ADR-0004 item 4 ends "or a connector rating"; compliance-matrix F17 quotes TJ about 81 to 108 degC at 1.72 A and 35 degC ambient; `zephyr/scripts/requirements.txt` includes `requirements-base.txt` (`pyelftools`) and `requirements-build-test.txt` (`ply`), and `ci_sw.sh` runs `west packages pip --install`. Not run: any build, twister, KiCad, `ilim_steps` or the power check. Design choices that the owner has to confirm are listed in Q10 of the plan. Owner items 12-OB-1 to 12-OB-10 are untouched.

## Pass 9: fourth readiness pass on Draft 3 (NO-GO, text defects mostly corrected)
- **Report:** `13-readiness-draft3-pass4.md` (owner items OB-1 to OB-7, text defects TD-1 to TD-24). Raw output with header lines. Keys below are `13-OB-n` and `13-TD-n`. Stateless AI subagent, **not independent of the author**; no human has read the plan.
- **Text reviewed:** the uncommitted working tree after the pass 8 corrections. SHA-256 of the plan `32b57f0de4d8aa8f6edef801e26b286c8d7cd30389cd0b200d2589e1e6d837ce`, of the annex `8f52bf10991bc2d330c0e7b25820940f130912002c3ae666ea0a7402322be03c`, taken by the assistant before the subagent started. Both files changed afterwards (the corrections below).
- **Verdict:** NO-GO. The reviewer names the missing approval (13-OB-1) as the first reason and four text defects as the second. **A fifth pass has not run; there is no GO verdict.**
- **Observation on the gate (for the owner):** the readiness question of the skill ("could you implement this exactly, without asking questions?") cannot return GO while the plan is not approved, so the Q10 gate "a second readiness pass returned GO" cannot be met by editing. Passes 8 and 9 found 18 and 24 text defects; part of pass 9 is due to the pass 8 corrections (13-TD-1, 13-TD-2, 13-TD-4, 13-TD-17, 13-TD-19 were introduced or left open by them). The owner decides what the Q10 gate means (for example: "no Blocker or Major text defect, owner items listed separately").
- **What the assistant checked against the repository:** 13-TD-1 holds (annex lines 11 and 81 still said 1222 ms while A.7 (1) said 794 ms); 13-TD-4 holds (`zephyr/boards/espressif/esp32c3_devkitm/esp32c3_devkitm.dts` has `watchdog0 = &wdt0` at line 30 and `&wdt0` at line 89, so the plan's "the overlay defines watchdog0" was wrong); 13-TD-16 holds (plan section 3 said "at most 1.7 A"); 13-TD-17 holds (`docs/process/README.md` line 46 lists `Superseded` and `Withdrawn` without a rule for a replaced requirement); 13-TD-19 holds for the bold markers of Q10 and **does not hold** for annex C (the annex states the command: "Command (hardware, scripts, software) ... gives 51 files"); 13-TD-20 holds (status and date lines); 13-TD-7 holds (TC-001 line 5, TC-002 line 14 and TC-018 line 158 of `docs/verification/test-cases-system.md` exist and the annex has no row). **Not checked by the assistant:** 13-TD-2 (the reviewer's scratch simulation, 795 ms, is not repository evidence and was not rerun), 13-TD-3 and 13-TD-10 beyond the plan text, the `.rtc_noinit` claim (reviewer's reading of `default.ld`), 13-TD-5 (TC-107 (f) was not read), 13-TD-8, 13-TD-11, 13-TD-18, the thermal-shutdown figure of 13-TD-23, and 13-OB-3 (it counts "twelve" owner blockers; the pass 8 list has ten).

| Key | Severity (reviewer) | Fate | Where |
|-----|---------------------|------|-------|
| 13-OB-1 | Blocker | Open (owner) | approval of plan and annex by file and SHA-256 (Q10) |
| 13-OB-2 | Blocker | Open (owner) | R1 and R2 note (outcome (c)) |
| 13-OB-3 | Blocker | Open (owner) | the ten owner items of pass 8 (12-OB-1 to 12-OB-10); the reviewer asks for the list in section 7 or Q10 so the owner answers once; not done |
| 13-OB-4 | Blocker | Open (owner) | answers taken under the assistant's reading, the Type-C figure against the 100 ms reaction |
| 13-OB-5 | Blocker | Open (owner) | waiver of ADR-0004 item 4 and compliance-matrix F10 |
| 13-OB-6 | Major | Open (owner) | bench and purchase evidence: LED current, part stock (WS2812B V6, 16.2 kohm 0.1 % part), TPS2553 hash |
| 13-OB-7 | Major | Open (owner) | S1 budget table must be approved before S2 has real numbers; S4 waits for the approved plan |
| 13-TD-1 | Major | Corrected | annex lines 11 and 81: about 1.4 s, pointing to A.7 (1) |
| 13-TD-2 | Major | Corrected in part | bracket [850] ms; S1 derives the bound by exhaustive search; TC-105 (k) uses the spacing pattern that the search finds; the reviewer's 795 ms is not rerun |
| 13-TD-3 | Blocker | Corrected (assistant's choice) | `led_driver_stub.c` with `CONFIG_BUSY_LIGHT_LED_DRIVER_STUB`, S2 file list |
| 13-TD-4 | Major | Corrected | the board already defines `watchdog0`; overlays and console settings are S2 deliverables with a build check each |
| 13-TD-5 | Major | Corrected in part | fallback (b) row added; weakened LED indication added to Q10; the reviewer's "TC-107 (f)" not read, open |
| 13-TD-6 | Blocker | Corrected (assistant's proposal) | palette of six colours, HSV hue difference, limit [15] degrees set by S1 |
| 13-TD-7 | Major | Corrected | annex B paragraph and plan section 8 name TC-001, TC-002 and TC-018 per power level; procedures stay with the animation plan |
| 13-TD-8 | Major | Open (re-scoped) | the plan now says the register texts are drafted in S0b; no register text is drafted here |
| 13-TD-9 | Major | Corrected | `locked` and `supply_flag` in their own words, host case |
| 13-TD-10 | Blocker | Corrected (assistant's choice) | `.rtc_noinit` variable, `CONFIG_GPIO_GET_CONFIG=y`, `native_sim` substitute; not checked against the linker script |
| 13-TD-11 | Major | Corrected | port map: valid-magic helper for literal stores |
| 13-TD-12 | Major | Corrected | A.4 (2): band by inverting `ilim_steps.limits`, rework or reject, `fab_check.py` scope |
| 13-TD-13 | Major | Corrected | scan names the LED-strip entry points, a failing tree with `led_strip_update_rgb` |
| 13-TD-14 | Major | Corrected | `report_sha256` compared, `mutants.json` as the data list |
| 13-TD-15 | Major | Corrected | `ci.yml` and `pyproject.toml` in the S2 list, conditional on what CI already runs |
| 13-TD-16 | Minor | Corrected | section 3 names the HW-020 maximum [1.72] A |
| 13-TD-17 | Minor | Corrected | plan and annex say what the lifecycle lists |
| 13-TD-18 | Minor | Open | HW-013 title and HW-003 row not compared with `hw.md` (the HW-013 title there is "Thermal limit in the closed housing at the top current step") |
| 13-TD-19 | Minor | Corrected in part | Q10 bold markers fixed; the annex C command is already stated in annex C (rejected for that half) |
| 13-TD-20 | Minor | Corrected | plan status and date lines |
| 13-TD-21 | Minor | Corrected | HW-020 "Verified by" names criteria 1 and 7 |
| 13-TD-22 | Minor | Corrected | TC-219 row 7: [25] degC room ambient; rating defined in A.4 Terms |
| 13-TD-23 | Minor | Corrected | `u7_thermal.py` pass: at least [10] K below the shutdown threshold of `tps2553.yaml` |
| 13-TD-24 | Minor | Corrected | section 4 says which model the U7 table uses |

## What the review does not show
- No reviewer ran KiCad, the generator, a firmware build or a bench test. The U7 bracket, the part and net counts and the brightness table are recomputed from repository data by the assistant and one reviewer, not measured.
- The reviewers and the author are AI. The review is not independent evidence until the owner approves.
- The owner's decisions are open: plan 13 questions 1 to 12, above all 1 (withdraw HW-010 knowingly), 2 (keep U5 and U10), 3 (reading of "+20 %") and 5 (cap policy).
- Nothing Approved was edited. No requirement, ADR, risk or code was changed, no commit was made, and `regulatory-check` was not run.
