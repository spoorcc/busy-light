# ADR-0030: No hardware current gate: one fixed input limit, brightness capped in firmware from the CC level

- **Status:** Accepted (owner, Ben Spoor, 2026-12-05, "Approve all, commit and push and prepare to clear", scope "Also run S0b now", `docs/journal/2026-12-05-owner-approval-plan-13.md`; recorded by the assistant). The owner chose option B on three conditions on 2026-12-04 (journal `docs/journal/2026-12-04-owner-decisions-open-decision-walkthrough.md`, answer 3.1). Accepting this ADR is the owner's waiver of the trigger of ADR-0004 item 4 (see "Owner waiver") under the regulatory outcome (c) that the owner chose on 2026-12-05 (no text of EN 62368-1 or the USB Type-C specification read; the product is not called compliant; HIGH stays locked until TC-213; the owner returns to option F if R1 or R2 shows that a firmware cap is not enough). Accepted without a readiness verdict GO (RV-024 passes 8 and 9 stay NO-GO). The evidence is still open: bench LED current and the U7 figures at 1.72 A (TC-219), part stock, the Type-C sink-adjust time, the TPS2553 hash and the USB-IF inrush text (journal, section "What the approval does not do"). This status line changed after the SHA-256 of the journal was taken; the text below it is the approved text. Nothing in `hw/`, `sw/` or `mech/` changes before S1 (power analysis, the owner approves the budget table), S2 (firmware) and S4 (schematic with plan 11 S2).
- **Date:** 2026-12-04
- **Deciders / reviewers:** Ben Spoor (owner); written by the assistant; no goldfish review of this text yet (plan 13 readiness pass 2 covers it)
- **Related:** SYS-001, SYS-020, SYS-032, HW-003, HW-010, HW-013, HW-014, HW-015, SW-005 to SW-010, RISK-002, RISK-003, RISK-025, RISK-029, RISK-042, RISK-044, RISK-047 to RISK-050, RISK-055, ADR-0004, ADR-0007, ADR-0010, ADR-0016, ADR-0018, ADR-0021, ADR-0023, ADR-0024, ADR-0025; plan 13 (`docs/plans/13-no-hardware-current-gate.md`) and its annex (the annex holds the Draft texts of the new requirements, which are not yet in `docs/requirements/`)

## Context and problem
The board has a hardware current gate (HW-010): a TPS2553 (U7) with three firmware-selected limit steps, TMUX1101 switches, select AND gates, a hold-off supervisor, readbacks, and firmware that raises a step after a stable CC reading. It exists so that a source that advertises 500 mA stays protected when the firmware fails (RISK-003, ADR-0010, ADR-0016). Its hardware bound on a default source is at most 623 mA.

The gate is also the main source of open work: plan 11 revision 8 churn and the plan 12 findings F5 (GPIO readbacks) and F8 (paired pull-downs). The owner decided on 2026-12-03 and 2026-12-04 (O-0, A-2, A-4): **no hardware backstop and no current measurement**; the TUSB321 reports the advertised level, and firmware caps the maximum LED brightness from it.

What the decision costs (numbers from plan 13 sections 3 and 4, not re-derived here):
- The only hardware bound on a default source moves from at most 623 mA to the fixed limit of U7, about 1.48 to 1.69 A (design range 1478 to 1687 mA; HW-020 maximum [1.72] A, 3.44 times 500 mA).
- A firmware fault, a misclassifying CC IC (RISK-042) or a compromised image can draw that limit for as long as the source supplies it. Compliance-matrix F10 and ADR-0004 item 4 name exactly this case.
- On a default source the LED budget is about 46 mA before dark current, so a solid full-white frame is 3.6 % of full white at best (plan 13 "Brightness consequence").

Not known yet: whether a firmware-only cap is acceptable for the overcurrent and heating hazard (EN 62368-1), what a USB source tolerates in overdraw (USB-IF text), and the LED dark current while lit (the WS2812B-2020-V6 row covers only an unlit string, plan 13 A7). The TPS2553 datasheet was read on 2026-12-04 in a copy whose SHA-256 differs from `hw/evidence/parts/tps2553.yaml` (compliance matrix F18): it says nothing about an open ILIM pin or ILIM shorted to GND; the reverse-voltage comparator trips at 95 to 190 mV and turns the switch off after 3 to 7 ms; IREV is at most 1 uA at VOUT 6.5 V and VIN 0 V (unverified until the owner decides on the hash). The EN 62368-1, USB-IF and Type-C texts have not been read for this ADR (plan 13 section 7, outcome (c)).

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Independent hardware bound on source current when the firmware is faulty | 5 | SYS-020, HW-010, RISK-003 |
| Usable LED brightness on a source that advertises 1.5 A | 5 | SYS-001, SYS-032, SYS-020 |
| Parts count, cost and board area | 4 | SYS-021, SYS-022, SYS-028, HW-008 |
| Verification effort: fault cases to inject and bench steps that have never run | 4 | `docs/process/verification-strategy.md`, HW-009 |
| Latent single-fault surface of the input path | 3 | RISK-044, RISK-047 to RISK-050, RISK-055, plan 12 F5 and F8 |
| The CC reading can be tested as valid or invalid | 3 | HW-010 rationale, RISK-044, RISK-049 |
| Change effort against plans 11 and 12 | 2 | plan 11, plan 12 |

