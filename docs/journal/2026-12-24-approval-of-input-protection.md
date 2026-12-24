# Owner approval of the input protection, 2026-12-24

Recorded by the assistant from the working session. Evidence of the decision, not of any result. The assistant asked if the owner accepts ADR-0042 with its requirement changes. The owner, Ben Spoor, asked if it makes the board complex or costly. The assistant answered with three versions: minimum, middle and full. The owner answered: "Go for the full version".

| # | Decision |
|---|----------|
| D21 | **ADR-0042 is Accepted:** option E with the TPS259474L and the six changes, as in commit 5c32312 |
| D22 | **The requirement changes that ADR-0042 lists are approved:** the new HW-032, and the amendments of HW-003, HW-017 and HW-020. HW-015 gets its new text and stays Draft, because the requirement itself was never approved |

## What the assistant wrote after the answer, to confirm
- **HW-032:** the acceptance criteria, and test case TC-401. The owner saw the statement, not these.
- **RISK-086** (Draft): a wrong switch-off in normal use, as ADR-0042 asks.
- **A point found after the answer:** the TPS259474L has no fault output, only "power good". HW-021 reads the fault output of the present switch. The "power good" pin also carries the resistor of change 6. The schematic must join both uses without a shift of the cut-off voltage.

No board file and no part record changed. The parts are not yet approved as part records (HW-028).
