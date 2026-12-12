# RV-024 report 11: second implementation-readiness goldfish on plan 13 Draft 3 (NO-GO)

Raw, unedited subagent output (header lines added). Stateless subagent given only the plan path, the files it references and the implementation-readiness instruction of the skill `egm-review` (GO or NO-GO). Date: 2026-12-04. Subject: `docs/plans/13-no-hardware-current-gate.md`, its annex, ADR-0030 (Proposed) and the matrix section R1 to R6, working tree after commit `24b7477`. Not independent of the author; no human read the plan. Keys used in the RV-024 record: `11-On` (owner) and `11-Tn` (text).

---

READINESS REPORT

Subject: docs/plans/13-no-hardware-current-gate.md (Draft 3), with docs/plans/13-annex-requirement-drafts.md, ADR-0030 (Proposed), the requirements, compliance-matrix.md section R1 to R6 (lines 111 to 140), and the scripts and tests the plan names.
Question: could this be implemented exactly as written, without asking questions?
No repository file was edited. Scratch files are in /tmp/claude-0/s/646685724801/scratchpad.

VERDICT: NO-GO for implementation.
- 4 owner blockers (O1 to O4) cannot be cleared by editing. They are approval, the R1/R2 note, and two decisions that the matrix leaves open.
- 7 blockers (T1 to T7) can be cleared by editing the text. Most are stale or contradictory statements that two implementers would read differently.
- After the T-items are fixed, the plan's own first step S0a (drafts only, no Approved text edited) can start. S1 to S5 still need O1 to O4. CLAUDE.md rule 1 forbids changes in sw/, hw/ and mech/ without an Approved requirement, and only the owner approves.

A. BLOCKERS THAT NEED THE OWNER

| ID | Severity | Finding | Evidence | Recommendation |
|---|---|---|---|---|
| O1 | Blocker | Plan, annex (HW-020, HW-021, SW-011, TC-111, TC-219, amended SYS-001/020/032 and SW-005 to SW-010) and ADR-0030 are all Draft or Proposed. Nothing in sw/ or hw/ can trace to an Approved requirement. Q10 also asks the owner to confirm the four answers the assistant took under the owner's rule (3, 6, 7, 9) and the term Superseded for HW-010. | Plan Q10: "Do you approve this plan and the annex, by file and SHA-256, in docs/journal/<date>-owner-approval-plan-13.md". ADR-0030 status Proposed. CLAUDE.md rule 1. | The owner reviews and approves by SHA-256 after the T-fixes. Annex C is regenerated just before the hashes are taken, so do not hash before the T-fixes. |
| O2 | Blocker | R1 (is a firmware cap an acceptable safeguard under EN 62368-1) and R2 (what a Type-C source expects from an over-drawing sink) are outcome (c): not answered from a read text. They need a named competent person's answer, or a dated owner note accepting the risk in the owner's own words. The plan's condition 3 says the assistant never treats (c) as (a). | Matrix lines 119 and 120: "Open, owner note needed". F15 High. F19: "the image is the only limiter". | Owner note, or a lab or competent person. Until then the firmware cap cannot be called a safeguard anywhere, including HW-020 rationale and user documents. |
| O3 | Blocker for firmware timing | The plan's reaction time of [100] ms (owner's A-5) may conflict with the Type-C sink-adjustment time of about 60 ms. The TUSB321 debounce (133 ms typical) comes before the edge appears. The matrix cites the 60 ms from memory (marked verify). The Type-C text is not in the repository. | Matrix F16 High: "from memory the Type-C specification gives a sink about 60 ms (tSinkAdj)". Open question (2): "do you keep 100 ms for A-5". | The owner supplies the text or a source, or decides to keep 100 ms and accepts the conflict. SW-006, SW-009 and the 6-reads x 100 ms rule in the plan cannot be fixed until this is decided. |
| O4 | Blocker for HW-020 | At the HW-020 maximum of [1.72] A, U7 is above its recommended continuous-current row (1.5 A at TJ up to 105 degC, 1.2 A at 125 degC). R3 is "Open, partly analysed". Connector and track ratings are not closed. | Matrix F17 High; R3 row. | The owner accepts or changes the [1.45] to [1.72] A bracket (Q12 W was answered 2026-12-04, but F17 was found after it) and states what evidence closes R3. |
| O5 | Medium | The TPS2553 datasheet copy used by the matrix has a different SHA-256 from the one in hw/evidence/parts/tps2553.yaml. The 16.2 kohm and bracket analysis rests on figures read from that copy. | Matrix F18: "SHA-256 b6a2d18c...6445e, not equal to the edd76d15...a3385 in tps2553.yaml". | The owner decides whether to re-hash the evidence file. Do not let S1 cite tps2553.yaml values as verified before that. |

