# Review Record RV-045

- **Subject:** schematic and layout `hw/kicad/board/lumnal.kicad_{sch,pcb}`, commit `781afa1`
- **Type:** Design
- **Date:** 2026-12-24  **Reviewer(s):** a stateless reviewer agent (desk review); check of the findings by the assistant  **Independent?** yes for the findings: the reviewer did not read earlier reviews, reports or plans; no for the check
- **Report:** `docs/verification/reports/board-check-14-questions.md` (question 14)

## Findings
The status "Confirmed" means that the assistant repeated the calculation or read the net. It does not mean that a bench test was done.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | DZ1 with R_SU1 pulls `VDD_U1` to 4.0 to 4.4 V at a normal VBUS; U1 needs 4.5 V. U5 does not see it, because it measures `VBUS_IC` | Confirmed by a second calculation. Proposed: change the clamp or the resistor | Open (owner) |
| 2 | High | +5V can be 5.5 V; the LED limit is 5.3 V | Known: RISK-056, accepted for the prototype | Open (confirm) |
| 3 | High | Hot plug above 7 V at U7; TVS1 clamps too high; no 100 nF at U7 | Confirmed as an estimate (7.0 to 9.4 V without a clamp). Known: RISK-046, ADR-0021 | Open (owner) |
| 4 | Medium | GPIO6 directly on the output of U5 (5 mA limit) | Net confirmed. Proposed: series resistor | Open (owner) |
| 5 | Medium | GPIO10 directly on the FAULT output of U7 | Net confirmed. Proposed: series resistor | Open (owner) |
| 6 | Medium | R1 and R28 pull OUT1 of U1 above its own supply | Net confirmed. Decision D1 (remove U2, pull up to 3V3) corrects it | Open (owner) |
| 7 | Medium | U8 can become too hot at constant Wi-Fi transmit | Calculation confirmed: 0.68 W, rise 69 to 158 degC | Open (owner) |
| 8 | Medium | Recovery after a bad update can need an open case | Confirmed: BOOT goes to TP6 only | Open (owner) |
| 9 | Medium | No hardware limit at 500 mA; the LEDs stay on if the firmware stops | Known: owner decision, HW-020 | No change |
| 10 | Low | Text `${HW_REV}`, state of U1, radio certificates of U9, stock | The package has the real text. The other three stay open | Open |

The reviewer found no wrong pinout.

## Outcome
Do not order yet. The board stays "not an order candidate". No file in `hw/` changed for this record.
