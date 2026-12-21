# Review Record RV-042

- **Subject:** plans 31 (CC sink read by the ADC), 32 (LED data inverter) and 33 (ESD array SRV05-4), drafts of 2026-12-21
- **Type:** Design
- **Date:** 2026-12-21  **Reviewer(s):** stateless goldfish subagents (three comprehension passes, five antagonistic passes; plan 31 with safety, testability and integration lenses, plans 32 and 33 one each)  **Independent?** no (the same assistant drafted the plans and resolved the findings; the subagents had no conversation context; **not** an independent human review)

## Findings
The full finding lists are the subagent reports of this session (not stored as files). Each finding and its resolution is written in the annex of the plan: plan 31 annex C, plan 32 annex B, plan 33 annex B. Summary of the verified high findings:

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | Plan 31 took GPIO1, which HW-011 and `test_sensor_pins_are_unused` reserve (confirmed in the repo) | CC2 moved to GPIO3 (ADC1_CH3) | Resolved in the plan |
| 2 | High | Plan 31 deletion list would remove the net `VBUS_IC` (feeds U7) and omitted R24, R25, R28, TP9 (confirmed in `layout_full.py`) | List corrected | Resolved in the plan |
| 3 | High | Removing U5 drops the only VBUS-sag detector; RISK-049 cannot be "closed by removal" | Option 5 added; owner gate G2 | Open (owner) |
| 4 | High | A2 overstated the hardware backstop (limit is 3.4 times a default source) | A2 rewritten; owner gate G1 | Open (owner) |
| 5 | High | Plan 32 premises: V6 VIH is 0.55 x VDD (not 0.7); 2N7002 evidence file exists and is generic; real driver does not exist, so bench rows are blocked | Premises corrected; rows marked blocked | Resolved in the plan; the margin of the MOSFET is open |
| 6 | High | Plan 33: rail-clamp VP topology has no clean option (back-feed, or no return path); clamp comparison basis undefined; HW-017 and HW-018 are contradicted | Hard stops added; the plan will likely stop at P2 | Open |
| 7 | High | Unverified: Zephyr gain-to-ATTEN mapping; ADC conditions (25 degC, Wi-Fi off) not in the register; bench criterion looser than the analysis | Lookup at S2; bench row 6 gate G3 before copper | Open |

## Readiness pass (fresh goldfish per plan, 2026-12-21)
| Plan | Verdict | Blocking reasons (verified or accepted) |
|---|---|---|
| 31 | **NO-GO** | Owner gates G1 (risk re-score), G2 (option 2 or 5), G3 (bench row 6 not run), G5 (clause-fate table); unset numbers (hysteresis, 3V3 pass value, Rp windows, timing bound); parts and order numbers open (5.1 k, 2.2 k). Fixed after the pass: CC2 pin text, part count 18, cross-plan wording. |
| 32 | **NO-GO** | HW-002 is Draft and SW-011 amendment unapproved; Q2 and Q5 open; the maker datasheet of C8545 unread (overdrive about 0.14 V); signature and symbol structure of `led_driver_build_symbols()` not given; refs of the new parts not fixed. Fixed after the pass: net names (stored `LED_DATA` and `LED_BUF`), TP4, TC mapping. A claim that the fee-free report is not in the repo is wrong: the file exists. |
| 33 | **NO-GO** | Datasheet and part identity unknown, plan built to stop at two cheap pre-P1 gates, approvals (HW-017, HW-018, HW-021 D72, HW-026, HW-028) missing. |

A NO-GO on an unapproved draft with open owner gates is expected. The signatures, symbol structure, refs and numbers that the passes ask for are written at the first implementation step (S1 or H1) of each plan by the method the plan names; none of them is decided here. No further readiness round is run before the owner answers the gates.

## Outcome
**Approved with actions** is **not** claimed and no plan is approved. Outcome: **Rejected as ready**; the plans stay Draft until the owner answers the gates (plan 31 section 9, plan 32 annex B Q1 to Q5, plan 33 annex B).
