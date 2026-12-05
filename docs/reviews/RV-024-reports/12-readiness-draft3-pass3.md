# RV-024 report 12: third implementation-readiness goldfish on plan 13 Draft 3 (NO-GO)

Raw, unedited subagent output (header lines added; the report is de-indented). Stateless subagent given only the plan and annex paths and the implementation-readiness instruction of the skill `egm-review` (GO or NO-GO; the instruction also asked it to split an answer of NO-GO into owner blockers and text defects). Date: 2026-12-05. Subject: `docs/plans/13-no-hardware-current-gate.md` and `docs/plans/13-annex-requirement-drafts.md` at commit `de82f49`. The subagent stopped once on a rate limit after reading the two documents and was resumed with the same task; it kept its own transcript and received no information from the author. Not independent of the author's model family, and no human has read it. The assistant recomputed the two SHA-256 values below (they match the files at `de82f49`).

---

# Readiness review, plan 13 (third pass): NO-GO

**Texts read:** `docs/plans/13-no-hardware-current-gate.md` (258 lines) and `docs/plans/13-annex-requirement-drafts.md` (237 lines).
- Working tree clean at HEAD `de82f49`, so what I read is committed.
- SHA-256 of the plan: `9cc559c3e280cde28cc3d9a78a2d2b35d0536038e0d2906acdae14f433c5f1b1`.
- SHA-256 of the annex: `a25bed404dccd3a675bbca3a90a4360a9e7e161fe038c7cbe6d334b12038c507`.
- No file was edited. I also read the process README, EGM, verification-strategy, coding-sw, the requirement templates and requirement texts, RV-024 and its addendum, ADR-0030, ADR-0004, the compliance matrix R1 to R6 section and the three journals. For code and data I read `gate.c`, `gate.h`, the gate tests, `ilim_steps.py`, `bulk_cap_bounds.py`, `pcb_power_check.py`, `pcb_full.py`, `layout_full.py`, `ci_sw.sh`, `ci_hw.sh`, `pyproject.toml` and the Zephyr v4.5.0 tree.

**Verdict: NO-GO.** The plan cannot be implemented "exactly, without asking questions" for two reasons:
- Nothing is approved. CLAUDE.md rule 1 forbids any change under `sw/`, `hw/` or `mech/` until the owner approves.
- The text still has defects that make several deliverables ambiguous, untestable, or in conflict with the repository.

## What I verified and found correct
- **Part and net counts.** Parsed `tests/data/full-r58.net`: 144 parts, 91 nets, 13 `unconnected-` nets, and all 20 named refs exist. After removal: 124 parts, 85 nets, 17 `unconnected-` nets. Six nets vanish and four become single-pin nets (U9 pins 6, 16, 30, 31), which makes the 10 named nets. Named nets go from 78 to 68.
- **Generator and tools.** `pcb_full.LAYOUT_RULES` has 16 entries plus 6 `INPUT_PATH_RULES`, which is 22. Eight of them name removed parts, which leaves 14. The annex C command returns 51 files.
- **Records.** `check_traceability.py` gives 296 items, 0 errors, 0 warnings. `check_docs_style.py` is clean. HW-020, HW-021, SW-011, TC-111, TC-219, RISK-057 to RISK-059 are unused in the requirement files, test-case files and risk register. ADR-0030 exists as Proposed. Requirement statuses match the plan header. Plan 11 Draft 4 counts (155, 80, 140, 31) match the plan 13 arithmetic.
- **Firmware base.** `gate.c` compiles clean with `gcc -std=c11 -Wall -Wextra -Werror`. The gate suite has 20 cases, and the port-map arithmetic 9 + 9 + 2 = 20 holds as arithmetic.
- **U7 and power numbers.**
  - I recomputed the U7 table with `ilim_steps.limits` and `tol_eff`, T = -40 to 105 degC.
  - 16.2 kohm, 0.1 %, 50 ppm/K gives 1481 to 1684 mA; with 0.15 % drift, 1478 to 1687 mA; 1 % with 100 ppm/K, 1461 to 1705 mA.
  - The RT class gives 1466 to 1700 mA; the plan says 1701, which is rounding.
  - 0.35 uA of leakage moves the maximum by 8.9 mA.
  - The unchanged `bulk_cap_bounds.py` gives 372.6 uF at 16.2 kohm and 104 uF at 47 kohm.
  - 453.6 mA matches the power paper.
