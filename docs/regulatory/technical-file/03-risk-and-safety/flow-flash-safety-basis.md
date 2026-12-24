# Basis for the flash limit of user-programmable light effects

- **Status:** Draft. Guidance record, not an analysis result and not legal advice.
- **Date:** 2026-12-19  **Owner:** Ben Spoor  **Written by:** the assistant (`regulatory-check` on plan 30)
- **Related:** `docs/plans/30-flow-programming.md` (section 4.4, Q-D), `../../compliance-matrix.md` (section "Regulatory check of plan 30"), `../../applicability.md`

## 1. What changes
With plan 30 the user (and anyone whose flow the user imports) can make the ring blink, pulse, rotate and change colour. Before, the product showed fixed states. A repeated, fast change of light can trigger seizures in people with photosensitive epilepsy. The product is a consumer or office item that a person can see from across a room, so the hazard has to be controlled by the design, not by the user.

## 2. What is known and what is not
| Item | Statement | Status |
|------|-----------|--------|
| EN 62471 (photobiological safety) | Covers optical radiation hazards to eye and skin (blue light, thermal). It is **not** a rule about flash rate or photosensitive epilepsy. It stays open for the LED ring (compliance matrix, row EN 62471). | *(verify)* |
| Flash guidance for displays and web content | A common engineering reference is "no more than three flashes in any one second", with a "general flash" defined as a pair of opposite changes in relative luminance of 10 % or more of the maximum, where the darker state is below a stated level, and a separate "red flash" rule (WCAG 2.x criterion 2.3.1; broadcast guidance such as ITU-R BT.1702 and the Harding test). | WCAG 2.2 and ITU-R BT.1702-3 read on 2026-12-24; the Harding test not read |
| Whether any of this is a legal requirement for a status light | Unknown. GPSR (EU) 2023/988 needs a risk assessment of foreseeable hazards. Whether a product standard (lighting, IT or AV equipment, toys) sets a flash limit for this product is not established. | *(verify)*, open |
| Temporal light modulation (flicker, stroboscopic effect) | Standards and technical reports exist for lighting products (for example IEC TR 63158, CIE guidance). Applicability to an indicator ring is not established. | *(verify)*, open |
| A ring of 36 small LEDs behind a diffuser | Luminance, area and viewing distance matter for the guidance above. The product's luminous intensity is not measured (SYS-001 criteria, spike 7.5). | Not measured |

## 3. Design basis adopted (owner decision of 2026-12-19, "follow your recommendations")
The owner adopted the recommendation of plan 30 as the **working design basis**. It is a design choice with a stated source, not evidence of conformity:
- Flashes are counted on the **composited final frame** (after all effects and before the current limiter), per region (`arc_a`, `arc_b`, `centre`, whole ring), over any sliding one-second window.
- **Numbers since 2026-12-24** (owner decision, `../../../journal/2026-12-24-flash-limit-and-settings-approval.md`; reasons in `docs/verification/reports/analysis-flash-limit.md`): a change counts when the brighter state is at least 9/8 of the darker state and the difference is at least 0.1 % of full linear light. Saturated red has the same rule. The check also runs on each single LED.
- At most 6 changes in one second, which is 3 flashes. On a violation the safety stage holds the last compliant frame and its brightness reference. No flow and no build option can change this.
- The first numbers (steps of 10 % and 5 % of full scale) did not protect with a ring that is brighter than a screen. They are replaced.

## 4. Open work
**2026-12-24:** the desk analysis covers item 1 for WCAG 2.2 and ITU-R BT.1702-3, estimates item 2 without a measurement, and answers item 3 with "no exemption". The owner accepted its proposals.

1. Read the standards named above (WCAG 2.3.1 and its definitions, ITU-R BT.1702, and the lighting flicker references) and record what they say for a light indicator, with their versions. *Done for WCAG 2.2 and BT.1702-3. Open for the lighting references and ISO 9241-391.*
2. Measure or calculate the luminance of a lit region of the ring at the DEFAULT and HIGH budgets (relation to the limiter, SW-011), to decide whether the 10 % luminance threshold is meaningful for this product. *Not run; needs the board and spike 7.5 figures.*
3. Decide whether the threshold of the red rule and the area rule apply to a ring of this size. *Decided: no exemption.*
4. Add the hazard to the risk register and the GPSR risk assessment (`docs/risk/`), with the mitigation "safety stage on the final frame" and its tests (plan 30 T6). *Done: RISK-062. The owner has not assessed it.*
5. Add a warning about flashing light to the user documentation (safety messages, `docs/user/safety.md`) if the analysis requires it. *Done (Draft text).*

## 5. What may be claimed
Only this: a design rule exists, it is implemented as a non-removable stage once the code exists, and it is tested on the PC. No statement that the product is safe for photosensitive people, or that it meets any standard, may be made until section 4 is complete.
