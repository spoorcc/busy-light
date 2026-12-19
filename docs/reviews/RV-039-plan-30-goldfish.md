# Review Record RV-039

- **Subject:** `docs/plans/30-flow-programming.md` (draft of 2026-12-19, revision 2) and `docs/schema/lumnal-flow-1-nodes.md`
- **Type:** Design (flow-based programming of the light)
- **Date:** 2026-12-19  **Reviewer(s):** stateless subagents: comprehension; antagonistic (safety and security; testability and NFRs; integration and dependencies); implementation readiness
- **Independent?** no for the author (the assistant wrote the plan). The reviewers had no conversation context. No owner review has happened. This record is not an approval.

## Findings
Severity as given by the reviewers. "Fixed" means the plan text changed. "Owner" means a decision that only the owner can make. The original review reports are not stored; this table is the record.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | Flash-rate limit was per effect and per zone; event-driven toggling, rotation and overlapping zones bypass it (three reviewers) | Safety stage on the composited final frame, sliding one-second window, held frame on violation (plan 4.4, T6) | Fixed in the plan; thresholds and standard open (Q-D, blocking) |
| 2 | Critical | Plan treated the engine as a replacement of shipped code; no mapper, source or status code exists, and the cited requirements are Draft | Greenfield stated; baseline is golden frame tables from the requirement text; T9 allows no differences; rollback rewritten (plan 1, 4.6, 8) | Fixed |
| 3 | Critical | Choke-point change described as an edit; the script does not police `led_out_submit` callers | New rule with its own test and mutant; `ci_sw.sh` coverage list added (plan 5) | Fixed |
| 4 | Critical | Dropped event after budget overrun can leave a stale green; fault only after 3 in 60 s | Overflow and overrun give the fault indication at the first fault; no silent drop (4.4, 4.7, T15, T21) | Fixed |
| 5 | High | Effect lifetime and port semantics undefined (restart on equal input, expiry, fan-in, polymorphic `map`) | Lifetime rules 1 to 6, one wire per input, `map_state` and `map_colour`, node annex (4.3, annex) | Fixed |
| 6 | High | Activation budget of 256 is unreachable (no cycles, at most 64 nodes) | Removed; time budget per event and tick | Fixed |
| 7 | High | Reference frame for the limiter undefined for several effects | Per-LED maximum of declared peaks; cleared on mux switch; T16 with real `led_out` | Fixed |
| 8 | High | Credential-to-host binding incomplete (scheme, port, userinfo, redirect, rebinding); SSRF default open | Exact scheme, host and port; https only with credential; no redirect with credential; default-deny host list; refused addresses (4.4, T10) | Fixed in the plan; Q-C, Q-I open |
| 9 | High | No authentication, CSRF, output encoding or summary test for flow management | Login, CSRF, character limits, summary generated from stored form (4.4, R15, T17) | Fixed |
| 10 | High | A user flow can hide a stale or failed source (SYS-010, SYS-033 are Safety) | Engine-enforced built-in error and stale indication above flows (4.1) | Fixed in the plan; Q-H decided by the owner on 2026-12-19 (engine enforces it) |
| 11 | High | SYS-009, SYS-032, SYS-040, SYS-041, SYS-017, SYS-011 conflicts (precedence, centre LEDs and start LED, push channels, reset scope, on/off, initial state) | `latest` node with produced-at times, `fx.level` ring only with `start` input, one push endpoint, R17, device-off level, initial `unknown` | Fixed in the plan; Q-K open |
| 12 | High | Resource budgets incoherent (stored form, URL limit, poll and TLS RAM, settings area); concurrency model missing | Serialised polls, shared buffer, URL limit [128], settings figure, one flow thread, queue, watchdog stays in the LED loop (4.4) | Fixed in the plan; numbers open until the spike |
| 13 | High | JSON Schema called the single source although it cannot express cycles or types | The C validator is the oracle; schema documents; shared corpus (4.4) | Fixed |
| 14 | Medium | Migration, rollback, factory reset and store fuzzing untested | T19, T2 includes `flow_store_load`, R14, R17 | Fixed |
| 15 | Medium | Teams node and preset in version 1 conflict with Draft SYS-055 and A3 | Removed from version 1 | Fixed |
| 16 | Medium | Test gaps (T4 oracle, T9 weak criterion, T10 cases, clock wrap, log secrets, XSS) | T4 reference interpreter, T9 no differences, T10 expanded, T18, T11, T17 | Fixed |
| 17 | Medium | ADR-0005 supersession scope wrong (items 2 to 5 are reused) | Supersedes items 1, 6, 7, 8; keeps 2 to 5; kept/replaced table in the ADR | Fixed in the plan |
| 18 | Medium | Closed node set versus "like Pd" (no arithmetic, counters, schedule) | `math` node added; counters, random, schedule listed as accepted gaps | Fixed in part; owner may want more (Q-A) |
| 19 | Low | Plan/record mismatches: `core/` path, LED index map, units, RV-039 missing, ADR number | `core` read as pure C, C11 index map, `_ms` everywhere, this record, ADR-0040 | Fixed |
| 20 | Blocker | Readiness: the plan forbids its own start; requirements R1 to R20 and the ADR do not exist, Q-D, Q-H, Q-I, Q-K, Q-A, Q-B, Q-F, Q-G are open | This is the process gate, not a document defect. The owner decides the questions; then requirements and the ADR are drafted and approved | Open (owner) |
| 21 | High | Readiness: structs, port tables, `main.c` hook, `source_id`, `flow_summary` and `check_flow_presets.py` tests were missing | Annex draft, data-structure contracts, `main.c` change, test cases added (plan 5, 6) | Fixed in the plan after the readiness pass; not re-reviewed |
| 22 | Medium | Every number in brackets is a placeholder | Increment 0 spike is the gate; T13 not run | Open (spike) |

