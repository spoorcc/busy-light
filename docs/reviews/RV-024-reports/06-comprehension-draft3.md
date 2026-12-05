# RV-024 report 06: comprehension goldfish on plan 13 Draft 3

Raw, unedited subagent output (header lines added). Stateless subagent given only the plan path and the comprehension instruction of the skill `egm-review`. Date: 2026-12-04. Subject: `docs/plans/13-no-hardware-current-gate.md` and its annex at commit a2567af. Not independent of the author; no human read the plan.

---

COMPREHENSION REPORT: plan 13 (Draft 3) and annex. No review done.

Files read: `docs/plans/13-no-hardware-current-gate.md`, `docs/plans/13-annex-requirement-drafts.md`, both journal notes (2026-12-03 and 2026-12-04), `sw/app/src/gate.{c,h}`, HW-010, SYS-001, SYS-020 and SW-005 to SW-010 in `docs/requirements/`, ADR-0004, RV-024, plan 07, plan 11 sections 1 to 5 plus step table, and the relevant lines of plan 12, `layout_full.py`, the risk register and the compliance matrix. I did not open ADR-0010, 0016, 0021, 0023 to 0025, the `spike-7-5` power paper, the TUSB321 evidence file, plan 14 or plan 16 beyond grep hits.

I recomputed the brightness table and the U7 ratios only to understand them. I did not audit them.

## A. Explanation in my own words

**Intent.**
- The product is a 36-LED status ring (WS2812-type), an ESP32-C3 with Wi-Fi, and a USB-C 5 V input.
- Today the board has an independent hardware current gate (HW-010):
  - a TPS2553 load switch (U7) with three firmware-selected limit steps;
  - TMUX switches, select AND gates, and a hold-off supervisor (U5);
  - readbacks to the processor.
- Its job is that a firmware fault or a CC misread cannot pull more than 623 mA from a source that advertises only 500 mA.
- The owner decided on 2026-12-03 and 2026-12-04 to drop the hardware backstop and any current sensing.
- Plan 13 turns that into a design:
  - The TUSB321 reports only "default" or "1.5 A or more".
  - Firmware caps LED brightness from that level.
  - The only hardware bound left is a plain soft-start switch with one fixed limit.
  - The records are brought into line: requirements, ADRs, risks, plan 11, tests, user documents.