B. BLOCKERS THAT EDITING THE TEXT CAN CLEAR

| ID | Severity | Finding | Evidence | Recommendation |
|---|---|---|---|---|
| T1 | High | Plan line 8 says ADR-0030 does not exist. It exists, status Proposed. S0a is shown as not yet done. | Plan line 8: "ADR-0030 (written in S0a, Proposed; it does not exist yet)". The file docs/decisions/ADR-0030-no-hardware-current-gate.md exists. | Say "ADR-0030, Proposed, in docs/decisions/". Check whether the S0a row still lists ADR-0030 as a deliverable still to be done. |
| T2 | Low | The traceability count in the plan is stale. | Plan line 255: "check_traceability.py passes today (295 items, 0 errors, run 2026-12-04)". My run: "296 items, 0 errors, 0 warnings". | Update to 296 or drop the number and name the command only. |
| T3 | High | The retained-store behaviour of the supply flag is stated two ways. The sketch says the flag is "written by the interrupt, cleared by the boot". The step semantics say on_edge "sets the retained flag" and increments the retained shed_seq. The ported gate_step cleared gate_flag when gate_ok. The plan does not say where the new code clears the flag, or whether that is a change from the port. TC-107-style tests need the answer. | Plan line 91: "bool locked, supply_flag; /* supply_flag: written by the interrupt, cleared by the boot */". Line 117: "it sets the retained flag, and when above_default is set it also increments the retained shed_seq". sw/app/src/gate.c: gate_step clears gate_flag when gate_ok. | Add one sentence: who clears supply_flag, when, and which test covers it. State that this differs from gate.c if it does. |
| T4 | Medium | The TC-219 acceptance window in the annex still uses the old bracket. | Annex line 173: "inside [1.47] to [1.70] A". HW-020 and ADR-0030 line 82 say [1.45] to [1.72] A. | Change to [1.45] to [1.72] A. Search the annex and ADR for other copies of [1.47] and [1.70]. |
| T5 | Medium | Text says the TPS2553 reverse current and ILIM-pin behaviour are unread. F18 now gives the reverse-comparator figures (trip at VOUT minus VIN of 95 to 190 mV, switch off after 3 to 7 ms, with the current in that window computed). | Annex A.4 (4): "[value from the TPS2553 datasheet; S0a reads it, it was not read for this plan]". ADR-0030 lines 18 and 122: "the TPS2553 reverse-current figure and ILIM-pin fault behaviour are unread". Matrix F18 last sentences. | Fill the criterion value from F18, pointing to the copy with the unequal SHA (O5). State separately whether ILIM-pin open or short behaviour was read. ADR-0030 is Proposed, so editing it is allowed. |
| T6 | Medium | Annex A.11 adds a clause that GPIO3, GPIO10, GPIO20 and GPIO21 are configured as inputs with internal pull-down, never outputs. No test or verification is named, which breaks rule 6 and the plan's own "every deliverable has a test" aim. | Annex line 155: "configured as inputs with the internal pull-down so that they do not float, never as outputs (design choice; they are unconnected)". | Name a verification (for example a unit test of the pin-config table, or the build-configuration inspection already named for TC-109 (f)), or drop the clause. |
| T7 | High | Annex C says every one of 35 documents gets "a note or an amendment". 14 of them are ADRs (0004, 0009, 0010, 0012, 0016 to 0025). Accepted ADRs are immutable, so an amendment cannot be a note inside them. | Annex line 236: "Documents that name the gate (non-history; 35 files)". | Split the list. For ADRs, record the change only through ADR-0030's partial-supersession lists (ADR-0030 lines 96 to 101). Edit-in-place or notes apply only to non-ADR documents. Update the "51 files" impact figure if it counts these. |
| T8 | Low | Static-analysis steps in S2 do not mention MISRA. coding-sw.md names the cppcheck MISRA addon (to be decided in ADR-0001), and says never to claim MISRA compliance without a report. The plan covers clang-tidy, gcc -Wall -Wextra -Werror, gcov and sanitizers. | docs/standards/coding-sw.md; docs/verification/reports/sw-gate-unit-tests.md: "No MISRA report exists, so no MISRA claim is made". | Add one sentence: S2 produces no MISRA report and no MISRA claim; any DEV-nnn is recorded when a report exists. |
| T9 | Low | The WS2812B-2020-V6 evidence gives 12 mA per channel as typical only, with no minimum or maximum, and one quiescent figure for an LED that gets no data and has all channels off (1 uA max). The 0 and 1 mA per LED dark-current bracket in the plan is an assumption, as the evidence file says. | hw/evidence/parts/ws2812b-2020-v6.yaml: "this row does not support or refute that figure for a lit ring. Bench measurement (TC-219) decides." Plan line 18, "no spread margin: best cases". | Keep, but say in S1 where the spread margin comes from (bench over N samples), because the datasheet gives none. |
| T10 | Low | docs/verification/test-cases-sw.md has TC-108 with "Procedure: TBD". I did not confirm whether the plan or annex relies on TC-108. | test-cases-sw.md, TC-108. | If S2 depends on TC-108, write its procedure first. If not, ignore. |

