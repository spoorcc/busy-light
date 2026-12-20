# Review Record RV-040

- **Subject:** `docs/architecture/flow-engine-detailed-design.md` (revision 1 as reviewed; revision 2 after resolution) and the diagram `docs/diagrams/plantuml/sw-flow-event-tick-sequence.puml`
- **Type:** Design (detailed design of ARCH-020, plan 30 increment 1a)
- **Date:** 2026-12-19  **Reviewer(s):** two stateless subagents: (1) comprehension and implementation readiness; (2) antagonistic (concurrency, flash safety, hostile input, memory and time, failure paths)
- **Independent?** no for the author (the assistant wrote the document). The reviewers had no conversation context. No owner review has happened. This record is not an approval. The original reports are not stored; this table is the record. Reviewer 2 did not read plan 30 in full.

"Fixed" means the design text changed in revision 2. "Owner" means a decision that changes an Approved or normative text; the design carries it as **[P]** or as an open item. IDs in the form F-nn are findings of the document (its section 2).

## Findings
| # | Severity | Finding (short) | Resolution | Status |
|---|----------|-----------------|------------|--------|
| A1 | Critical | Lock miss fails open: a hung flow thread that holds the lock leaves a frozen green; the heartbeat is read under the same lock | Lock-free atomic heartbeat and fault word; [3] misses or frozen heartbeat give rank 3 (6.5, 9, 10; T28) | Fixed |
| A2 | High | `load` rebuilds tables without the lock; plain-index source ids can land on another node | Load generation in the id, checked and changed under the lock (6.1, 6.2; T34) | Fixed |
| A3 | High | A failure during an in-place rebuild leaves a half-built image | `_begin` and `_add` only stage and check; `_commit` marks "not loaded" and sets `load_failed` on failure (6.1; T35) | Fixed |
| A4 | Medium | Render under the lock contradicts "lock held for microseconds" | The flow thread renders and publishes a 440-byte block; the mux only copies (6.5) | Fixed, **[P]** plan 5.3 change, owner to confirm |
| A5 | Medium | Effects and status published in separate sections; commands of a faulted flow still applied | One publish section; commands of a faulted flow discarded (6.3 steps 4 and 6) | Fixed |
| A6 | Medium | Events first, then values; `state` and `level` of one source evaluated in separate passes | One run-list entry per value source (6.3 step 1; annex change listed) | Fixed |
| A7 | Medium | Wall-clock cost counter makes a preemption a permanent fault; budgets are not enforced | Thread execution time; limits stated as detected after the fact; spike T13 sets the real bound (6.3 step 5) | Fixed in text; numbers open (spike) |
| A8 | Low | First heartbeat value and long load counted as missed ticks | Heartbeat 1 at commit; `loading` atomic suspends the count (6.5) | Fixed |
| B1 | High | Luminance on gamma-coded values; threshold is not 10 % relative luminance | F13; Q-D analysis; linearisation table proposed | **Open (owner, annex 10)** |
| B2 | High | Region averages miss a single moving LED | F14; Q-D analysis; per-LED check proposed | **Open (owner, annex 10)** |
| B3 | Medium | After a non-holdable frame the held output may be a stale indication | Bounded by the 1000 ms window, stated and tested (8; T33) | Fixed (accepted, bounded) |
| B4 | Medium | Reference taken from the candidate while the old frame is held | Reference held with the frame (8, 9; T39) | Fixed |
| B5 | Medium | Timestamp ring of 8 only valid while the change limit is 7 or less | Static assert (4.1, 8) | Fixed |
| B6 | Low | Old timestamps can look recent after 2^32 ms while holding | Live detectors purged on every call (8; T39) | Fixed |
| B7 | Low | Fade origin from the composed frame, not the held output | Noted; the origin follows what the effect layer composed (annex 9) | Accepted |
| C1 | Medium | First parser pass cannot know the node type, so cannot choose charsets or bound ranges | Two-phase parser: phase 1 records ranges with a bound on insert, phase 2 decodes (5.1; T36) | Fixed |
| C2 | Medium | Wire range array size wrong (512 B for 2 x 128 ranges) | One offset per wire, re-lexed in phase 2: 256 bytes (5.1) | Fixed |
| C3 | Medium | `in_wire` not recomputed after the canonical sort | Recomputed after step 6 and tested (5.2; T37) | Fixed |
| C4 | Medium | Arena limit checked on pool bytes, not on the decoded size | Checked on decoded size (4.3, F10) | Fixed |
| C5 | Low | Unknown compact tag value has no error | `FLOW_ERR_COMPACT` (5.3) | Fixed (annex change listed) |
| D1 | High | Peak RAM omits text input, export and compact buffers, command buffer, run list | Command buffer, run list, pending text, state names and published frames added to the budget (19.1 KiB); caller buffers declared transient and handed to plan 31; peak with the document alone is 24.0 KiB, at the limit (4.2, 4.3) | Fixed in part; **system peak open (plan 31, spike)** |
| D2 | Low | Table rows do not sum to the stated engine size | Recomputed by compiling the layout (`rt2.c`): engine 15 536 B | Fixed |
| D3 | Medium | 2 ms and 5 ms are detected, not enforced | Stated plainly (6.3 step 5) | Fixed |
| E1 | High | A flow that never loaded has no fault bit; idle looks healthy | `load_failed` forces rank 3 (F20; 9, 10; T35) | Fixed |
| E2 | Medium | Poll or Jenkins glue that hangs never sets error or stale | F15 | **Open (owner, extends SYS-033)** |
| E3 | Low | Periods of indication pulses | Defined in annex 11 (1500 to 3000 ms, 2 changes per period, far below the limit); to be covered by the T6 test of the real patterns | Accepted |
| E4 | Low | Fault latency up to one run plus one mux tick | Stated in the failure table | Fixed |
| R1 | High | Load API needs all documents resident | F16 incremental `begin`/`add`/`commit` | Fixed in design, **[P]** plan 5.2, owner |
| R2 | High | Pool record length is one byte; rows reach 544 bytes | F17, 2-byte length | **[P]** annex 13, owner |
| R3 | High | Parser cannot resolve state names when `states` follows `nodes` | Phase 2 decode after the whole scan; state ids numbered (F18 d) | Fixed in design; annex change listed |
| R4 | High | Text slot can be overwritten while a pass reads it | Text copied into the pending slot and into the text slot at drain (6.2, 6.3) | Fixed |
| R5 | High | R-P wakes consumers on stale outputs of `delay` and `debounce`; event-input nodes without a fired input | R-P limited to nodes that emit; event-input nodes without FIRED do not compute (6.3; T40) | Fixed; annex change listed |
| R6 | High | `src.manual` count unlimited, source table fixed | At most [4] manual nodes (F18 f) | Fixed in design; annex change listed |
| R7 | High | Source error: plan 4.7 says `unknown`, design kept the old value | F19, plan wins | Fixed |
| R8 | High | F4, F5, F7 need annex revision 4 | Section 13 lists the exact edits | **Open (owner)** |
| R9 | Medium | Command buffer, run list, rate windows not budgeted | Added (4.3) | Fixed |
| R10 | Medium | `st.fx.last` does not fit in `union flow_nstate`; union undefined | The last command is held by `flow_fx`; union members listed (4.3, 6.4) | Fixed |
| R11 | Medium | `fx.*` evaluators in step 2 vs plan stubs | Evaluators in `flow_fx.c` (step 3), reached through `fx_eval`, stubbed in step 2 (6.4) | Fixed |
| R12 | Medium | Literal flash count limit stated as 4; it is 3 | Corrected (8) | Fixed |
| R13 | Medium | FIRED clearing in the timer pass | Specified (6.3 step 3) | Fixed |
| R14 | Medium | Initial valid cells of `latch`, `stale`, `hyst` | Listed (6.1 step 5) | Fixed |
| R15 | Medium | `select` type from `cond` | First wired data input (5.2 step 4) | Fixed |
| R16 | Medium | `n_in` meaning | Number of input ports of the type (5.2 step 6) | Fixed |
| R17 | Medium | `src_stale` for timer-only or empty sets | Needs at least one `src.push` node (6.3 step 6) | Fixed; annex change listed |
| R18 | Medium | `priority` 0 to 7 vs 0 to 5 | F18 a: 0 to 7 | **[P]** annex, owner |
| R19 | Medium | Missing error codes and precedence | F18 c; precedence (5.1) | **[P]** annex, owner |
| R20 | Medium | `cmp` of a state with a text needs state names at run time | Per-flow name tables in the image (4.3) | Fixed |
| R21 | Medium | Text-typed `delay`, `debounce`, `latest` have no slot | Text may feed only `cmp` and `map_state` (F18 b) | **[P]** annex, owner |
| R22 | Medium | Engine API gaps (source lookup, fault notification, heartbeat) | `flow_engine_source_info`, `flow_engine_note_load_failure`, heartbeat and fault word in the published block (6.1, 6.3, 6.5) | Fixed |
| R23 | Medium | `fx.level` field use and gradient `enable` false | Specified (6.3 step 4) | Fixed |
| R24 | Medium | Descriptor ids 1-based vs 0-based | Table index plus 1 (3.2) | Fixed |
| R25 to R30 | Low | Rate-window budget; "owning flow" of the push endpoint; end offsets of ranges; assignment of pointer and URL checks; cost-counter call sequence; RAM assert omissions; 167/167 blink has a one-tick margin | Budget and push owner (4.3, 6.2); ranges carry end offsets (5.1); checks assigned to `flow_validate.c` (5.2 step 1); counter sequence fixed (6.3 step 5); assert extended (4.1); margin note: T32 tests 334 ms and one tick either side | Fixed |

