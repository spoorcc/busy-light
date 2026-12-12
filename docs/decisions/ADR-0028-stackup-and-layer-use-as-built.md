# ADR-0028: Stackup statement and layer use of the P1 board (supersedes ADR-0020)

- **Status:** Accepted (owner, Ben Spoor, 2026-12-05, "Approve an prepare to clear"; recorded by the assistant, `docs/journal/2026-12-05-owner-approval-plan-11-s0-records.md`; option B in two steps: the `(stackup ...)` block is written only after S1 has read the fabricator's page and the owner has confirmed the identifier)
- **Date:** 2026-12-05
- **Deciders / reviewers:** owner (Ben Spoor); no goldfish review yet
- **Related:** ADR-0020 (to supersede, itself never accepted), ADR-0022, HW-008, HW-009, plan 11 (change C9, S0 and S6), `docs/journal/2026-11-17-p1-order-owner-decisions.md`

## Context and problem
ADR-0020 is still Proposed. It chose between rule sets (0.15 mm and 0.1 mm lines) that the owner replaced on 2026-11-17 (4 layers, 1.6 mm, HASL lead-free, 0.15 mm tracks, no via-in-pad). The stored board is built to those rules, but no accepted record states them, and the board file carries no `(stackup ...)` block. Not known: the exact JLCPCB stackup identifier that the order will use (the capabilities page holds no layer thickness; `https://jlcpcb.com/impedance` is not read yet), and the thickness values themselves. No value from memory is used.

## Decision criteria
| Criterion | Weight (1-5) | Source |
|-----------|--------------|--------|
| The ordered board equals the designed board (stackup, rules) | 5 | HW-008, HW-009 |
| Auditability: one accepted record of the as-built rules | 4 | process section 5 |
| No invented data (values read from the fabricator, not from memory) | 5 | process, rule 11 |
| Reversibility and low effort | 3 | process |

## Alternatives considered
### A. Record the as-built rules and layer use only; no stackup block in the board file
In1 solid GND, In2 `+5V` plane plus tracks, B.Cu without pour, 0.15 mm tracks, via 0.6 / 0.3 mm. Pro: no unread number. Con: nothing ties the ordered stackup to the design; a different order-page choice goes unnoticed.
### B. Record the as-built rules and name one JLCPCB stackup identifier, written as the `(stackup ...)` block of the board file by `pcb_finish.py` from a table in `pcb_rules.py`, with the order condition "the ordered stackup equals the file's"
Pro: the choice is checkable and a test reads it back. Con: needs the S1 read of the fabricator's page first; the identifier can change when the fabricator changes its list.
### C. Do nothing: leave ADR-0020 Proposed
Pro: no work. Con: the as-built rules have no accepted record, and plan 11 C9 and the order package cite them.

## Comparison
| Criterion | A | B | C |
|-----------|---|---|---|
| Ordered equals designed | no check | checked | no check |
| Auditability | yes | yes | no |
| No invented data | yes | yes, after the S1 read (until then the block is not written) | yes |
| Effort | low | medium (S1 read, table, test) | none |

## Decision
**B**, written in two steps: this ADR is accepted for the rules and layer use now; the `(stackup ...)` block and the named identifier are written only after S1 has read the fabricator's page and the owner has confirmed the identifier. Until then S6 stores the board without the block and the order procedure says so. The owner accepted this on 2026-12-05.

## Consequences
- Positive: one accepted record of the layer use and rules; the stackup becomes a checked order condition.
- **Negative / trade-offs accepted:** tied to JLCPCB's list of stackups; the identifier needs a second read at each order.
- New risks (add to risk register after acceptance): the ordered stackup differs from the file (order-page choice).
- Requirements created or changed: none; ADR-0020 gets the status line "Superseded by ADR-0028" when the owner accepts this ADR.

## Verification and revisit
A test reads the stackup table back from the finished board (after the block is written). Revisit when the fabricator or the layer count changes, or when the order-page identifier no longer matches the table.

## Critical review notes
Strongest objection: an ADR for a statement that no code depends on. Answer: the order package and plan 11 C9 depend on it, and ADR-0020 would otherwise stay Proposed with rules the owner already replaced. Second objection: the decision hides an unread number. Answer: it does, and says so; the block is not written before the read.