C. CHECKED AND FOUND CORRECT
- Netlist: hw/kicad/spike-gate/tests/data/full-r58.net parses to 144 parts and 91 nets (78 named, 13 unconnected-). Removing the planned parts gives 124 parts and 85 nets, as the plan states.
- Generator rule count: LAYOUT_RULES 16 plus INPUT_PATH_RULES 6 equals 22 (pcb_full.py). No-connect flags in layout_full.py lines 677 to 709 were read.
- U7 bracket table and drift cases: recomputed from ilim_steps.py (limits, tol_eff, DRIFT_SETS, T_RESISTOR_C = (-20, 85), V_ILIM_V = 1.0 as an assumed value). They match plan and ADR-0030 for R_ILIM1 = 16.2 kohm.
- The 373 uF HW-014 figure, the brightness table and tripwire, the ADR-0030 weighted sums, and the 51-file impact count were recomputed and match.
- Port base: gate.c, gate.h and tests/gate/src/main.c (20 ZTEST cases) match the plan's description of the old store (gate_store has five fields and no magic) and of the port-map counts. TC-107 tests use `struct gate_store s = {0}`.
- Requirements text: quoted clauses of HW-010, SYS-001 (540 mA, "limiter does not dim"), SYS-020, SYS-032, SW-005 to SW-010, HW-003, HW-013, HW-014, HW-015 and HW-017 match the annex.
- Environment claims: Zephyr v4.5.0 checkout, native_sim has no watchdog, no zephyr,retained-ram node for esp32c3 (present for c5, c6, p4), hwinfo drivers as described. sw/app/boards has only .gitkeep, there is no Kconfig, and CMakeLists builds only main.c, so the plan's "does not exist yet" statements about the LED loop and modules are true.
- Dependency found: pcb_power_check test ties RING_CURRENT_A = 1.577 to STEP3_MAX_MA, so removing step 3 forces a change there.
- WS2812B-2020-V6 evidence: 12 mA per channel typical, status unverified, matches plan A7.
- Tooling: sw/.clang-tidy exists (cert, bugprone, clang-analyzer). scripts/check_traceability.py runs clean (296 items, 0 errors, 0 warnings).
- Every new requirement in the annex (HW-020, HW-021, SW-011) has a test case or an analysis step, except the clause in T6.

D. NOT CHECKED
- No KiCad ERC or DRC, no generator run (kiutils or kicad-cli), no west twister or firmware build, and no bench test were run. The plan itself lists these as not run.
- The TPS2553 datasheet PDF, EN 62368-1, the USB-IF and Type-C texts are not in the repository. I used the matrix's quotes and did not recompute them.
- I did not compute the SHA-256 values the owner will approve. The plan says annex C is regenerated just before hashing.
- Stock and price of the 16.2 kohm, 0.1 %, 50 ppm/K resistor and of U7 were not checked.
- The effort and sequencing of S1 to S5 were not assessed beyond checking that each deliverable names a test or analysis.

E. NEXT STEP TO REACH GO
1. Fix T1 to T7 (T8 to T10 are optional). One more readiness pass is then needed to confirm the fixes.
2. The owner answers O2, O3 and O4, decides O5, and approves the files by SHA-256 (O1).
3. Only then does any change in sw/, hw/ or mech/ trace to an Approved requirement.
