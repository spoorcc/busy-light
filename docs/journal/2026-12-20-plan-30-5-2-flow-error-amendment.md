# 2026-12-20 Owner approval: plan 30 section 5.2 `struct flow_error` (open point 1)

- **Question:** the amendment of plan 30 section 5.2 that ADR-0042 and the SW-012 decision (option b) require: `struct flow_error` holds one node field and an offset, so it cannot hold both ends of a wire, and the core must not hold an offset.
- **Owner words:** "approve the plan 30 amendment with node index" (chat, 2026-12-20). Ben Spoor, owner.
- **Decision:** `struct flow_error { enum flow_err code; uint16_t node_a; uint16_t node_b; }`. `node_a` is the canonical index of the node at fault, or the source node of a wire. `node_b` is the destination node of a wire, `FLOW_NODE_NONE` (0xFFFF) when the error is not on a wire. The error carries an index, not the 17-character id string. The text adapter maps the index to the byte offset (SW-023, Draft).
- **Recorded by:** the assistant, from the owner's words.
- **Changed:** `docs/plans/30-flow-programming.md` section 5.2 (struct and `FLOW_NODE_NONE`, with an amendment comment).
- **Still open:** the `flow_parse` and `flow_import_compact` signatures in section 5.2 still take `struct flow_error`. Under ADR-0042 those belong to the adapters; their error type is not yet decided. SW-023 is Draft until the owner approves it.
