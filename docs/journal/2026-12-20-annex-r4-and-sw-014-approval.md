# 2026-12-20 Owner approvals: annex revision 4 and SW-014 case rule

- **Owner words:** "Approve A and A" (chat, 2026-12-20). Ben Spoor, owner.
- **Question 1, annex revision 4 (`docs/schema/lumnal-flow-1-nodes.md`):** option A, approve the text as written. Status changed from Draft to Approved. Recorded by the assistant from the owner's words.
- **Question 2, SW-014 host case:** option A, an upper-case host and a host with one trailing dot name the same host and match. The SW-014 acceptance criteria were amended to say so (`docs/requirements/sw.md`).
- **Not covered by these words:** the extra refusals in `flow_hosts.c` (`0.0.0.0/8`, `255.255.255.255`, names ending in `.localhost`, non-canonical IPv4 failing closed) and the rule that a label may not start or end with `-`. The assistant recommended keeping them; the owner did not decide them. They remain open for decision.
- **Still open:** the detailed design (ARCH-020, revision 3) has not been re-reviewed. Its readiness check (`egm-review`) must run before steps 1 and 2 start. Q-D (photosensitivity analysis) still gates step 3.
