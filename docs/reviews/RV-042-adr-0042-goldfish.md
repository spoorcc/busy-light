# Review Record RV-042

- **Subject:** ADR-0042 flow engine placement (`docs/decisions/ADR-0042-flow-engine-placement.md`), read with ARCH-020 section 3.3 and ADR-0041
- **Type:** Architecture
- **Date:** 2026-12-20  **Reviewer(s):** one stateless goldfish subagent (comprehension check, read only), spawned with the document path only
- **Independent?** yes (stateless subagent; no shared conversation)

## Protocol status
- Step 1, comprehension check: **done; mismatch found.** The goldfish explained the decision correctly but could not reconcile two points with approved documents. Per the protocol, the document is ambiguous: redraft, then repeat.
- Step 2, antagonistic review (2 to 3 lenses): **not run.** It waits for the comprehension mismatch to be resolved.
- Step 3, resolve: partly done (below).
- Step 4, implementation readiness: **not run.** The protocol requires a GO from a fresh goldfish, and the document is not ready for that while the open points stand.

## Findings
| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | Plan 30 (Approved) sections 5.1 and 5.2 put `flow_parse`, `flow_export` and `flow_import_compact` in the core, with text signatures. ADR-0042 moves them outside. ADR-0042 said "Requirements created or changed: none" and did not mention plan 30. | Added as open point 1 in ADR-0042. Not resolved by the assistant: plan 30 is Approved, so only the owner can amend it. | Open (owner) |
| 2 | High | SW-012 (Approved) says the validator returns the node and the offset. ADR-0042 says the core holds no text and the adapter finds the offset from the node id. The design's F6 proposal stores a byte offset (`src_off`) in the core. The two cannot both hold. | Owner decided option b (2026-12-20): the validator reports the node id; the text adapter gives the byte offset. SW-012 statement amended, awaiting owner approval of the wording; design F6 and ADR-0042 updated. Still to write: a requirement for the adapter's offset. | Resolved by owner decision; wording approval and new requirement open |
| 3 | Low | ADR-0042 said the builder command set is "generated from" the descriptor table. The design (3.2) says the table is hand-written and checked by `check_flow_annex.py`. | Wording corrected to "taken from the hand-written descriptor table", with `check_flow_annex.py` keeping it in step. | Fixed |
| 4 | Medium | ADR-0042 verification said `check_port_boundary.py` lists the increment 1a files and rejects `flow_json.h`/`flow_compact.h`. Neither exists today. | Marked as planned, not yet written. | Fixed |
| 5 | Medium | ADR-0042 depends on ADR-0041's port structure, which was still Proposed. The two ADRs also add overlapping inbound ports. | Owner said "Accept 41" on 2026-12-20; ADR-0041 accepted with journal record. The overlap in inbound ports (operator commands, status feed, flow builder, event post) is not yet reconciled. | Partly fixed; overlap open |
| 6 | Medium | ADR-0042 was accepted without a goldfish review. CLAUDE.md rule 0 normally requires one for non-trivial planning. | Stated in the ADR and the journal. This review record is the review. | Noted |
| 7 | High | Design blockers not touched by ADR-0042: F2, F3, F13, F14 (safety, flash count, luminance) and annex revision 4 (Draft), which gate step 3 and the readiness gate ("NO-GO until annex revision 4 is approved"). | Out of scope for ADR-0042; recorded here so the readiness gate is not read as passed. | Open (not a finding against ADR-0042) |
| 8 | Low | Naming: the ADR lists alternatives A to E; the design doc lists A to C with "D" in ADR-0040 wording. | Naming difference only. | Noted |

## Outcome
**Not yet approved.** The comprehension check found a mismatch with approved documents (findings 1 and 2). ADR-0042 stays Accepted as the owner decided, but this review does not clear the readiness gate for increment 1a.

Next steps, in order:
1. Owner decides open points 1 and 2 (plan 30 amendment; SW-012 offset wording).
2. Redraft as needed, then repeat the comprehension check with a fresh goldfish.
3. Run the antagonistic review (two or three lenses), then the implementation-readiness check.
4. Record each pass here.