## Outcome
- **Comprehension:** the reviewer rebuilt the architecture and intent from the document. Points that needed rereading (lock scope, R-P with timed nodes, doc versus arena versus pool, the two readings of F2) were rewritten in revision 2.
- **Readiness verdict (round 1): NO-GO for steps 1 and 2.** Items R1 to R8 each need a design or owner decision; revision 2 resolves the design ones and lists the owner ones. **Steps 1 and 2 become eligible for a new readiness pass once annex revision 4 and the plan 5.2 and 5.3 changes are approved.** No GO is claimed.
- **Open for the owner:** B1, B2 (with Q-D), E2 (F15), the annex revision 4 list, the plan 5.2 load API and the plan 5.3 render location.
- **Not run:** revision 2 has not been re-reviewed by a goldfish; no code, test or target measurement exists; the system RAM peak of the loading path is not budgeted (plan 31, spike).

## Update of 2026-12-19 (owner answers)
- **Answers** (`docs/journal/2026-12-19-plan-30-detailed-design-decisions.md`): F2 deferred to the Q-D analysis (parameter, both readings tested); F3 observe all frames, hold only flow frames; plan 5.2 and 5.3 changes approved; annex revision 4 drafted; F13 and F14 linearised luminance plus per-LED detectors; F15 all sources (SYS-033 amendment proposed, Draft).
- **Changed:** detailed design revision 3, annex revision 4 (Draft), plan 30 sections 5.2, 5.3 and 4.7, SYS-033 proposed amendment. Findings B1, B2 and E2 are now **drafted in the annex**, not closed: the numbers and the standard stay with the Q-D analysis, and the SYS-033 text waits for the owner.
- **New cost found:** the per-LED detectors raise the resident estimate from 19.1 to 20.2 KiB (margin 3.8 KiB) and the loading peak with one transient document to about 25.1 KiB, above the 24 KiB of SW-015. Open for plan 31 and the spike.
- **Not done:** no goldfish re-review of revision 3 or of annex revision 4. No GO is claimed.
