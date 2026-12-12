# Owner decisions of 2026-12-03: no hardware current backstop, brightness cap from the CC level (recorded by the assistant)

Context: the owner wrote, in the working session: "I want to do power measurement only in de[...], so control brightness on the power supply capabilities, no hardware backstop". The message ends mid-phrase. The assistant asked what it meant and put the consequences next to each option. This note records the answers. It is **not** an approval of any document and it changes no requirement, ADR or risk.

| # | Question | Owner answer | Notes of the assistant |
|---|----------|--------------|------------------------|
| 1 | What does "power measurement only in de..." mean? | "In the software" (option 2: the product senses its own current), **then corrected in answer 4** | The two answers conflict; answer 4 is the later and more specific one and is used. Open for confirmation in plan 13 (A2). |
| 2 | What stays in the VBUS path? | A plain soft-start switch (no steps, no firmware control of the limit) | Soft-start and reverse blocking stay; the step limiter goes. |
| 3 | How does the firmware learn the source capability? | The TUSB321 only (no ADC reading of the CC lines as a second reader) | The IC reports default or 1.5 A and more; it cannot give a clean 3 A signal (`cc-ic-datasheet-evidence.md`, item 5). |
| 4 | Which sensing? | "Don't measure, just use the reported level by TUSB321 and use that to cap max brightness from software" | No current sensing in the product. Measurement is a bench activity (assumption A2 of plan 13). |
| 5 | How fast must the firmware react? | Within 100 ms, +20 % (the recommended option) | With nothing measured there is no loop. Plan 13 applies the number to the reaction to a lower advertised level (cap lowered within 100 ms). To confirm. |
| 6 | Hung or resetting firmware leaves the LEDs on the last frame | Accept the risk and record it | No enable pin, no kill switch. RISK-003 and RISK-042 get a residual-risk text for the owner's acceptance. |
| 7 | Plan 11 (revision 8) | Rewrite revision 8 without the gate (the recommended option) | A new plan 13 replaces the gate items of plan 11; plan 11 is redrafted after plan 13 is approved. |

## What this touches (all Approved or Accepted; none changed yet)
HW-010 (Approved, Safety, Must), SYS-020 (the three limits), SW-005, SW-006, SW-007, SW-009, SW-010, HW-013, ADR-0010, ADR-0016, ADR-0023, ADR-0024, ADR-0025, plan 07 (Approved with conditions), TC-210 and TC-020, RISK-003, RISK-025, RISK-029, RISK-042. Plan 13 lists the new texts as Draft for the owner.

## Not done
No requirement, ADR, risk, plan 11 or code was changed. No commit. No regulatory check ran (plan 13 step S0). The USB tolerance for a short overdraw, and the USB 2.0 inrush limit quoted in the question (about 10 uF), are from memory and unverified.
