# 2026-12-20 Owner decision on the SW-012 error offset (option b)

- **Question:** where the byte offset of a flow error is known. SW-012 (Approved) asked the validator to return the node and the offset. The design stored `src_off` in the core (F6). ADR-0042 said the core holds no text.
- **Owner decision:** option b. The validator reports the id of the node at fault (for a wire, its source and destination nodes). The text adapter records the byte offset of each node and wire while it parses, and maps the id to the offset for the user. Nothing is stored in the core.
- **Owner words:** "Option b" (chat, 2026-12-20). Ben Spoor is the owner of the record.
- **Recorded by:** the assistant. The assistant drafted the wording of SW-012; the owner has not yet approved that wording.
- **Changed by this decision:**
  - SW-012 statement amended (status line left as it was; the owner approves the wording).
  - Design F6 and section 5.2 error-offset line.
  - ADR-0042 open point 2 closed; consequences updated.
  - RV-042 finding 2 resolved by owner decision.
- **Still open:**
  - Owner approves the SW-012 wording.
  - A requirement for the text adapter's offset is to be written (not yet drafted).
  - Plan 30 section 5.2 (`struct flow_error` with `uint16_t offset`) must change to a node id, with a second node field for a wire. Plan 30 is Approved and is covered by open point 1, which the owner has not decided.

## Approval of the amended SW-012 wording
- **Owner words:** "accept SW-012" (chat, 2026-12-20). The amended statement (node id at fault; for a wire, its source and destination nodes; the text adapter gives the byte offset) is approved.
- **Recorded by:** the assistant, from the owner's words. The SW-012 status line now records the amendment and its approval.
- **Still open:** a requirement for the text adapter's offset (not yet drafted); plan 30 section 5.2 `struct flow_error` needs a node field for wires (plan 30 is open point 1).