- **Brightness table.** I reproduced the whole brightness table, the `scale_q8` and channel maxima, and the tripwires at 1.008, 1.054, 1.196 and 1.289 mA per LED. The ADR-0030 weighted sums (80, 83, 68, 69, 92, 66, 84) are correct.
- **Zephyr facts.** `hwinfo_esp32.c` maps POR, software, watchdog and brown-out. `gpio_emul` has `pin_get_config` under `CONFIG_GPIO_GET_CONFIG`. `native_sim.dts` has a counter and no watchdog.

**Not run, and I cannot attest:**
- KiCad, the generator and `kiutils`. `pcbnew` is not installed.
- `west twister`, because `ply` and `pyelftools` are missing.
- Any bench test.
- EN 62368-1, USB Type-C and USB-IF texts.
- The pcb power-check result on the stored board.

---

## (a) Owner blockers (editing cannot clear them)

**OB-1 Blocker. Nothing is approved and Q10 is not asked.**
- Quote: "**Not approved.**" and "question 10 (approval) is not asked yet".
- Q10's own gate (section 7, Q10) needs: a GO readiness pass, an R1/R2 note, and the owner having read Draft 3. None of these exists.
- Recommendation: after the text defects are fixed, the owner reads Draft 3, answers Q10 by file and SHA-256 naming a commit, and writes `docs/journal/<date>-owner-approval-plan-13.md`.

**OB-2 Blocker. R1 and R2 (EN 62368-1, USB sources) cannot be answered from a read text.**
- Quote: "R1 and R2 are outcome (c) of section 7 (EN 62368-1 and the USB Type-C text were not read), so the plan does not go to approval until the owner writes the dated note".
- Recommendation: the owner names a competent person or laboratory, or accepts without an answer in a dated note in their own words. The assistant must not treat (c) as (a).

**OB-3 Blocker. Type-C sink-adjust time against the 100 ms reaction.**
- Quote (matrix F16): "from memory the Type-C specification gives a sink about 60 ms (`tSinkAdj`)".
- The IC debounce of 133 ms typical comes before the edge appears, and the plan's A-5 reading (ii) is "the assistant's reading, not a tolerance that the owner stated".
- Recommendation: the owner supplies the Type-C text or a source and says whether 100 ms stays, and confirms reading (ii) (also part of Q10).

**OB-4 Blocker. U7 at the HW-020 maximum is outside its recommended row on paper.**
- Quote (matrix F17): "The worst case is above the 105 degC row."
- Junction temperature is about 81 to 108 degC at 1.72 A. The plan does not say what HW-020 does about it.
- Recommendation: the owner accepts the paper figures until TC-219, or returns to option F (answer 3.1, condition 3). Matrix open question 3.

**OB-5 Major. TPS2553 evidence hash.**
- Quote (F18): "the SHA-256 differs".
- Recommendation: the owner re-hashes `tps2553.yaml` or keeps the old hash with a note.

**OB-6 Major. Owner confirmations that only the owner can give.**
- Quote: "confirm or change the four answers taken under your rule (3, 6, 7 and 9), the term Superseded for HW-010, and the reading (ii)".
- The owner must also sign the acceptance wording and the ADR-0004 item 4 waiver, and set ADR-0030 `Accepted`. The only answer on record for the HW-010 withdrawal is "B", one letter.
- Recommendation: record these in the approval note.

**OB-7 Major. S4 depends on an unapproved plan 11 and on tools that are unavailable.**
- Quote: "`grep r58r8` finds no code today" and plan 11 is Draft 4, "not yet re-checked by a goldfish".
- S4 needs KiCad in Docker, and plan 17 is not drafted.
- Recommendation: the owner approves or reshapes plan 11 S0 and S1 and orders plans 13, 17 and 11 S6 before S4 is scheduled. S1 to S3 can start after OB-1.