**Constraint, not scored:** owner direction O-0, A-2, A-4 (no hardware backstop, no current measurement, cap from the reported level). Options A, C, E and F conflict with part of it. They are scored anyway so that the owner sees what the constraint costs.

**Must (not scored):** SYS-020 (Approved) says the limit follows the advertised value up to 1.5 A. An option that never raises the limit fails SYS-020 and A-4.

## Alternatives considered
All part counts are from plan 13 section 3 on the stored board of 144 parts.

### A. Keep the gate (HW-010 as Approved; do nothing)
Strongest case: the only option with an independent 623 mA bound that also covers a short on the LED supply and a misread-free raise; the text is Approved, reviewed over several rounds (RV-006, RV-008, RV-010, RV-017) and the netlist exists. Against: 144 parts, three bench-only steps (TC-210 never run), F5 and F8 findings, and the owner decided against it.

### B. One fixed-limit soft-start switch (U7, R_ILIM1 = 16.2 kohm, 0.1 %), firmware cap from the TUSB321 level, supply-valid chain (U5, U10) kept as validity qualifier (chosen direction)
-20 parts (U3, U4, U14, U15, DZ14, DZ15, R_SU14, R_SU15, R_ILIM2, R_ILIM3, R2, R3, R18, R19, R4, R5, R14, R15, C24, C25). Strongest case: matches the owner's words, removes the select, TMUX and readback cells that cause F5, F8 and most of plan 11's open items, and keeps the part of the chain that makes the CC reading testable.

### B'. As B, also remove U5 and U10
-28 or -29 parts. Strongest case: closest to "TUSB321 only". Against: an unpowered or dead IC reads "1.5 A or more", and "unreadable gives default" cannot be tested; RISK-044, RISK-047 and RISK-049 lose their handle. The owner kept the chain (answer 3.2).

### C. B plus firmware current measurement (shunt, amplifier, ADC)
Strongest case: a closed loop catches a limiter-model error. Against: new analogue parts, calibration and noise in Wi-Fi bursts; the owner declined measurement (A-4).

### D. Fixed hardware limit near 500 mA, never raised
About -20 parts. Strongest case: simplest, fully independent of firmware, smallest hazard. Against: fails SYS-020 and A-4; a 1.5 A source gives no extra light. **This is the strongest simple alternative and the weighted sum below ranks it first.** It is rejected on the must, not on the score. The owner can still choose it by amending SYS-020 and NEED-003; nobody asked for that.

### E. Hardware-only two-level limit from OUT1 (one TMUX raise cell, no firmware)
One cell is 6 parts (U14, R_ILIM2, R_SU14, DZ14, C24, R2). Strongest case: independent of firmware. Against: OUT1 is undefined before the debounce (133 ms typical, no maximum), a dead IC raises the limit, a validity qualifier is still needed, and the owner said no hardware backstop.

### F. Two-step gate: drop the step-2 cell, keep the step-3 cell and the validity chain
-10 parts (U3, U14, DZ14, R_SU14, R_ILIM2, R2, R4, R18, R14, C24). Default bound stays at 623 mA; one raised step (934.9 to 1091.7 mA by ADR-0023) is below the 1350 mA budget of a 1.5 A source and needs its own resistor value. Strongest case: keeps the independent bound on a default source and most of HW-010's fault table for half the removal. Against: about 20 gate parts and most of plan 11's gate churn stay; owner decided against a hardware backstop. **F is the way back** if the regulatory check fails (owner condition 3).

## Comparison
Scores 0 to 5 (5 best) are the assistant's judgment from plan 13, not measurements. Weighted sum = score x weight, maximum 130.

| Criterion (weight) | A | B | B' | C | D | E | F |
|--------------------|---|---|----|---|---|---|---|
| Independent bound (5) | 5 | 1 | 1 | 2 | 5 | 2 | 4 |
| Brightness on 1.5 A source (5) | 4 | 4 | 4 | 4 | 1 | 4 | 3 |
| Parts, cost, area (4) | 1 | 4 | 5 | 2 | 4 | 3 | 3 |
| Verification effort (4) | 2 | 3 | 2 | 2 | 4 | 2 | 3 |
| Latent single faults (3) | 1 | 4 | 2 | 3 | 5 | 2 | 3 |
| CC reading testable (3) | 4 | 4 | 1 | 4 | 3 | 2 | 4 |
| Change effort (2) | 4 | 3 | 3 | 1 | 3 | 2 | 2 |
| **Weighted sum** | **80** | **83** | **68** | **69** | **92** (fails must) | **66** | **84** |

