# Owner decisions of 2026-11-29 on the order readiness of the P1 board (second set, in the working session; recorded by the assistant)

Context: `docs/verification/reports/order-readiness-p1.md` and review RV-021. The owner asked for the open decisions one by one; the assistant asked eleven questions, each with the situation and a recommendation, and the owner answered each. The first four answers (part swaps, U5) are in `2026-11-29-order-readiness.md`. The assistant approves nothing; the answers below are the owner's.

| # | Question | Owner answer | Effect |
|---|---|---|---|
| 1 | Revise the board before any order, or order the stored board with the findings accepted in writing? | **Revise the board** (the recommendation) | Plan 08 revision 8 (plan, goldfish review, owner approval, then placement and routing). Nothing is ordered until the revised board passes every gate |
| 2 | The V6 LED has a 5.3 V maximum rating and nothing limits +5V (a USB-C source may give 5.5 V) | **Accept for the prototype** (the recommendation) | No netlist change; RISK-056 records the acceptance; bring-up step: measure the real VBUS of every source used |
| 3 | A short of C24, C25, DZ14 or DZ15 raises the step-1 limit (RV-021 G1) | **Document and measure** (the recommendation) | No netlist change; HW-010 text drafts for the owner to approve; the "fails safe" line of `analysis-supply-pin-surge.md` is corrected; bring-up step 8 measures it |
| 4 | Extra items for the same routing run | **100 nF at U2, U3, U4 and U10; U6 (USB ESD part) within about 3 to 4 mm of J1; Kelvin pads on the R22 shunt** (not: test points on both sides) | Part of plan 08 revision 8 |
| 5 | Reflow: Economic line 255 +-5 degC against the 245 degC peak and moisture level 5a of the V6 LED | **Accept for the prototype** (the recommendation) | RISK-056 records the acceptance; bring-up inspects every LED on the first power-up |
| 6 | Surface finish | **ENIG** (the recommendation; the price was not read, the question returns if the order page shows more than EUR 100). The question text of the assistant contained a clause about "the 0.4 mm tolerance of the 0.5 mm LED pads" that has no source; the only evidence is the 0.4 mm pitch of U1 | Procedure O5 |
| 7 | Who fits J1 | **JLCPCB fits J1** (the recommendation); the through-hole option and its fee were not read | Procedure O8 dropped |
| 8 | Yageo RT drift (RV-021 G6) | **Deviation for the prototype** (the recommendation) | The assistant drafts a new DEV record for the owner to approve; no part change |
| 9 | ADR-0020 (still Proposed, recommends 0.1 mm rules that were not accepted) | **New ADR that supersedes it** (the recommendation) | The assistant writes an ADR for the as-built rules, layer use and the stackup picked at the order; the owner accepts it |
| 10 | The switch at the board centre: keep the placeholder, or accept ADR-0026 and use the Omron B3U-1000P | **Accept ADR-0026, use the B3U** (not the recommendation, which was to keep the placeholder) | ADR-0026 status recorded as accepted for the scope put to the owner (below); SW1 changes to the B3U footprint in revision 8; its stock and footprint evidence are read again first |
| 11 | Hook and post azimuths on the board | **Keep 30, 150, 270 degrees** (the recommendation) | The rule areas stay as stored; the plan 05 revision derives the 65.5 mm housing from the board and reports conflicts |

## Scope of answer 10
The question put to the owner was: accept the working direction of ADR-0026, S2 (module at the board edge, switch at the centre) with the Omron B3U-1000P, with the disc and the support still going through the coupon gate of plan 09 and the board changing again if the coupons fail. The ADR text is otherwise unchanged and this version was not reviewed by a goldfish after RV-018. The disc support concept and the S3 fallback are not decided by this answer.

## Still open (not asked yet, because a draft or a measurement comes first)
- Approval of the HW-010 amendment texts and the redundant R1 pull-up requirement (the assistant drafts them in plan 08 revision 8).
- The DEV record of answer 8 and the new ADR of answer 9 (drafts to come).
- DEV-004 and the antenna range test (SYS-038) after the revised board exists; DEV-008.
- The release tag (an owner action; none exists).
- The extended-part fee and the total price on the JLCPCB order page.