**OB-8 Major. 16.2 kohm, 0.1 %, at most 50 ppm/K part: no MPN, no stock.**
- Quote: "No MPN, shop number or stock exists for a 16.2 kohm AT part".
- The session proxy refuses `lcsc.com`.
- Recommendation: the owner or a network-enabled session checks stock and class before S4. If the part is unavailable, the bracket decision (Q12) is revisited.

**OB-9 Major. Evidence that only a bench, a read of a text, or the owner can supply, and that the plan relies on.**
- Quote: "the LED dark current of a lit ring and the channel maximum (the datasheet gives neither; bench only, TC-219)" and "retention of the RTC store ... SW-007 'not verified'".
- Also open: the USB-IF inrush text (HW-014 (4)) and the ADR-0007 stage 2 and 3 (CRA R4).
- Recommendation: state which of these must exist before S2 starts and which before the first unit leaves the owner's control. The dark-current tripwire already "returns to the owner".

**OB-10 Minor. Behaviours that the owner approves only by approving the annex.**
- A wobble above DEFAULT counts as an SW-007 event.
- HIGH_LOCKED is a placeholder of 850 mA minus 453.6 mA.
- Unused pins get pull-downs.
- Recommendation: list them in Q10 explicitly.

---

## (b) Text defects (editing can fix them)

**TD-1 Major. Retained-flag rule contradicts the port and the annex.**
- Quote (plan section 4): "`power_cap_boot` clears it after it has used it (a reset with the flag set and a cause that counts is one event); `power_cap_step` clears it when the inputs are valid again".
- `gate.c` lines 77 and 78 say `counted = (...) && gate_ok_first_read && !ctx->store.gate_flag`, so a set flag means not counted. The Ported test `test_tc107_d_flag_not_counted_and_cleared` asserts count 0, and annex A.9 says "with the retained flag set, is not counted".
- "Inputs are valid" is also overloaded: `inputs_valid` means GPIOs configured, while `gate.c` lines 208 to 212 clear the flag when GATE_OK_RB is high.
- Recommendation: replace the parenthesis with "is not counted; only the pending `shed_seq - shed_counted` counts". Name `supply_ok` as the clear condition.

**TD-2 Major. The port map overstates "Ported".**
- Quote: "`test_tc107_a_backoff_blocks_raise`, `_b_three_resets_lock` ... `_h_elapsed_time_survives_clock_restart` ... | Ported (8)".
- These three assert on `fk.sel2`, a select output that no longer exists (tests main.c lines 253, 258, 272, 334 and 339).
- All tests also build inputs with `en2_rb` and `en3_rb` from `g.sel2` and `g.sel3`.
- Recommendation: reclassify at least these three as Changed, and recount the "9 Ported, 9 Changed, 2 Dropped" claim in the plan header, section 6 and annex B. Say what each asserts instead (budget getter or level).

**TD-3 Major. The `led_driver` seam contradicts itself, so the choke-point check is unspecified.**
- Quote: "`struct led_driver_ops` ... declared in led_driver.h, which only led_out.c includes", yet `led_out_init(..., const struct led_driver_ops *drv, ...)` is called by the glue, and tests "use a recording stub".
- Callers need the complete type, which would fail the check "fails if another source file includes it or names the symbol".
- `led_driver.h` is not in the S2 file list.
- The scan scope (tests included or not) and the real driver's definition are not stated.
- Recommendation: choose one mechanism. Either a link-time symbol with the stub in the test build, or an ops struct in `led_out.h`. Then define what the script scans, add `led_driver.h` to the file list, and align SW-011 (12) and the failing trees of the check's test.

**TD-4 Major. S1 and HW-020 depend on a model that annex C deletes.**
- Quote (HW-020 (1)): "(`ilim_steps.limits`, `tol_eff`)". Annex C: "Gate-only models ... deleted at plan 11 S6 ...: `ilim_steps.py` with `test_ilim_steps.py`".
- Existing `hw/sim/scripts` import it via `sys.path.insert`.
- Recommendation: either keep `ilim_steps.py` as a shared model, or have `power_budget.py` carry its own copy with a test that reproduces the table above.