**Reading the table honestly:** A, B and F (80, 83, 84) are inside the error of the scores; the table does not separate them (the same was true in ADR-0018). B beats B', C and E clearly. D leads only because it drops the brightness requirement. The decision between A, B and F is the owner's direction plus the waiver below, not the score. What B buys is fewer parts, fewer latent faults and a smaller test burden (criteria 3 to 5); what it gives up is criterion 1, completely.

## Decision
**Recommended: B.** The owner chose B on 2026-12-04 (answer 3.1) on these three conditions, which stay part of this decision:
1. `regulatory-check` runs R1 to R3 (plan 13 section 7) before plan 13 is approved.
2. Brightness stays HIGH_LOCKED until TC-213 passes.
3. If R1 finds that a firmware cap is not enough, the way back is option F, not a waiver.

Content of B (plan 13 section 4 holds the detail; this ADR does not repeat it):
- One U7 limit resistor R_ILIM1 = 16.2 kohm, 0.1 %, at most 50 ppm/K, bracket [1.45] to [1.72] A (HW-020; owner answer Q12, option W, 2026-12-04); measured after reflow on every board.
- CC_OK_1A5 stays on GPIO0, GATE_OK_RB stays on GPIO6; the supply-valid chain (U5, U10 and their seven small parts) stays.
- Firmware `power_cap` (levels DEFAULT, HIGH_LOCKED, HIGH) and a content-aware total-current limiter in `led_out` (owner answer 3.5); the limit follows the 100 ms reaction of SW-006 from the edge at the pin.
- No current measurement in the product. A bench inline USB meter is development equipment.

### Owner waiver (draft wording for the owner to sign or change)
The wording is plan 13 section 7 (answer 1), repeated here so the ADR carries it: "On a source that advertises 500 mA the only hardware limit on the input current is the fixed limit of U7, at most 1.72 A (3.44 times the advertised value). A firmware fault, a misclassifying CC IC or a compromised firmware image can draw that current for as long as the source supplies it. I accept this, and I waive the trigger of ADR-0004 item 4 and finding F10 of the compliance matrix. Conditions: the regulatory check R1 to R3 has run and its outcome is (a), or I have decided after outcome (c) in a dated note; HIGH stays locked until TC-213; if R1 or R2 finds that a firmware cap is not enough, I return to option F."

### Partial supersession (lists drafted from the Decision sections of each ADR as read on 2026-12-04; the owner confirms each line; no ADR is marked wholly superseded and no Accepted ADR is edited except a status-line pointer on acceptance)
**ADR-0010 (USB input current limit).**
- Survives: item 3 auto-retry instead of latch-off (the TPS2553 auto-retry version stays) and the FAULT output to a processor input (through GATE_OK_RB on GPIO6); item 4 back-feed accepted (the TPS2553 datasheet figure is IREV at most 1 uA at VOUT 6.5 V and VIN 0 V, unverified, matrix F18); item 5 TPS25200 kept open as an alternative; item 6 no second footprint; the rule that the firmware raises the cap only after a stable CC reading and lowers it first on any change or error (now the budget of `power_cap`).
- Superseded: item 1 (EN and gate pull-downs, R1 = 46.4 kohm start limit of 506 to 623 mA) and item 2 (steps near 500, 900 and the top value); the open points on step count and hung firmware.

**ADR-0016 (independent hardware gate for the high step), decision B and Amendment 2.**
- Survives: item 2 (firmware reads the IC output on a GPIO, not the CC voltage with the ADC); item 3 (the CC IC part checks, TUSB321 chosen); item 4 intent (an unreadable or undefined IC output means DEFAULT) **now enforced by firmware and the validity chain, not by an AND gate; the unpowered-IC case reads "1.5 A or more" and is covered by U5 and U10 only, RISK-049.**
- Superseded: item 1 (the IC output ANDed with a firmware select) and item 5 (hung firmware cannot raise a step: with no select there is no step to hold); Amendment 2 items 1 to 6 (TMUX1101 switches and DEV-001, the three ILIM resistors and steps, the hold-off capacitor set which ADR-0025 already replaced, the 3V3-off window, bench TC-210 points (a) and (b), the branch on the bench result).

**ADR-0023 (gate simplification for one-sided placement).**
- Survives: the package decisions (zeners to SOD-323, logic to SC-70, eleven resistors to 0402, R13 removed, spare capacitors to 0805) for the parts that remain; the owner's earlier "Superseded in part" line on item 5 stays.
- Superseded: "step 3 = both switches on" with R_ILIM3 = 56.2 kohm; the exclusive-step windows; "a limiter fault closes the gate" (already withdrawn by ADR-0024 decision 2).

