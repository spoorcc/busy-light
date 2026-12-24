# 2026-12-24 Owner decisions on the cybersecurity risk assessment

Recorded by the assistant from the working session. Evidence of the decisions, not of any result. The assistant asked five questions with a proposal (issue #69). The owner, Ben Spoor, answered: "I agree with all your proposals, record the decisions".

| Question | Decision |
|----------|----------|
| D1 Plain HTTP to a source (threat C-16, RISK-015) | **The device never sends a credential over plain HTTP.** The working default "warn only" of SYS-007 ends |
| D2 Older signed firmware (threat C-04, RISK-014) | **The device refuses it before the first sale**, because an old version can contain a known vulnerability. The acceptance of 2026-11-03 stays for units that are not sold |
| D3 A person who holds the unit can reset it and take it over (threat C-18, RISK-081) | **Accepted**, because the reset removes the secrets of the owner. The reason depends on TC-041, which has not run |
| D4 Visitors can see on the ring if the user is busy (threat C-25) | **Accepted**, because that is the purpose of the product |
| D5 The six draft requirements and the criteria for the score | **Approved:** SYS-076, SYS-077, SYS-078, SW-023, SW-024, SW-025. **Accepted:** the scale and criteria in section 3 of the cybersecurity risk assessment |

**What the assistant treated as covered:** the text of the six requirements as it was in commit 4fad871. Values in square brackets stay open until they are measured.

**Not covered, because it did not exist when the owner answered:** the text of SYS-079 (D1), SYS-080 (D2), the amendment of SYS-007, and ADR-0041. They are Draft or Proposed. ADR-0007 item 5 stays as it is until the owner accepts ADR-0041.

**Not covered, because the assistant did not ask it:**

- the individual scores and targets, which are estimates;
- the residual risks of C-13 (radio jamming) and C-17 (false time);
- a false state from a source on plain HTTP without a credential (rest of C-16);
- the yearly review;
- the criteria of the product safety risk assessment (issue #38). They use the same scale, but the question was about cybersecurity;
- ADR-0039, whose gesture question is open;
- the risks RISK-078, RISK-079, RISK-080 and RISK-082.

**Known when deciding:** no product firmware exists, no security test has run, and the text of EN 40000-1-2 was not read (issue #68).

**If the owner meant less than this**, the statuses are changed back in the next change.

## Second answer, same day

The assistant asked four more questions, each with the proposal "yes" (issue #69). The owner answered: "I agree with all four, record the decisions".

| Question | Decision |
|----------|----------|
| D6 SYS-079 and the amendment of SYS-007 | **Approved.** The amendment is folded into SYS-007. SYS-007 as a whole stays Draft |
| D7 SYS-080 and ADR-0041 | **Approved and Accepted.** ADR-0041 replaces item 5 of ADR-0007. The other items stay in force |
| D8 Remaining risks: radio jamming (C-13), false network time (C-17, RISK-019), a false state from a source on plain HTTP without a credential (C-16, RISK-015) | **Accepted** as residual risks |
| D9 Review of the cybersecurity risk assessment at least one time each year | **Agreed**, during the support period |

**What the assistant treated as covered:** the texts as they were in commit a1e355b. It closes these points of "Not covered" above: the four texts, the residual risks and the yearly review.

**The acceptance of D8 is for the risk that is left after the mechanisms work.** It holds only when their tests pass: TC-010 and TC-102 for C-13, TC-031 for C-17, TC-392 for C-16. None has run.

**Reasons that were given to the owner or are in the assessment:** each Wi-Fi product can be jammed, and the stale indication shows it; the unit has no clock with a battery; without TLS another device can change the answer, and the interface warns the user.

**Known when deciding:** the MCUboot function of ADR-0041 was read in the source and not built or run. ADR-0041 was not reviewed by a second person.

**Still not covered:** the individual scores, issue #38, ADR-0039, and the risks RISK-078, RISK-079, RISK-080 and RISK-082.