**TD-5 Major. No replacement text for SW-007 and SW-009 (and only prose for SYS-001).**
- A.7, A.8, A.10 and A.12 give "Statement (Draft)". A.9 and A.11 give only fate tables, with no statement and no acceptance criteria.
- The owner would approve fate tables, and S0b says amendments are "written" afterwards.
- A.9 also says the indication "if the ring cannot show it, by a non-LED indication (hand-off item 1)". TC-107 (b) still says "the LED state shows it" and the delta does not change it.
- Recommendation: add full Draft statements and criteria for SW-007 and SW-009 and the final SYS-001 text. Either define a testable indication or drop the LED indication from SW-007 until hand-off item 1 is decided.

**TD-6 Major. SW-008 has no design and no procedure.**
- Quote (A.10): "Verified by TC-108 (wording changed)". Elsewhere: "TC-108 ... (procedure still TBD)".
- `power_cap_config` has no field for the "[once] per [500] ms" or "[5] s" rules.
- SW-008 is Safety/Must and Draft.
- Recommendation: either state that SW-005's six-read rule satisfies SW-008 and name the TC-105 case that shows it, or write TC-108 and add the fields.

**TD-7 Major. S2 app wiring is unverified and under-specified.**
- `ci_sw.sh` runs `west build -b native_sim sw/app`. The glue uses a watchdog and `hwinfo`, but native_sim has no watchdog node. The plan itself says: "`native_sim` of the pinned Zephyr has a GPIO emulator and a counter but no watchdog node".
- It does not say how the glue builds there. A `zephyr,counter-watchdog` binding exists in the tree but is not planned.
- `esp32c3_devkitm.overlay` and the watchdog and `hwinfo` symbols in `prj.conf` have no CI build. The 2026-11-18 target build was manual.
- `power_cap_zephyr.h` has no signature sketch, and the fakes' seam is unspecified.
- Recommendation: specify the guard or fake watchdog for the host build. Add a target-build step or row, and give the glue header and test seam.

**TD-8 Major. The CI checks have undefined inputs, and the mutation check has no mechanism.**
- Quote: "`prj.conf` and Kconfig defaults equal the owner-approved budget table of the S1 report".
- The table's format, location and approval marker are not given, so the check's test trees cannot be written.
- "Named mutants ... all killed" has no script or procedure. The precedent in `sw-gate-unit-tests.md` was manual.
- Recommendation: define a machine-readable approved-budgets file and its schema, the CLI of both scripts, and a mutation procedure or script.

**TD-9 Major. HW-020 temperature and rating terms are undefined, and there is no thermal analysis.**
- Quote: "over the temperature range of [-40] to [105] degC" and "every part at or below its rating".
- It is not stated whether this is ambient, junction or resistor temperature. For U7, F17 says the recommended row is exceeded by design at the maximum.
- Neither the F17 arithmetic nor a stored thermal script is in S1, although `verification-strategy.md` asks for analytical thermal calcs stored in `hw/sim`.
- Recommendation: define the temperature quantity. Define "rating" as absolute maximum or recommended, and state U7's allowed excursion. Add a thermal script and test to S1.

**TD-10 Major. Interrupt semantics are ambiguous per edge type.**
- Quote: "it sets the retained flag, and when `above_default` is set it also increments the retained `shed_seq`".
- It does not say whether a CC edge sets `supply_flag` (which would exempt a following brown-out reset) or increments `shed_seq`. The rules count only GATE_OK_RB falls as events.
- Recommendation: state per `power_edge` value which of `supply_flag`, `shed_seq` and counters it touches, and add host cases.

**TD-11 Major. S1 power check: the criterion does not match the named tool, and it may break a frozen-board guard.**
- Quote: "pass: every track and the connector at or below its rating at [1.72] A".
- `pcb_power_check.py` computes IR drop against 50 mV. It has `CASES` for VBUS and VBUS_IC at 1.5 A ("1.5 A step limit, HW-010") that the plan does not name.
- `test_pcb_power_check.py` line 81 asserts `RING_CURRENT_A * 1000 == ilim_steps.STEP3_MAX_MA`.
- `ci_hw.sh` runs the script on the stored board while the plan says stored-board guards stay on `r58`. I could not run it here.
- Recommendation: name all affected cases and tests. Define the ampacity check (IPC-2221 table, plan 14) or change the criterion. Say how the frozen `r58` run is protected.