**Hardware delta** (netlist only, under plan 11's proposed `r58r8` profile).
- Remove 20 parts: the select ANDs, TMUX switches, their supply protection, R_ILIM2 and R_ILIM3, the pull-downs, the EN2/EN3 readbacks, and C24/C25. The stored board goes from 144 to 124 parts.
- Keep:
  - U1 TUSB321 with R_SU1, DZ1 and C26;
  - U2 inverter, R1 (plus R28 from plan 11 change C1), and R23 into GPIO0;
  - the supply-valid chain U5 and U10, with 7 small parts (the owner kept it);
  - U7 with a single R_ILIM1 = 16.2 kohm, 0.1 %, at most 50 ppm/K, giving 1482 to 1684 mA;
  - R22, J1, the TVS and U6.
- Signals to the processor:
  - CC_OK_1A5 (U2 output) goes through R23 to GPIO0.
  - GATE_OK_RB (U5 hold-off AND U7 FAULT_N, through U10) goes to GPIO6.
  - GPIO3, GPIO10, GPIO20 and GPIO21 become unconnected.
  - A test point on CC_OK_1A5 is added.

**Firmware.**
- `power_cap` is a port of `gate.c`, still pure C.
  - Three levels: DEFAULT, HIGH_LOCKED, HIGH.
  - It starts at DEFAULT.
  - It goes up to HIGH_LOCKED after 6 equal "1.5 A" reads, 100 ms apart, counted only while GATE_OK_RB is high.
  - HIGH is reachable only after TC-213 and a documented table change.
  - It returns to DEFAULT within 100 ms of an edge away from "1.5 A" or a fall of GATE_OK_RB.
  - It keeps the 60 s back-off after a brown-out and the lock after 3 resets in 10 min.
  - It keeps a retained store, now with magic-number validity, and feeds the watchdog only from the main loop.
- `led_out` is a single choke point plus a total-current limiter.
  - It estimates the frame current from per-channel currents.
  - If the estimate exceeds the level budget minus the dark current of all LEDs, it scales every channel by the same integer Q8 factor.
  - A frame that fits is sent unchanged.
  - It re-sends the held frame when the cap changes.
  - The first frame after a reset is dark.
  - The LED driver is out of scope, so integration with it is unverifiable for now.
- Zephyr glue, devicetree aliases and Kconfig symbols are described.
- No file exists yet. `main.c` is a stub, there is no Kconfig, and `boards/` is empty.

**Budgets.**
- LED budget = limit minus the non-LED load of 453.6 mA.
- On a default source that is about 46 mA before dark current. This is dim: about 11 % of full for a solid single colour, 0.8 to 3.6 % for solid white.
- The tripwire: if dark current is above about 1.3 mA per LED, the ring shows nothing and the question returns to the owner.

**Accepted cost.**
- The default-source hardware bound rises from 623 mA to the U7 limit (about 1.5 to 1.7 A).
- A firmware fault, a misclassifying IC or a compromised image can overdraw a 500 mA source.
- The owner accepted this on 2026-12-04 with the letter "B", on three conditions:
  - run `regulatory-check` R1 to R3 first;
  - stay on HIGH_LOCKED until TC-213;
  - if R1 says a firmware cap is not enough, go to option F (a two-step gate), not a waiver.

**Scope and process.**
- In scope: the hardware netlist delta, firmware, records, user documents and diagrams.
- Out of scope: the LED driver and animation, housing, antenna, ordering, other plan 11 items, and the 3V3 supply.
- Steps:
  - S0: records and approval.
  - S1: power analysis.
  - S2: firmware, tests first.
  - S3: plan 11 redraft.
  - S4: generator profile, policy and documents.
- Nothing in `sw/`, `hw/` or `mech/` changes before the owner approves plan and annex together by file and SHA-256 (Q10, not asked yet).
- State: Draft 3. Draft 2 got NO-GO in RV-024. Draft 3 has no goldfish review, no second readiness pass, and no GO verdict.

**Annex.**
- A.1 to A.13: draft texts and clause-by-clause fates.
  - SYS-020 is replaced and SYS-001 is amended.
  - HW-010 is Withdrawn and replaced by HW-020 (one limit, bracket [1.47] to [1.70] A) and HW-021 (level plus supply-valid readback).
  - HW-003, HW-013, HW-014 and HW-015 are adjusted.
  - SW-005 to SW-010 are amended in place, and SW-011 (cap table and output function) is new.
- B: TC-111 (host and `native_sim`), TC-219 (bench), and a port map of the 20 gate tests (18 ported, 2 dropped).
- C: a generated impact list (51 code and script files, 35 documents).

## B. Points I could not understand or reconcile

1. **Who decided Q3, Q6, Q7 and Q9?**
   - Header, line 3: "Draft 3 carries the owner's answers of 2026-12-04 to questions 1 to 9".
   - The section 7 table marks Q3, Q6, Q7 and Q9 as "rule", meaning decided by the assistant.
   - The journal rule says to stop and ask on "Approved-text effects". Q3's reading (ii) changes the meaning of A-5 and so SW-006 (Approved).
   - I cannot tell whether these four count as owner decisions when Q10 is asked. Refs: plan lines 3 and 187 to 198; journal rows 3.3, 3.6, 3.7, 3.9 and "rule".

2. **What S0 edits, and when.**
   - Line 5: "No file under sw/, hw/ or mech/ changes before the owner approves". Line 24: "Nothing Approved is edited until the owner approves the annex".
   - S0 (line 142) lists `docs/requirements/{system,hw,sw}.md` among its files and also contains the approval itself.
   - I cannot separate pre-approval drafting (ADR-0030 Proposed, `regulatory-check`) from post-approval edits (HW-010 Withdrawn, SW-005 to SW-010 amended).
   - The S0 gate lists only traceability, Q1 to Q9 and `regulatory-check`. Q10's precondition (line 201) also needs a second readiness pass with GO, and the owner having read Draft 3.

3. **Missing words for the acceptance.**
   - Line 190: "The answer is one letter; Q10 asks for it in words". Line 48: "ADR-0030 will quote the owner's answer".
   - Q10 itself (line 201) only asks for approval by hash. I found no drafted acceptance wording for the owner to sign.

4. **What "R1 finds a firmware cap is not enough" means.**
   - Condition 3 of Q1 (lines 48 and 175) reverts to option F on that finding.
   - R1 is a guidance-only `regulatory-check` question (line 181: "guidance, not legal advice").
   - I cannot tell who judges the outcome, or what happens to Draft 3, the annex and HW-010 if it flips. The plan does not describe the F variant beyond one table row.

5. **`reaction_ms` has no stated use.**
   - Header sketch, line 76: `reaction_ms; /* [100] SW-006 */`.
   - Its predecessor `advert_fall_ms` is only used in `gate.c:186` as the deadline of the budget-reached handshake. Line 68 drops that handshake.
   - The time budget (line 107) sums to about [22] ms with no use of this field.
   - Three time bounds appear: [100] ms (SW-006), [X] ms (SW-009, annex A.11, "from TC-109") and [50] ms (SW-011 criterion 4, A.13). I cannot tell how they relate.

6. **20 ms tick against the 100 ms read period.**
   - Line 106: "[20] ms tick that calls `power_cap_step`". Line 105: "[6] consecutive equal reads, [100] ms apart".
   - `read_period_ms` is declared in `gate.h:30` but never used in `gate.c`. Each `gate_step` call is one read, so the 100 ms came from the caller's call rate.
   - How does `power_cap_step` at 20 ms count one read per 100 ms? The plan calls it a port with "boundary at 5 and 6 reads".
   - I also cannot tell whether `power_cap_on_edge` lowers the cap immediately (as `gate_on_edge` lowered the selects) or only latches until the next tick. The [1] ms latch plus 20 ms tick in the budget suggests the latter.

7. **Which test case verifies SW-006's 100 ms.**
   - Annex A.8: "Verified by TC-106".
   - Plan line 107: "TC-111 checks the chain with a fake clock; TC-109 measures it on the prototype".
   - Annex B: "TC-111 verifies SW-011 only", but its list includes the SW-006 time chain and GPIO0/GPIO6 configured as inputs (SW-009 criterion e).

8. **Which callback reports the dark-current case.**
   - Line 104: "the cap callback reports the dark-current case". Annex A.13 (6) says the same.
   - The only callback in the sketch is `power_cap_ops.cap_changed` (line 89). The detection is inside `led_out`, which has only `led_driver_ops { send }`.
   - I cannot see how `led_out` reaches a callback of `power_cap`.

9. **Where the limiter parameters live.**
   - `i_ch_ua[3]`, `i_dark_ua` and `n_led` are "proposals for S2" (line 104). They are not in `power_cap_config` and not in the Kconfig list.
   - Line 106 claims "one symbol per bracketed value", yet the [20] ms tick and the [50] ms re-send have no symbol either.

10. **HIGH_LOCKED budget basis.**
    - Line 130: "old step-2 minimum 850 mA minus 453.6 mA, no extra margin ... S1 sets it".
    - Why the lower bracket of a removed hardware step is the thermal cap is unclear. The old hardware window was 934.9 to 1091.7 mA (hw.md, HW-010 table).
    - It is also unclear how this sits with the SYS-020 draft statement "advertised current minus a margin of [10] %" (annex A.1). That statement speaks of total current, while SW-011 budgets are LED-only. The conversion (subtract 453.6 mA of non-LED load) appears only in section 4 and A8.

11. **Why the HW-020 bracket tops at 1.70 A.**
    - Owner tolerance is 20 % above 1.5 A, which is 1.8 A (A3, line 26). The proposed bracket is [1.47] to [1.70] A (annex A.4).
    - R_ILIM 15.8 kohm (max 1733 mA) would satisfy 1.8 A but not 1.70 A. Where 1.70 comes from is not stated.
    - Sections 1 and 4 mention both "about 1.5 to 1.7 A" and "about 1.75 A" (1296 + 454 mA, demand before U7 limits it).

12. **Option F is under-specified.**
    - Line 46: "keep the step-3 cell (default limit 623 mA, one raised step)".
    - The hw.md ADR-0023 amendment (line 183) makes step 3 "both switches on". The step-3 switch alone gives 934.9 to 1091.7 mA.
    - The raised limit and resistor value in F are not given, so I cannot assess the claim that F "keeps the 623 mA default-source bound".

13. **Wording in section 1 item 2.**
    - "limited to about 0.8 to 3.6 % of full white once LED dark current is counted".
    - By the section 4 table, 3.6 % is the zero-dark-current case. With dark current counted the range is 0.8 to 2.2 %.

14. **Net count of the select nets.**
    - Line 52 says the 10 nets "vanish or keep only an MCU pin". A10 says GPIO3/GPIO10 "become unconnected".
    - The counts (78 to 68, 80 to 70) treat all 10 as gone.
    - I cannot tell whether SEL_STEP2_GPIO and SEL_STEP3_GPIO survive as one-pin named nets.

15. **GATE_OK_RB still carries "gate" semantics.**
    - Annex line 4 says it is "the supply-valid readback that SW-005 to SW-009 call HOLD_OK_RB".
    - A.11 renames "gate ok" to "supply valid", but the plan also says "IC supply good and settled" (A5) and "hold-off".
    - I cannot tell exactly what U5 supervises (VBUS_IC through the SENSE divider, or VDD_U1) in the new HW-021 text. HW-021 says "IC supply has been valid for the hold-off time".

16. **ADR-0030 is cited as if it exists.**
    - Line 8: "ADR-0030 (S0, Proposed) records...". Section 3 title: "ADR-0030 holds the weighted comparison".
    - `ls docs/decisions/ADR-0030*` finds nothing. The alternatives table in section 3 is the only comparison available to me.
    - The same applies to HW-020, HW-021, SW-011, TC-111 and TC-219: they exist only in the annex.
    - Also missing: `power-budget-no-gate.md`, the `r58r8` code, and all of `power_cap*`/`led_out*`. The plan says most of this.

17. **U7 behaviour when a firmware bug overdraws.**
    - Failure table, line 119: "U7 limit (1475 to 1692 mA), then thermal cycling".
    - It does not say what the 5 V rail, brown-out and reset do while the LEDs hold their last frame (A6). Only RISK-050 is cited (line 152). I could not follow the end state of that scenario.

18. **Annex C scope.**
    - The command in annex C gives 51 files, and S4 "widens the pattern".
    - The text says "the list, not the checker, is the control" (line 204), but also that the list was generated on 2026-12-03 and will be regenerated.
    - I cannot tell which version is meant to be hashed for approval.
