# RV-046 -- Plan 34 and ADR-0043, board changes before an order

- **Date:** 2026-12-24
- **Subject:** `docs/plans/34-board-changes-before-order.md` and ADR-0043, revision 1
- **Reviewer:** one stateless subagent (failure modes, numbers, hidden dependencies); resolution by the assistant
- **Verdict on revision 1:** not ready for approval. Revision 2 changes the text for all findings. **Revision 2 has no new review yet.**

| # | Severity | Finding | Resolution |
|---|----------|---------|------------|
| 1 | Critical | The enable pin of the new switch permits 7 V, but the plan left it on `VBUS_IC` (up to 10.4 V) | Accepted; the datasheet confirms it (5.1, 7.3.1). 300 kohm in series, rule SQ-23 |
| 2 | High | U5 measures `VBUS_IC`, but U1 now has its supply from +5V | Accepted. U5 measures `VDD_U1` |
| 3 | High | The interrupt is on a physical falling edge, so the active-low signal breaks the fast reaction | Accepted; read in `power_cap_zephyr.c:93`. Section 4.4, a failing test first |
| 4 | High | The pins are different: pin 6 is the input, not the output | Accepted; the datasheet confirms it. HW-016 and HW-018 added, one table for the pads |
| 5 | High | HW-020 (4) permits 1 uA of reverse leakage; the new part has up to 5 uA | Accepted. Amendment |
| 6 | High | Without R28, an open R1 or R23 lets GPIO0 float, and low is now "1.5 A or more" | Accepted. R28 stays, at the GPIO0 side |
| 7 | High | At 4.5 V input U1 cannot have 4.5 V | Accepted. Verdict from 4.75 V; the value at 4.5 V is reported. ADR score 4, not 5 |
| 8 | Medium | No margin at the top of the limit bracket; leakage left out | Accepted. Bracket 1.39 to 1.76 A as a proposal |
| 9 | Medium | A loose plug can make contact while the switch is on | Accepted. New simulation; R_SU1 stays at 470 ohm |
| 10 | Medium | The list of changed requirements is not complete | Accepted. New table |
| 11 | Medium | Tests of the old circuit are not in the plan | Accepted. Steps 1 and 4 |

Not reviewed: placement and free area, the marks, the panel, the stock, the land pattern of the new part, the datasheets of U1, U5 and U8.