**TD-12 Minor. SW-005 (1) [700] ms and the new read rule.**
- Quote (A.7): "(1) selected within [700] ms ... Kept | derived sum 612 ms; S1 recomputes".
- Counted reads are at least [100] ms apart and the loop bound is [50] ms, so the worst case reaches about 5 x 149 + 49, roughly 795 ms. TC-105 (f) of the proposed outline ("within 700 ms ... 5 ms jitter") is silent in the delta.
- Recommendation: give the worst-case formula, and change the bracket or the criterion's wording.

**TD-13 Minor. A.6 fate rows are incomplete or wrong.**
- The HW-014 row does not cover its criteria (2) "step 1 limit" and (3) "step 3".
- The HW-015 row cites "'step' limits", but HW-015 contains no such wording.
- HW-017 criteria "[10] mohm at 1.5 A" and "[100] mV at 1.5 A" have no row.
- Recommendation: one row for each of these.

**TD-14 Minor. Section 6 tests (c) and (d) lack the reference-frame qualifier.**
- Quote: "(c) a frame whose estimate fits is sent unchanged; (d) a second pass over a sent frame changes nothing".
- With a reference set, SW-011 (3) says these do not hold.
- Recommendation: add "no reference set".

**TD-15 Minor. Stale and inconsistent wording.**
- Status says "Draft 3", but Q12 says "Draft 4 writes W in the text (owner answer)".
- The header fragment "effect of the limiter, Q11, SYS-020, HW-003 and HW-013 (Approved)" is garbled.
- Section 4: "(S0a checks the stock before the owner fixes the value)" is stale, because the owner fixed 16.2 kohm in answer 3.4.
- Section 4: "HW-020 states 0.1 % and at most 50 ppm/K and names no drift class". The annex statement does not state them (rationale only), and criterion (1) names "AT or MCT, 0.15 % drift".
- The ADR-0004 item 4 quote omits "or a connector rating".
- Recommendation: correct each.

**TD-16 Minor. Requirement form.**
- HW-020 has two "shall" sentences (limit and reverse block). SW-011 also has two.
- SW-011 has no `Regulatory` field, which `docs/templates/requirement.md` requires.
- Recommendation: split or justify, and add the field.

**TD-17 Minor. Deliverables without a verification step.**
- HW-020 (7) "added voltage drop and cost ... within SYS-021" has no S1 activity or TC-219 row.
- CHANGELOG is listed only for S0; S1, S2 and S4 omit it (CLAUDE.md rule 13).
- `pip install ply pyelftools` in S2 is redundant with `west packages pip --install` already in `ci_sw.sh`.
- The exhaustive 16.7 M-frame and 10 M-frame random cases under sanitizers have no stated twister `timeout`.
- Recommendation: add each to the S1 or S2 rows.

**TD-18 Minor. Unspecified details.**
- `power_cap_ctx` is "fields of struct gate_ctx, minus ... plus", not an exact struct.
- The fate of `unknown_count` is not stated. After the EN readbacks go it cannot increment, yet the Changed test `_g` asserts it.
- Not stated: window handling when several shed events are counted at once; an invalid store with GATE_OK_RB low or a non-counting cause; when `cap_changed` fires.
- `power_cap_init` returns bool, against the "-errno/int convention" in coding-sw.
- Recommendation: state each.

---

## Summary
- Counts: 4 owner Blockers (OB-1 to OB-4), 5 Major and 1 Minor owner items; 10 Major and 8 Minor text defects.
- The records, counts, part lists, nets, U7 bracket arithmetic, brightness table and ID allocation are consistent with the repository.
- Fixing TD-1 to TD-11 and the Minors would clear the editable defects. Only the owner can clear OB-1 to OB-4. The plan header must still say "no GO verdict" until a pass returns GO on the corrected text and the owner approves.
