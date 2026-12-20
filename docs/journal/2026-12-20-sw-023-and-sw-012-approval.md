# 2026-12-20 Owner approvals: SW-023, SW-012 index wording, adapter error type

- **Owner words:** "Yes I approve all of your recommendations" (chat, 2026-12-20). Ben Spoor, owner.
- **Recommendations approved, recorded by the assistant from those words:**
  1. **SW-023 (byte offset from the text adapter) is Approved.** Verification: no test case assigned yet; to be assigned with the adapter tests of increment 1a. Until then SW-023 is approved but not verified.
  2. **SW-012 says "index" instead of "id"** for the node at fault (and for the source and destination of a wire), to match plan 30 section 5.2.
  3. **Plan 30 section 5.2: separate adapter error type (option B).** `flow_parse` and `flow_import_compact` return `struct flow_input_error`, which holds the core `struct flow_error` plus a `uint32_t offset`. The core error stays text-free.
- **Changed:** `docs/requirements/sw.md` (SW-012 statement and status, SW-023 status); `docs/plans/30-flow-programming.md` section 5.2 (`struct flow_input_error`, signatures of `flow_parse` and `flow_import_compact`).
- **Still open:** the test case for SW-023 and the SW-023 checks in `scripts/check_port_boundary.py`.