**ADR-0024 (gate rework after RV-017).**
- Survives: decision 1A (U10 AND gate on the hold-off and FAULT_N, GATE_OK_RB, TP7); decision 2A (R23 10 kohm in front of GPIO0); decision 3A (CC protection TVS3, TVS4, R24, R25). Parts U10, R6, R8, R23, R24, R25, TVS3, TVS4 stay.
- Superseded: the use of the AND gate outputs as step selects (the select AND cells U3 and U4 go).

**Named but not superseded:** ADR-0004 (item 4 waived by this ADR; item 3, the firmware limiter, **grows** into the content-aware limiter and stays "the last step before the driver"; item 5, the frozen ring, stays accepted); ADR-0018 (GPIO1 and GPIO4 stay reserved; the GPIO20 and GPIO21 readbacks go); ADR-0021 (surge decision S1 stays; TC-217 stays open); ADR-0025 (U5 TPS3808 with R26, R27, C1 68 nF, R6, C33, C34 stays as the validity qualifier).

## Consequences
- Positive: -20 parts and the cells behind F5 and F8; the gate fault-injection table and TC-210 steps that never ran disappear; one limit value to verify (HW-020) instead of three; plan 11 can shrink.
- **Negative / trade-offs accepted:**
  - No independent bound below U7's limit: with the firmware wrong, a 500 mA source can be asked for up to about 1.7 A until the source or U7's thermal cycling stops it.
  - **Firmware, including the update path, becomes the only current limiter.** ADR-0007 stage 1 (signed images) is the only stage binding today; `applicability.md` wants more before a unit leaves the owner's control (plan 13 R4).
  - The default-source ring is dim: about 10.7 % of full for a solid single colour with no dark current, 2.4 % with 1 mA dark current per LED; unusable above about 1.0 mA per LED (plan 13 tripwire).
  - The limiter estimate is a model, not a measurement; its error has no independent check.
  - The level display (SYS-032) dims lit LEDs as the arc grows on a default source: the owner chose the per-frame limiter in level mode (Q11, option B, 2026-12-04) against the assistant's recommendation of a fixed scale.
  - Approved texts change: HW-010 withdrawn, SYS-001, SYS-020, SW-005 to SW-010 amended (annex), only on the owner's approval.
- New or changed risks (owner accepts residual risk; assistant does not): RISK-003 and RISK-042 residual texts, RISK-050, plus new RISK-057 to RISK-059 proposed in plan 13. No residual-risk text is changed by this ADR.

## Verification and revisit
- Verified by (all Draft, none run): TC-111 (host cases of `power_cap` and `led_out`), TC-219 (bench: limit bracket, U7 fault, short, dark current, cold start), TC-213 (thermal at HIGH_LOCKED before any unattended use on a raised source), TC-106 and TC-109 (reaction time and longest loop pass), HW-020 criteria 1 to 6.
- Evidence missing today: no KiCad, Docker daemon or twister in the planning environment; EN 62368-1 and the USB-IF texts are not in the repository; the TPS2553 datasheet copy that was read (2026-12-04) has a different SHA-256 from the evidence file and is silent on an open or shorted ILIM pin (matrix F18).
- **Revisit (return to the owner) if:** the regulatory check ends as (b) or (c) of plan 13 section 7 (go to F); S1 puts the U7 limit outside the bracket in force; the LED dark current while lit is above about 1.0 mA per LED; TC-109 shows a loop pass above [50] ms; a bench reading puts any part above its rating at the U7 maximum; ADR-0007 stage 2 and 3 slip past the first unit that leaves the owner's control.

## Critical review notes
- **Strongest objection:** RISK-003 is a Safety/Must hazard and B moves its only independent mitigation into software, which is the thing that fails in the hazard. A 500 mA source can then be asked for 3.44 times its rating. **Answer:** true, and the ADR does not argue it away. The accepted facts are the fixed U7 limit, the source's own protection, HIGH_LOCKED until TC-213, and the way back to F. The waiver is the owner's; whether it is acceptable under EN 62368-1 and USB rules is open until the regulatory check (R1, R2) is read from primary texts.
- **Second objection:** the weighted table puts D first and A, B, F within three points; the ADR then decides by direction, not by score. **Answer:** stated in the comparison. D fails the must; A, B and F are not separable by the assistant's scores. An unreadable gap would be to pick B because it scored highest, so this ADR does not.
- **Third objection:** B keeps U5 and U10 but a stuck-high U10 is not detected (RISK-049), so the "validity qualifier" has a blind spot. **Answer:** accepted, listed in plan 13's failure table; U7 limit and the source protection are the only bound there.
