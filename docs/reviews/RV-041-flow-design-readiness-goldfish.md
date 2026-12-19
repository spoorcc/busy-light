# Review Record RV-041

- **Subject:** `docs/architecture/flow-engine-detailed-design.md` revision 3 and `docs/schema/lumnal-flow-1-nodes.md` annex revision 4 (Draft), for steps 1 and 2 of plan 30 section 5.4
- **Type:** Design (readiness, second goldfish round)
- **Date:** 2026-12-19  **Reviewer(s):** three stateless subagents: readiness (verdict), antagonistic (safety and concurrency), and a third that did not return a report. No owner review. Not an approval.
- **Independent?** no for the author. Reviewers had no conversation context. The original reports are not stored; this table is the record.

## Findings (summary; severity as given by the reviewer)

### Readiness reviewer: verdict **NO-GO** for steps 1 and 2
| # | Sev | Finding | Status |
|---|-----|---------|--------|
| R1 | Critical | Commit builds the image from documents that `_add` has discarded (second image, about 15.5 KB, breaks the 24 KiB budget) | Owner answer: build in place from the compact form; **design to be revised** |
| R2 | High | Arena record layout per node type has no offsets; descriptor structs empty | Open, design |
| R3 | High | Evaluator returns bool; R-P needs three outcomes | Open, design (return an enum) |
| R4 | High | Plan 5.2 lacks `flow_status` fields, `fx_eval`, several types and size constants | Open, plan 5.2 |
| R5 | High | `src.poll` has no state output; plan 4.7 says `unknown` | Owner answer: add a derived `state` output; **annex to be revised** |
| R6 | High | `post_error` writes a cell the flow thread reads without the lock | Open, design (post through the pending slot) |
| R7 | High | Mixed set has no push staleness rule | Owner answer: push staleness in every set; **annex and SYS-033 to be revised** |
| R8 | High | `fx.level` start default: "0 unless wired" vs "orientation value" | Open, annex and plan 4.3 |
| R9 | Medium | `fx.level` field map: `a` carries the background flag and the level | Open, annex 9 and design 6.3 |
| R10 | Medium | Annex 6.9 still speaks of locked effect commands | Open, annex |
| R11 | Medium | Plan 4.3 `stale` against F19's valid `unknown` | Open, plan 4.3 |
| R12 | Medium | Per-flow versus all-flow limits | Open, design 5.2 |
| R13 | Medium | Implicit conversions and event inputs of `delay`, `debounce`, `stale` unspecified | Open, annex 3 |
| R14 | Medium | RAM assert placed where its structs do not yet exist; no assert for cell count | Open, design 4.1 |
| R15 | Medium | Error precedence vs `_UNKNOWN_ID` in phase 2; raw parameter storage cannot hold 64 nodes | Open, design 5.1 |
| R16 | Medium | Coalescing overwrites the pending slot; rate-limit return codes undefined | Open, design 6.2 |
| R17 | Medium | Run list lacks a port mask; held cell of `delay` and `debounce` undefined | Open, design 6.3 |
| R18 | Medium | Literal flash reading allows 4 changes, not 3; the 334 ms minimum holds for the paired reading only | **Owner answer: paired** (6 changes per second); constants to follow |
| R19 | Medium | Missing error codes (unknown schema, states, string length, params, pointer, zero rows, scale) | Open, annex 12 |
| R20 | Medium | Empty `params` written or omitted in the canonical form; plan 4.5 cites the wrong section | Open, annex 2 and plan 4.5 |
| R21 | Low | Source ids versus F8; generation wraps after 256 loads | Open, plan 5.2 |
| R22 | Low | Plan 5.1 still names `flow_set_check` | Open, plan 5.1 |
| R23 | Low | Compact form is 4 631 B; `fx_ctx` 2 476 B; engine rows sum 15 612 B | Open, design 4.3 |

### Antagonistic reviewer
| # | Sev | Finding | Status |
|---|-----|---------|--------|
| A1 | High | Release of a hold is not checked against emitted frames (detectors track the candidate) | Open, design 8 |
| A2 | High | A hold can freeze the ring (fast `fx.rotate`), no fault row | Open, design 8 and 10 |
| A3 | High | `_commit` lock contradicts 6.5 (evaluation under the lock) | Open, design 6.1 and 6.5 |
| A4 | High | `loading` flag suspends the heartbeat check with no time bound | Open, design 6.5 |
| A5 | High | A healthy source that posts only on change goes stale | Open, annex 6.7 and design 6.2 (every successful fetch posts a valid value) |
| A6 | Medium | Mixed-set push staleness | Owner answer: every set (R7) |
| A7 | Medium | Poll error behaviour for `value` and `ok` | Open; resolved with R5 |
| A8 | Medium | Minimum period for the literal reading | Resolved by owner answer: paired (R18) |
| A9 | Medium | A hold can keep a superseded indication frame | Open, design 8 (never hold across a rank change) |
| A10 | Medium | What a rejected load shows (keep old image vs fault) | Owner answer: build in place; failure shows fault (R1) |
| A11 | Medium | Peak row omits the text input buffer (about 41 KiB with it) | Open, design 4.2 and 4.3 |
| A12 | Low | 16-bit timestamp aliasing after 65 s without purge | Open, design 8 (purge every tick) |
| A13 | Low | 3-tick heartbeat (60 ms) against preemption | Open, design 6.5 |
| A14 | Low | Arithmetic of section 4.3 | Open (R23) |
| A15 | Low | Thread stacks not budgeted | Open, design 4.3 |
| A16 | Low | Limit scope text | Open (R12) |
| A17 | Low | `fx.off` ordering within a run | Open, design 6.3 and annex 9 |

## Outcome
- **Readiness: NO-GO** for steps 1 and 2 (R1 to R5 and R7 among others). Antagonistic: six High findings, all open.
- **Owner answers recorded** in `docs/journal/2026-12-19-plan-30-readiness-decisions.md`: poll `state` output, paired flash reading, build in place, push staleness in every set.
- **Not done:** no revision of the design or annex after these findings; no re-review. The third reviewer returned no report and is not counted.
- **Not claimed:** any GO. Nothing in this round is approved.
