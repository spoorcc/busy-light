# 2026-12-20 Owner acceptance of ADR-0042 (flow engine placement)

- **Decision:** ADR-0042 option A: the flow model and its domain rules are the core of the hexagon. JSON text and the compact form are adapters outside it, reaching the core through the builder port. Commit runs the domain rules.
- **Owner words:** "Accept option a" (chat, 2026-12-20). Ben Spoor is the owner of the record.
- **Recorded by:** the assistant, from the owner's words. The assistant did not set the status on its own judgement.
- **Not run:** the goldfish review (`egm-review`) of the ADR draft. The owner accepted without it. The review is still open if the owner wants it.
- **Follows from the decision:**
  - The flow design (ARCH-020, section 3.3) is now decided, not a proposal.
  - Increment 1a creates the builder port and the flow core files, with the adapters outside the hexagon. No flow code exists yet.
  - ADR-0041 (firmware ports and adapters) is still Proposed. This decision builds on it but does not change its status.
