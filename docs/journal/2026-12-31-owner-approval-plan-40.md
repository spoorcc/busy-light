# Owner approval of plan 40, 2026-12-31

- **D135:** The owner approved plan 40 (revision 4, commit 6a4f207e) in the working session: "yes, I approve plan 40, start the trials".
- **What the question named:** plan 40 with its changed and new rules, and that the ring can show an old status for up to about 25 seconds after a freeze.
- **Changed requirements:** SW-004 (now Approved, with 20 s and 25 s), SW-024, SW-036, SYS-018.
- **New requirements:** SW-039 to SW-044, from the texts A to F of the annex.
- **Risk:** RISK-002, the old status during an image swap, is accepted within the limit above.
- **Condition:** step 1 of the plan comes first. A trial that misses its limit, also with its fallback, goes back to the owner.

## Question of the owner, no decision

"Can't lumnal follow GitHub release page for new releases?" Looked at from the PC on 2026-12-31:

- Possible in principle: ADR-0007 has this as a later increment (alternative B), with the same slots and the same checks.
- The API server has an elliptic-curve certificate and TLS 1.3 with AES-256. Files can be read in parts, so they fit the receive buffer of 6144 bytes.
- The server that gives the files has an RSA key of 2048 bits. SW-038 refuses it. This needs a decision.
- With the public test key, a download without a user would be dangerous. So it needs the private release key first.
- Not tried on a board: certificates of the authorities, their change over 5 years, and memory.