## Outcome
- Comprehension: the reviewer rebuilt the architecture and intent correctly from the document.
- Antagonistic round: all Critical and High findings are resolved in the text or turned into explicit owner questions.
- Readiness verdict (round 2): **NO-GO.** The reasons are the approval gates (finding 20), the open owner questions, the placeholder numbers, and the specification gaps of finding 21. The gaps of finding 21 were closed afterwards in the plan; **the readiness pass has not been repeated**, so no GO is claimed.
- Overall: **Approved with actions is not claimed.** The plan stays Draft. Next: the owner answers the blocking questions (Q-D, Q-H), then readiness is re-run on the revised text.
- Not run: no code, no spike, no target measurement, no `regulatory-check`, no photosensitivity analysis. `scripts/check_traceability.py` (362 items) and `scripts/check_docs_style.py` report no findings.

## Update of 2026-12-19 (after the owner answered Q-D and Q-H)
- **Owner decisions:** Q-H: the engine enforces the built-in error and stale indication (closed). Q-D: the working flash basis is adopted (3 flashes per second, 10 % luminance, 5 % red, on the final frame); the standard and the analysis are **still open** and gate the `fx.*` code and the final R4. `regulatory-check` was run and wrote a guidance record only (`docs/regulatory/technical-file/03-risk-and-safety/flow-flash-safety-basis.md`, matrix findings F34 to F37); no standard text was read and nothing was measured.
- **Readiness pass 3 (two readers, whole plan and per step):** **NO-GO** from both. Document defects found: no engine-to-effects interface, no colour table or LED index map, undefined effect arithmetic, undefined canonical order, no bool-to-event node, no constant for `cmp`, `fx.gradient` without an input, annex and plan table out of step, the `main.c` premise of step 4 wrong (the limiter context lives in `power_cap_zephyr.c`), steps 6 and 7 depend on code that has no plan. Process gates (approvals, open owner questions, placeholder numbers) were reported separately and are correct by design.
- **Revision 3 of the plan and annex revision 2** close those defects and split the work: increment 1a (steps 1 to 5, pure C on the PC) and increment 1b (plan 31, network, store, page).
- **Readiness pass 4 (two readers on increment 1a):** reader B (per step): **NO-GO for steps 1 to 5.** It found real contradictions (gradient end colour, `fx.level` at exact fill, `latch` with one event input, per-source slot overwriting a `state` post by a `level` post, `unknown` not reaching the ring, the choke rule against `led_rgb`) and many implementation-level gaps (topological tie-break, compact-form ids, parameter ranges, extremum detector, host function inputs). Reader A: result recorded when it reports.
- **Status of this record:** no GO is claimed. The plan stays Draft.
