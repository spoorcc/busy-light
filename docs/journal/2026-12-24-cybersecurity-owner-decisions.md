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
