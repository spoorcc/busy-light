# Flow engine and light composition: detailed design (increment 1a, element ARCH-020)

- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Accept and go"; recorded by the assistant, `docs/journal/2026-12-24-simulator-and-flow-text-approval.md`). Section 8 numbers: Approved (owner, Ben Spoor, 2026-12-24, chat answer "Yes go"; recorded by the assistant, `docs/journal/2026-12-24-flash-limit-and-settings-approval.md`). **Revision 4 (2026-12-24): section 2.2 replaces the parts of this document that it names**. Earlier: revision 3 (revision 2 after goldfish round 1, `docs/reviews/RV-040-flow-detailed-design-goldfish.md`; revision 3 applies the owner answers of `docs/journal/2026-12-19-plan-30-detailed-design-decisions.md` and annex revision 4). Revision 3 has not been re-reviewed. Process step 6 (detailed design). Readiness for steps 1 and 2: the round on revision 3 (RV-043) gave **NO-GO**; no GO is claimed.
- **Date:** 2026-12-19  **Author:** the assistant (Elephant), for the owner Ben Spoor
- **Implements the design of:** `docs/plans/30-flow-programming.md` (Approved), annex `docs/schema/lumnal-flow-1-nodes.md` (revision 5), ADR-0040 (Accepted)
- **Requirements:** SYS-056 to SYS-063, SW-012 to SW-022, SW-011, SW-015 (Approved)
- **Scope:** increment 1a only (pure C that runs on the PC; plan 30 section 1). Increment 1b (network glue, store, page) and increment 2 (editor) are not designed here.
- **Not run:** no code was written and no test was run. The sizes in section 4 and the flash-count result in section 2 (F2) were computed with throw-away programs in the session scratchpad; they are design estimates, not target measurements (spike T13 is not run).

## 1. Purpose and rank of this document

Plan 30 fixes the *what* (node set, formats, limits, rules, signatures). This document fixes the *how* below that level: module boundaries, the memory layout, the algorithms, the locking, the failure paths and the test seams, so that an implementer needs no further design decision.

Order of authority when texts differ: approved requirements, then the annex (normative for formats and arithmetic), then plan 30, then this document. This document **never changes a rule silently**. Where the design needs a rule that the annex or the plan does not give, or where they conflict, the point is a numbered finding in section 2 with a proposed resolution and the person who decides. Design text that depends on a proposed resolution is marked **[P]**. Nothing marked **[P]** is built until the owner has decided. **Revision 3:** the owner answered on 2026-12-19 (section 2.1). The **[P]** marks in the findings table record the proposal as it was made; section 2.1 and section 13 say what was decided and what is still open.

## 2. Findings against plan 30 and the annex

Found while detailing the design. Severity as in the process (Critical, High, Medium, Low). "Owner" means only the owner can decide (it changes an Approved or normative text). "Design" means this document decides it within the freedom the plan leaves.

| # | Sev | Finding | Evidence | Proposed resolution | Decides |
|---|-----|---------|----------|---------------------|---------|
| F1 | High | **RAM budget is not met by the plan's layout.** Plan A-F3 keeps each enabled flow as a `struct flow_doc` (4.6 KB, 18.4 KB for four) and `struct flow_value` is 52 bytes because it embeds a 32-byte text. Value cells for 64 nodes with up to 4 outputs then take up to 13.3 KB. Together about 31.8 KB, against the [24] KiB of SW-015. | `sizeof` of the plan's structs (scratchpad, gcc, 64-bit): `flow_doc` 4612, `flow_value` 52, 64 x 4 x 52 = 13 312. | The engine holds a **runtime image** (section 4): 12-byte cells, text in four shared slots, parameters in one shared arena, no `flow_doc` kept after load. Estimate 20.2 KiB after the per-LED safety detectors of revision 3 (section 4). The `flow_doc` stays as the transient loader and exporter form. No requirement text changes. | Design |
| F2 | High (safety) | **The flash count is ambiguous and the literal reading contradicts the validator.** Annex 10: "A flash is two consecutive changes. Count the flashes whose second change is less than 1000 ms old". If consecutive pairs overlap, a 2 Hz blink counts 4 flashes (held) and the 3 Hz minimum that the validator accepts (`on_ms + off_ms` >= 334) counts 6. If a flash is a pair of opposing changes, 3 Hz counts 3 and passes at the limit. | Model of annex 10 for one region at 20 ms ticks (scratchpad `flash.py`): 500/500 ms gives 2 (overlapping) or 1 (paired); 250/250 gives 4 or 2; 167/167 gives 6 or 3; 100/100 gives 10 or 5. | **[P]** Define: flashes = `ceil(changes in the last 1000 ms / 2)`; the stage holds a candidate that would make that number exceed [3] (that is, a 7th change inside the window; the literal reading allows 3 changes). The swing detector alternates direction by construction, so changes pair as opposing. This matches the validator minimum of 334 ms and the preset `failure` (1 Hz). One normative sentence is added to annex 10 and to SYS-057. This is part of the open photosensitivity analysis. | Owner (Q-D) |
| F3 | High (safety) | **Device indications bypass the detectors.** SYS-057 says the *device* shall not output more than [3] flashes, "whatever the flows are". Plan 5.3 filters only the flow frame, then lets `frame_mux` choose a device frame. A switch between a flow frame and a device frame (Wi-Fi flapping between `DP_CONNECTING` and the flow output; the user pressing the button) is a change that no detector sees, so flow plus device frames can exceed the limit although each stream is compliant. Pattern changes are not bounded by this design. | Plan 4.4 and 5.3; SYS-057 statement; SYS-018 patterns are Draft and change with connection state. | **[P]** `frame_mux` chooses the candidate first, then passes **every** candidate through `flow_safety_filter` with a flag `holdable` (true for the flow frame and the idle frame, false for device off and device patterns, fault, error and stale). A non-holdable frame always passes but is observed, so the next flow frame is held if the combined sequence would exceed the limit. A real device pattern that flashes by itself is a defect of the pattern and is caught by the T6 test of the real patterns. Changes plan 5.3 order and annex 10 last paragraph. | Owner |
| F4 | Medium | **The compact pool cannot be decoded before types are known.** Annex 13 encodes each element "as its type", but the type of the keys of `map_state` rows and of the `cmp` constant comes from the wire into `in` or `a`, which exists only after type inference, which needs the decoded graph. | Annex 3 and 8: `map_state` input is number, text or bool; `cmp.value` takes the type of `a`. | **[P]** One tag byte per `map_state` row key and per `cmp.value`: 0 number (4 bytes), 1 text (length byte and text), 2 bool (1 byte). A text tag that meets a state-typed input is resolved to a state id by name at validation (`_STATE_NAME` when unknown). All other elements keep their implied type. | Owner (annex rev 4) |
| F5 | Medium | **Text to compact to text is not byte-identical for colours.** The annex writes a parameter "exactly as present", but the compact form stores a colour as kind and r, g, b, so `"green"` and `"#00ff00"` are the same stored value. A flow loaded from the store then exports differently from the same flow parsed from text. | Annex 2 and 13; T11 requires byte-identical repeat export. | **[P]** Canonical colour spelling: the table name of the first table entry (order of annex 4) with equal rgb, else `#rrggbb`; `none` stays `none`. "Exactly as present" is limited to which parameters are present (no default is added or removed). | Owner (annex rev 4) |
| F6 | Medium | **SW-012 asks for an offset that the validator cannot know.** `flow_validate` takes only the document, which holds no pointer into the text, so a semantic error (fan-in, cycle, type) has no text offset. | Plan 5.2 `struct flow_error`, SW-012 statement. | Each node and wire records `uint16_t src_off`, the byte offset of its object in the text (text is at most 16 KiB, so 16 bits suffice). Semantic errors report the offset of the node or wire at fault. For a compact import the offset is the byte offset in the compact form. Costs 384 bytes in the transient document. | Design |
| F7 | Medium | **No error codes for a bad compact form.** `flow_import_compact` checks magic, reserved bytes, length, CRC and schema number, but annex 12 lists only text errors. SW-017 needs a *newer schema* to be told apart (disable, do not rewrite). | Plan 5.2 `flow_import_compact`, SW-017. | **[P]** Add `FLOW_ERR_COMPACT` (magic, reserved, length), `FLOW_ERR_CRC` and `FLOW_ERR_NEWER` (schema number above the one this image knows). Compact errors are tested by constructed byte vectors, not by corpus text files. | Owner (annex rev 4) |
| F8 | Medium | **Source ids for the push endpoint are undefined.** Plan 5.2: "source ids in node order"; plan 5.2 last paragraph: one push endpoint delivers each value to every `src.push` node. With one id per node the glue (1b) would have to call `post` once per push node. | Plan 5.2. | **Design:** all `src.push` nodes share **source id 0** (the endpoint). Then one `flow_engine_post(0, port, value)` reaches every `src.push` node. Poll, Jenkins and manual nodes get one id each, in global node order. | Design |
| F9 | Low | **The propagation rule for unchanged outputs is implicit.** `stale` restarts on every input and `delay` re-arms on an equal value, so a computed node must trigger its consumers even when its output equals the old one. Annex 6.1 says "runs every node downstream ... once" but does not say this for ordinary nodes. | Annex 6.1 and 8. | **Design rule R-P (section 6.3):** a node that computes triggers its consumers; a node that does not compute (an input invalid) does not. Equal values are absorbed by the effect rule 2 and by `debounce`/`edge`, not by the engine. | Design (annex gets one clarifying sentence) |
| F10 | Low | **A per-flow pool limit does not bound the sum.** Plan: pool <= [2048] bytes per flow, [4] enabled flows, so 8192 bytes; no sum check exists. | Annex 8 limits, plan 4.4. | Arena of [6144] bytes (Kconfig `LUMNAL_FLOW_ARENA_MAX`), checked on the **decoded** size (aligned, rows expanded), not on pool bytes. The set accumulator (F16) rejects a set above it with the existing `FLOW_ERR_LIMIT_POOL`. | Design (new Kconfig value, annex limits line) |
| F11 | Low | **Index widths are hard-wired.** The compact form uses 1-byte node and wire indices with `0xFF` as "unwired" and `faulted_flows` has one bit per flow in a byte; a Kconfig change of the limits can silently overflow them. | Annex 13, plan 5.2 `struct flow_status`. | Kconfig ranges (`LUMNAL_FLOW_NODES_MAX` 1..254, `WIRES_MAX` 1..254, `FLOWS_ENABLED_MAX` 1..8) and `_Static_assert` in `flow_config.h`. | Design |
| F13 | High (safety) | **The luminance signal is computed on gamma-coded values.** Annex 10 weights the 8-bit codes and takes 10 % of 255 (26 codes) as the threshold. That is not relative luminance: a step 230 to 255 (about 21 % in relative luminance) is below 26 and never counts, while 0 to 26 (about 1 %) counts. Found by review. | Annex 10. | Add to the Q-D analysis. Proposal: linearise through a 256-entry const table (256 bytes of flash) before weighting, and express thresholds on the linear value. | Owner (Q-D) |
| F14 | High (safety) | **Region averages hide a moving single LED.** One bright LED that chases around the ring leaves each region sum constant, so no detector sees a change although every LED flashes locally. Found by review. | Annex 10 region value = mean over the region. | Add to the Q-D analysis. Proposal: add a per-LED check (a LED that changes by the threshold twice inside the window counts toward its region), or an explicit statement of the area rule that excludes this case. | Owner (Q-D) |
| F15 | Medium | **Staleness covers push-only flows only.** A poll or Jenkins source whose glue hangs without calling `post_error` never sets `src_error` or `src_stale`, so the old state stays shown. SYS-010 and SYS-033 are Safety requirements. Found by review. | Annex 6.7. | Propose a per-source age check for every source (no valid post and no `post_error` for the larger of 3 intervals and [5] min gives the stale indication). It extends SYS-033, so it is an owner decision. | Owner |
| F16 | High | **The load API needs all documents at once.** `flow_engine_load(docs, n)` and `flow_set_check(docs, n_stored)` need up to 4 (or 8) documents of 5 KB resident together, which contradicts the single transient document of 4.2. Found by review. | Plan 5.2. | **[P]** Incremental form: `flow_engine_load_begin(e, now)`, `flow_engine_load_add(e, doc)` (one document at a time; accumulates node, wire, poll, effect, arena and flow counts and fails on the first limit), `flow_engine_load_commit(e)`. `flow_set_check` becomes the accumulator `flow_set_add(acc, doc)` / `flow_set_end(acc)` used by it. Plan 5.2 text changes. | Owner (plan 5.2 is Approved) |
| F17 | High | **Pool record length is one byte.** A `rows` record with 16 text keys can reach 16 x 34 = 544 bytes. Found by review. | Annex 13. | **[P]** Pool record: parameter id (1), length (2, little-endian), value bytes. Annex 13 edit. | Owner (annex rev 4) |
| F18 | Medium | **Several rules are missing or contradictory in the annex.** (a) `priority` is 0 to 7 in the parameter table and 0 to 5 "in user flows" in the limits line. (b) Text values may feed `delay`, `debounce`, `latest` and `select`, but only `cmp` and `map_state` can use them. (c) No code for a wrong JSON type of a parameter, a missing required top-level key or a malformed wire pair. (d) State id numbering is not stated. (e) Descriptor ids are 1-based in the annex and indices of `flow_node_desc[]` are 0-based. (f) No limit for `src.manual` nodes. Found by review. | Annex 3, 8, 12, 13. | **[P]** (a) 0 to 7 (plan 4.1 says no reservation). (b) Text may feed only `cmp` and `map_state` (`_TYPE` otherwise). (c) Wrong JSON type: `_TYPE`; missing or empty required top-level key: `_SCHEMA`; malformed wire pair or string without a dot: `_SYNTAX`. (d) Built-in ids 0 to 5 in the order of annex 1 (`unknown`, `building`, `success`, `unstable`, `failure`, `aborted`), user states 6 and up in declaration order. (e) The compact id is the table index plus 1. (f) At most [4] `src.manual` nodes over all enabled flows, error `_LIMIT_NODES`. | Owner (annex rev 4) |
| F19 | Medium | **A source error must show as `unknown`, not hold the old value.** Plan 4.7 says the source node outputs `unknown`; the first draft of 6.2 and section 10 kept the old value. Found by review. | Plan 4.7. | Plan wins: when a source enters `in_error` the engine sets its `state` cell to valid `unknown` and runs a pass, so the flow itself also stops showing the old state (on top of the engine's rank 4 indication). | Design |
| F20 | Medium | **A lost load must be visible.** A flow that failed to load has no fault bit, so if every flow fails the device shows the idle pattern, which looks healthy. Found by review. | Section 10 first row. | `flow_status.load_failed` (set by a failed `load_commit` or by the glue through `flow_engine_note_load_failure`) forces rank 3 until the next successful load. | Design |
| F12 | Low | **The reference frame counts hidden effects.** Plan 4.4: the reference is the per-LED maximum of the peaks of *all active effects that cover the LED*. A white gradient at priority 0 fully hidden under a green solid at priority 3 still raises the reference, so the limiter dims the visible green. | Plan 4.4, SW-011 criteria 2 and 10. | Keep (it is safe and keeps the scale constant when the top effect ends and the lower one shows). Record it in the user documentation limits and in T16 as a known consequence. | Design (noted) |

### 2.1 Owner answers of 2026-12-19 (recorded in `docs/journal/2026-12-19-plan-30-detailed-design-decisions.md`)

| Finding | Answer | Effect in this revision |
|---------|--------|-------------------------|
| F2 | Deferred to the Q-D analysis | The maximum change count is a parameter (6 paired, 3 literal); both are tested (T32); step 3 stays blocked |
| F3 | Observe all frames, hold only flow frames | Section 8 and 9 as written; annex 10 revision 4 |
| F16 and the render location (6.5) | Approved | Plan 30 sections 5.2 and 5.3 changed; sections 4 and 6 as written |
| F4, F5, F7, F17, F18 | Draft annex revision 4 | Done: `docs/schema/lumnal-flow-1-nodes.md` revision 4 (Draft; the owner approves its text) |
| F13, F14 | Linearise plus per-LED check | Section 8; annex 10; RAM and flash cost in 4.3; numbers still with the Q-D analysis |
| F15 | All sources | Annex 6.7 (b); SYS-033 amendment proposed (Draft); section 6.2 and 10 |

Findings F2, F3, F13 and F14 are safety findings and block step 3 together with the open analysis of Q-D. F4, F5, F7, F17 and F18 need annex revision 4; F16 needs a change of plan 5.2. None of the findings changes an Approved requirement text. F2 may change the bracketed numbers of SYS-057, which the requirement already says the analysis confirms or changes.

### 2.2 Revision 4: resolutions of RV-041 and RV-043 for steps 1, 2 and 5

Where this table and a later section differ, **this table wins**. "Owner" marks an answer of `docs/journal/2026-12-19-plan-30-readiness-decisions.md`. The other rows are design decisions of the assistant; the owner can override each one.

| # | Replaces | Resolution | Source |
|---|----------|------------|--------|
| D1 | 4.2, 6.1, 10 | **Build in place, one image.** `_begin` stops all effects and the running image. `_add` checks one document against the set limits and builds its nodes, cells and parameters directly into the image. `_commit` builds the consumer index and the source table and runs the initial pass. A failure at any point leaves no flow running, sets `load_failed`, and shows rank 3. The glue reads each document from its stored compact form into one transient `flow_doc`. The signatures of plan 5.2 stay; its comment "a failure leaves the running image unchanged" no longer holds | Owner |
| D2 | 6.2, annex 6.7 | Push staleness applies to every set with a `src.push` node | Owner |
| D3 | annex 8 | `src.poll` gets the output `state`, last in port order. It follows the posted text when that names a state, else `unknown` | Owner; the "names a state" rule is the assistant's reading |
| D4 | 6.3, 6.5 | The engine does not render. The flow thread calls `flow_engine_run`, then `flow_fx_render`, then publishes. The engine knows no type of `flow_fx.h` | RV-043 |
| D5 | 6.3 step 4, 6.4 | **Effect port.** `flow_engine_config.fx` is a small table with `run(user, act, now)` and `stop_all(user)`. An activation holds node index, type, flow, decoded parameters and a copy of the input cells. The engine keeps one ordered list of at most [16] activations per run, `fx.off` included; there is no mask. Step 3 turns an activation into a `struct flow_fx_cmd` | RV-043, A17 |
| D6 | 6.3 step 5 | One pass covers one flow. The counter is read at the start of a run and after each pass. Annex 6 rule 8 says which flow is faulted | RV-043 |
| D7 | 6.4 | An evaluator returns one of three results: not computed, computed and held, computed and emitted. Only the last one wakes consumers | RV-041 R3 |
| D8 | 6.2 | `post_error` writes only the inbox. The drain sets `ok`, `state` and `error` in the flow thread | RV-041 R6 |
| D9 | 5.1 | The parser keeps the text offset of each node and reads the node again in the second phase. No table of parameter ranges exists | RV-043 |
| D10 | 5.2 | The parser checks the presence of top-level keys and resolves port names. The document cannot show either. Annex 12 gives the one precedence list | RV-043 |
| D11 | 3.1, 5.2 | `flow_validate` uses `flow_hosts` for the URL. `flow_hosts` moves to step 1 and the CLI links it | RV-043 |
| D12 | 4.1 | Step 2 asserts the size of the engine plus a fixed reserve of [5168] bytes (the other rows of 4.3) against `LUMNAL_FLOW_RAM_MAX`. Step 4 replaces the reserve by the real sizes | RV-041 R14 |
| D13 | 4.3 | Arena record of a node: one 32-bit word per parameter in table order. An integer, boolean or enum is the value or its default. Any other kind is the arena offset of `length (2), bytes`, padded to 4, or 0 when absent | RV-041 R2 |
| D14 | 5.2 | Per-flow limits are the set limits applied to one flow. `flow_validate` runs `flow_set_add` on an empty accumulator. `flow_set_end` has no work left and is not built | RV-041 R12 |
| D15 | plan 5.1 | The CLI takes several files and then checks them as one set, and `--compact` reads the stored form. So every code of annex 12 has a corpus file, as SW-012 asks | RV-043 |
| D16 | plan 5.1 | `flow_cred_match(slot, scheme, authority)` of plan 5.2 stands, and `flow_host_refused` also refuses 0.0.0.0/8, reserved addresses and broadcast | RV-043 |
| D17 | F17, 4.3 | A `rows` record has at most 561 bytes | RV-043 |
| D18 | 4.3, 6.1, 6.3 | **No consumer index and no dirty bits.** A pass goes once over the nodes of one flow in topological order. A node runs when one of its input cells was emitted in this pass. The result is the same and the tables are not needed. `struct flow_engine` has 12 216 bytes on the 64-bit host | Built in step 2 |
| D19 | 6.2, plan 5.2 | `flow_engine_post` takes an array of posts, and all of them are seen in one pass. With one call per port, a run between the calls would show `unknown` for one tick, because a `value` alone gives the state `unknown` | Built in step 2 |
| D20 | 6.2 | The number of a user-named state is different in each flow. A post to a `state` port therefore takes a built-in state by number, or any state by name. A flow that does not know the name gets `unknown` | Built in step 2 |
| D21 | 6.1 step 4 | Index 0 of the source table is always kept for the push endpoint. The glue reads all indices and skips the ones that return `-ENOENT` | Built in step 2 |
| D22 | 6.2, 6.3 step 1 | The run copies one inbox entry at a time under the lock, so there is no second list. A post that arrives during a run can be handled in that run. The events are counted at the start, so a run always ends | Built in step 2 |
| D23 | T4 | The check for heap calls is a script test on the symbols of the object files (`test_the_flow_modules_use_no_heap`). It also covers paths that no test runs | Built in step 2 |
| D24 | Plan 30 4.6 | The files in `sw/app/src/flow/presets/` are the content of the presets: a proposal of the assistant that the owner approved on 2026-12-24. `default-status` and `jenkins-build` have one `map_colour` and one effect for each state of annex 11a. White 20 % is the colour `#333333`. The turn time, the tail, the pulse and the 10 s of `blink-on-failure` have no source in a requirement | Built in step 5, RV-043 finding 11 |
| D25 | 8, annex 10 r6 | The flash numbers of the analysis: ratio 9/8, floor 66 of 65535, 6 changes, 16-bit table (512 bytes). They are constants in `flow_config.h` and not Kconfig options, so no build can weaken them | Owner approval, 2026-12-24 |
| D26 | 7 | `flow_fx` implements the effect port of the engine directly (`flow_fx_run`). There is no `flow_fx_apply` with a command struct. A slot belongs to a node and stays used after the end of its effect, so that an equal value does not start it again (annex 9, rule 2). `flow_fx_set_index_map` is not built: the logical order is the data order of the board | Built in step 3 |
| D27 | 7 | `flow_fx_render` returns true when an effect covers an LED. This replaces `flow_fx_any_opaque` and the "frame differs" result; the mux compares frames | Built in step 3 |
| D28 | 8 | `flow_safety_filter(s, now, holdable, in)` leaves the frame and its reference in `s->out`. On a hold nothing is fed to the detectors: the LEDs do not change (RV-041 A2) | Built in step 3 |
| D29 | 8 | Times are 16 bits for all 80 detectors. A gap of 1000 ms or more between two calls drops all changes, so an old time cannot come back (RV-041 A12) | Built in step 3 |
| D30 | 8 | A flow frame after a device indication can be held, for at most 1000 ms. The alternative "never hold across a change of rank" would let a flapping source break the limit (RV-041 A9) | Built in step 3 |
| D31 | 8 | A change has the time at which the step is reached. A light that moves in two steps reaches a larger step later. So a meter with a larger step can see 7 changes in one second, and never 8 (analysis, section 6). The alternative, the time of the peak, gives 6 for every meter, but it holds a pulse of 360 ms, which the owner approved | Assistant, step 3 |
| D32 | 4.1, D12 | The reserve is gone. `flow_thread.c` checks the real sizes and the stack of the thread against `LUMNAL_FLOW_RAM_MAX` | Built in step 4 |
| D33 | 6.5, 9 | A flow thread without a heartbeat for [200] ms gives the fault indication, not after 3 ticks (60 ms), so a short burst of other threads does not show a fault (RV-041 A13). A load may take [1000] ms (A4). Three ticks without the lock still give the fault | Assistant, step 4 |
| D34 | 9 | After a miss of the lock the mux works on with its last copy of the block, so device off and the indications do not wait for the flow thread | Assistant, step 4 |
| D35 | 9, table | The pulses of fault, error and stale have a reference (their peak). Without it the limiter makes the pulse flat at a small budget | Assistant, step 4 |
| D36 | Annex 11, idle | The dark phase of `fx.blink` counts as shown. By the text of the annex, the idle light of the centre showed between two flashes of `failure`. **This changes an approved rule; the owner has not confirmed it** | Proposed, step 4 |
| D37 | 9 | Before the first block of the flow thread the LEDs are dark and not idle, so that the first light is `unknown` (SYS-061) | Built in step 4 |
| D38 | 5.3 | A test frame of the simulation panel replaces the block of the flow thread, so it passes the flash stage and the limiter like a flow | Built in step 4 |

**Open (found in step 4, owner decision needed):** with the default USB source the limiter leaves 3.2 mA for the light. A ring of two or three colours then goes **dark**: the fault, the stale source, and the states `unknown`, `unstable` and `aborted`. The source error shows as red. The test `test_indications_on_the_default_source` records this. A user cannot see the difference between a fault and a device that is off.

## 3. Module architecture

```mermaid
flowchart BT
  cfg[flow_config.h<br/>flow_types.h<br/>flow_desc.c]
  parse[flow_parse] --> cfg
  val[flow_validate] --> cfg
  exp[flow_export] --> cfg
  eng[flow_engine<br/>flow_nodes_logic] --> cfg
  fx[flow_fx] --> rgb[led_rgb.h]
  saf[flow_safety] --> rgb
  host[flow_hosts<br/>flow_credentials]
  mux[frame_mux] --> eng
  mux --> fx
  mux --> saf
  mux --> lo[led_out]
  thr[flow_thread<br/>Zephyr glue] --> eng
  thr --> mux
```

*Figure: include direction (an arrow means "includes"). Pure modules have no Zephyr include. `flow_thread.c` and `main.c` are the only Zephyr files of the feature. Only `frame_mux` reaches `led_out`.*

### 3.1 Dependency rules (checked, not only written)

| Rule | Check |
|------|-------|
| Files under `sw/app/src/flow/` include no Zephyr header, no `led_out.h`, no `led_driver.h` | `check_led_choke_point.py` new rule (plan 5.1) and the host compile of `ci_sw.sh` (`-fsyntax-only` without Zephyr include paths) |
| `flow_parse`, `flow_validate`, `flow_export` do not include `flow_engine.h`, `flow_fx.h` or `flow_safety.h` | CMake: the CLI links only these three plus `flow_desc.c`; a link error is the check |
| `flow_engine` does not include `flow_fx.h` beyond `struct flow_fx_cmd` and the three calls `apply`, `stop_node`, `stop_all` (a port, plan 5.2) | Tests build the engine with a fake effect sink |
| Only `frame_mux.c` names `led_out_submit` and `led_out_set_reference` | Plan 5.1 rule with negative tests |
| No `malloc`, `calloc`, `realloc`, `free`, no recursion, no `float` in `flow/` | clang-tidy (`bugprone-*`, `misc-no-recursion`) and the `--wrap` test of T4; a grep check for `float|double` is added to the MISRA subset script list |

### 3.2 One descriptor table (`flow_desc.c`)

Parser, validator, canonical writer, compact writer and reader, the engine's decoder and the import summary all need the same facts about each node type: name, ports (name, type or type rule, default, optional), parameters (name, kind, required or default, range). Writing them in six places is how a rule drifts. The design has **one const table**, `flow_node_desc[]`, in annex section 8 order, with `struct flow_port_desc` and `struct flow_param_desc` (kind: int, bool, enum, text, colour, rows, stops; `lo`, `hi`, `dflt`, `required`, enum name list). The ids of annex 13 are the table index plus 1 (F18 e), so the compact form follows the table by construction.

| Alternative | Why not |
|-------------|---------|
| Generate the C table from the annex Markdown with a script | The annex is prose with bracketed Kconfig values; a Markdown parser becomes a second place that can be wrong |
| Several small per-module tables | The drift this design removes |
| **One hand-written C table plus `scripts/check_flow_annex.py`** that reads the annex table (names, port order, parameter order, count) and compares it with a dump of `flow_node_desc[]` from the host CLI (`flow_validate_cli --dump-desc`) | Chosen. A change of the annex or the table alone fails CI. The script has its own negative test (T25 family) |

`--dump-desc` is an addition to the CLI contract of plan 5.1 (a fourth mode, exit 0, one line per node and parameter). It is read-only and is covered by the CLI test.

## 4. Memory design

### 4.1 Rules

All storage is static and sized by `flow_config.h` (Kconfig values with `#ifndef` fallbacks). No heap. The default sizes below are the bracketed values of plan 4.4 and annex 8. `flow_config.h` carries `_Static_assert` for F11 and for `sizeof(struct flow_engine) + sizeof(struct flow_fx_ctx) + sizeof(struct flow_safety) + 2 * sizeof(struct flow_pub) + 3 frame buffers <= LUMNAL_FLOW_RAM_MAX` ([24] KiB, SW-015); a second assert requires the safety timestamp ring to be larger than `FLOW_SAFETY_MAX_CHANGES`. The same assert runs in the host build, so the budget is checked on every CI run; the target figure still needs the spike.

### 4.2 Transient forms (loader and exporter only)

`struct flow_doc` is as in plan 5.2, with two additions: `uint16_t src_off` in `struct flow_node` and `struct flow_wire` (F6) and the pool record order of 5.3. Size about 4.6 KB plus 384 bytes. **One** instance exists at a time per loading thread (a caller-owned workspace). Documents are added to the engine one at a time (F16), so the set never needs two. After `flow_engine_load_commit` the document is discarded: the stored compact form is the master. **What counts against SW-015:** the resident engine, effects, safety and frame buffers of 4.3. The caller's text buffer (up to 16 KiB for an import), the document, and the export and compact buffers are **transient and belong to the loading path (plan 31)**; their sum is a system RAM peak that plan 31 and the spike must budget. They are not hidden: with the document alone the peak is 20.2 + 4.9 = 25.1 KiB, **above the 24 KiB** that SW-015 states for the resident engine. The loading path (plan 31) therefore has to run when the stored form is read in pieces, or the budget has to be restated by the owner after the spike. This is an open item, not a closed one.

### 4.3 Runtime image (steady state)

```c
struct flow_cell {            /* 12 bytes: one output port value */
	uint8_t  type;        /* enum flow_type */
	uint8_t  flags;       /* VALID, TRANSPARENT (colour none), FIRED (event, this pass only) */
	uint16_t aux;         /* text slot index when type is TEXT */
	uint32_t produced_ms;
	int32_t  v;           /* number, bool, state id, event count; colour as 0x00RRGGBB */
};
struct flow_rt_node {         /* 48 bytes */
	uint8_t  type, flow, n_in, flags;
	uint16_t in_cell[3];      /* cell index or 0xFFFF */
	uint16_t out_cell;        /* first output cell; one cell per output port, consecutive */
	uint16_t par_off, par_len;/* decoded parameters in the arena */
	union flow_nstate st;     /* 32 bytes: delay, debounce, stale, timer, edge, latch/hyst bit, fx handle */
};
```

| Part | Size at the defaults | Notes |
|------|----------------------|-------|
| `rt_node[64]` | 3 072 B | one table over **all** enabled flows, flows in load order, each flow in canonical (topological) order, so one linear scan is a valid evaluation order |
| `cell[256]` | 3 072 B | 64 nodes x at most 4 output ports (`src.poll`); a node's cells are consecutive; a text value is a slot index in `aux` |
| `arena[6144]` | 6 144 B | decoded parameters of all enabled flows (F10); `rows`, `stops`, text constants, URL; read-only after load |
| consumer index: `first_edge[257]` (u16) + `edge_to[128]` (u8) | 642 B | for each cell the list of consuming nodes, built at load from the wires |
| source table `[16]`, value slots `[14]` (each with a 33-byte text buffer, 52 B), event queue `[16]` | 192 + 728 + 128 B | section 6.2 |
| text slots `[4]` x 33 B and per-flow state-name tables `[4]` x 8 x 17 B | 132 + 544 B | text only from `src.poll`; names let `cmp` compare a state with a text (annex 3) |
| effect command buffer `[16]` x 44 B, `fx.off` mask (u32), run list `[30]` | 704 + 4 + about 120 B | section 6.3 |
| dirty bitmap, rate windows, load generation, counters | about 130 B | |
| **`struct flow_engine`** | **15 536 B** | computed by compiling the layout (scratchpad `rt2.c`, `-std=c11 -Wall -Wextra -Wconversion`) |
| `struct flow_fx_ctx` (16 slots x (52 + 96 B fade origin), last frame, index map) | 2 452 B | per-LED origin for `fx.fade` (zone up to 32 LEDs); private to the flow thread (6.5) |
| 1 x `struct flow_safety` (8 region detectors with 32-bit timestamps, 72 per-LED detectors with 16-bit timestamps, previous output and reference frames) | 1 952 B | no second copy: a detector is tried on a temporary copy of itself (8) |
| 2 x `struct flow_pub` (published composed frame and reference, 36 LEDs, sequence) | 440 B | section 6.5 |
| three mux frame buffers (candidate, output, previous), 36 LEDs | 324 B | |
| **Total steady state** | **about 20.2 KiB** | margin to [24] KiB: 3.8 KiB (16 %). Computed (`s.c`, `rt2.c`), not measured. The 25 % margin of SYS-026 is about flash, not this figure. Flash adds the 256-byte `lin[]` table |
| Peak while loading | steady + about 5 KB | the transient `flow_doc`: about 25.1 KiB, **over** 24 KiB; see 4.2 |

The decoded parameter form (arena) is little-endian, aligned to 4 bytes per record and fixed per node type by `flow_desc.c`, so the node evaluators read typed fields by offset and never parse the pool at run time. **The arena limit is checked on the decoded size** (computed per node from the descriptor: aligned fields, rows expanded, text with its length), not on pool bytes. `union flow_nstate` (32 bytes) holds, by node type: `delay` (due, held cell), `debounce` (candidate, since, last output), `stale` and `src.timer` (due, flags), `edge`, `latch` and `hyst` (two bits) and `fx` (effect slot index only; the last command is held by `flow_fx`).

## 5. Parser, validator and export

### 5.1 Parser (`flow_parse`)

One forward pass over the bytes, no recursion, no allocation, O(n) for n <= 16 KiB.

- **Lexer.** Reads one byte at a time into a token: `{ } [ ] : ,`, string, integer, `true`, `false`. A string is checked as it is read: backslash gives `_SYNTAX`; a byte >= 0x80 is decoded as UTF-8 (overlong, surrogate, and truncated forms give `_UTF8`); any other byte outside the charset of annex 1 for that field gives `_CHARSET`. The charset depends on the field, which the state machine knows from the key.
- **Numbers.** Grammar `-?(0|[1-9][0-9]*)`, `-0` rejected, accumulated in `int64_t` with an overflow stop at int32 range (`_NUMBER`).
- **Structure.** An explicit stack of depth [8] (a byte per level: object or array, expecting key, colon, value or comma). Overflow gives `_DEPTH`. Duplicate keys: each object level keeps a bitmask of the keys already seen (the key sets are closed: at most 9 top-level keys, 3 per node, at most about 12 parameters), so the test is one AND and needs no string table.
- **Key resolution.** A key string is matched against the closed key list of the current context (document, node, parameter of the current node type). No match gives `_UNKNOWN_KEY`; a node `type` that is not in `flow_node_desc[]` gives `_UNKNOWN_NODE`. The parser works in **two phases**, because a foreign file may put `type` after `params` and `states` after `nodes`. Phase 1 scans the whole text: syntax, depth, UTF-8, duplicate keys of the closed top-level and node key sets, the top-level `states`, and, for each parameter of a node, a **range of offsets in the text** (key start, value start, value end: 6 bytes) in a fixed `struct raw_param[12]` per node on the stack, with the bound checked on insert (a node with more ranges than any node type allows gives `_UNKNOWN_KEY` at once). Phase 2 runs when the whole text is known: it decodes each range with a second lexer run bounded by its end offset, applies the per-parameter charset, range, duplicate-key and enum checks of the parameter table, resolves state names to ids (F18 d) and emits pool records. This is why `flow_parse` needs the whole text in memory (at most 16 KiB) and why no pointer into the text survives the call. **Error precedence:** the first error found wins; phase 1 errors in byte order, then phase 2 errors in node order, then the validator order of 5.2. Corpus file names rely on this (T1).
- **Parameter emission (phase 2).** Decoded parameters are appended to `doc->pool` as records in **parameter-id order** (annex 13), whatever their order in the text. The parameter table of annex 8 (range, required, enum) is applied here for single-value facts; relations between nodes are the validator's.
- **Wires.** `"node.port"` is split at the first `.`; node ids contain no dot. The top-level keys may come in any order, so a wire is first recorded as the offset of its pair in the text (a parse-local `uint16_t[128]`, 256 bytes on the stack) and resolved in phase 2, when all nodes are known: the pair is re-lexed, split at the dot and looked up. An id that is not in `nodes` gives `_UNKNOWN_ID`; a malformed pair (not two strings, no dot) gives `_SYNTAX` (F18 c).
- **Limits** are checked as the counts grow, so an over-limit file stops early with `_LIMIT_*` and a byte offset.
- **Error offset.** The offset of the byte (or, for a semantic error found later, the `src_off` of F6) where the rule broke.

### 5.2 Validator (`flow_validate`) in fixed order

1. **Document and node rules.** Required top-level keys (`_SCHEMA`), unique ids (`_DUP_ID`), per-node required parameters (`_PARAM_MISSING`), unknown state names (`_STATE_NAME`), URL form (`http` or `https`, no userinfo, through `flow_host_normalise`) and the restricted JSON Pointer grammar of ADR-0005 items 2 and 3 (`flow_pointer_check`, a small function in `flow_validate.c`).
2. **Wires.** Both ends exist (`_UNKNOWN_ID`, `_UNKNOWN_PORT`), direction output to input (`_WIRE_DIR`), one wire per input (`_FANIN`) while filling `in_wire[]`.
3. **Topological order** by Kahn's algorithm that takes the smallest id (byte order) among the ready nodes. At most 64 nodes, so the O(n^2) form (scan the ready set each step) costs at most 4 096 comparisons; no heap or queue is needed. Nodes left over give `_CYCLE` with the first remaining node.
4. **Type inference in that order.** Source types are fixed; a polymorphic node (`delay`, `debounce`, `stale`, `latest`, `select`, `cmp`, `map_state`) takes the type of its first wired **data** input (`a` before `b` for `select`, never `cond`), whose producer is already typed because the order is topological. A text value may feed only `cmp` and `map_state` (F18 b). Mismatches give `_TYPE`; `cmp` operand rules give `_CMP_OPERAND`; unwired inputs without a default give `_UNWIRED`. The F4 tag of a `cmp` constant or a `map_state` key is checked against the inferred type; a text that meets a state type is resolved to a state id.
5. **Relations.** `fx.*` zone and priority rules, `on_ms + off_ms` and `period_ms` minimums, duplicate `rows` keys (`_DUP_ROW`), the `[16]` effect-slot and `[4]` poll limits per flow.
6. **Canonical rewrite.** The permutation from step 3 is applied **in place** by cycle-following with one spare `struct flow_node` and two index arrays of 64 bytes on the stack (about 150 bytes in all). Wires are re-indexed and sorted (target index, port order, source index) by an in-place insertion sort (at most 128 wires, 8 192 steps worst case). **After the sort `in_wire[]` and `n_in` are recomputed** from the wire table (`n_in` is the number of input ports of the node type, `in_wire` the wire index or `0xFF`), because step 2 filled them with the old indices; a test compares them with an independent recomputation. The **pool is not moved**: each node keeps its `par_off` and `par_len`, and the writers read a node's records through them. Export order is therefore the node order, and the compact writer emits pool bytes in canonical node order with `params_off` recomputed. This avoids a second 2 KB buffer in the validator. `flow_import_compact` writes the pool in canonical order, so a document that came from the compact form and one that came from text export the same bytes.
7. **Nothing is stored on error:** the validator works on the caller's document; the caller discards it. The cross-flow limits (nodes, wires, poll sources, `src.manual` nodes, effect nodes, the decoded-arena sum of F10 and the number of enabled flows) are checked by the accumulator of F16 (`flow_set_add`, `flow_set_end`), which `flow_engine_load_add` also uses.

### 5.3 Export

- `flow_export_text` walks nodes in order and writes each parameter by its descriptor: integer in decimal, enum by name, colour by the F5 rule, text as stored. It checks the output capacity before every write and returns `-ENOSPC` without a partial result being relied on by the caller.
- `flow_export_compact` writes the header last (length and CRC need the body). The CRC-32 is a table-free bitwise loop (annex 13 polynomial) to keep flash small; it is tested against the standard check value `0xCBF43926` for the nine bytes `123456789`.
- `flow_import_compact` is the stored-data entry point and treats every byte as hostile: magic, reserved zero, length against the buffer, CRC, schema number (`FLOW_ERR_NEWER` if above, F7), every count against its limit **before** any table is read, every index against its table, text fields NUL-terminated within their size, `n_in` and `in_wire` **recomputed from the wire table and compared** with the stored values (a mismatch is `FLOW_ERR_COMPACT`), and rejects any unknown tag byte (F4) or enum value with `FLOW_ERR_COMPACT`, then `flow_validate`. A reader that stops at the first failure and writes nothing outside `*out` is the contract fuzzed by T2.

## 6. Engine

### 6.1 Load

`flow_engine_load_begin`, `_add` (once per enabled flow) and `_commit` (F16) run on the flow thread (or, in tests, the test thread) and never while a pass runs. `_begin` and `_add` only **accumulate and check** (limits, decoded sizes, source counts) into a staging record; they change nothing that the running image uses, so a failure at any point leaves the previous image running. `_commit` takes the lock, clears the inbox, stops all effects, increments the **load generation** and swaps in the new image (steps 2 to 7). If `_commit` fails after a successful `_add` (a defect), the engine is marked **not loaded**, `load_failed` is set (F20) and a half-built image is never evaluated.

1. The set limits were checked by `_add`; the sizes of every table are known now.
2. Build `rt_node[]` and the cell table: for each flow in order, each node in canonical order, decode parameters into the arena (typed, aligned), allocate output cells, resolve each wired input to a cell index through the node's `in_wire` and the wire table.
3. Build the consumer index (counting sort by source cell).
4. Build the **source table**: index 0 is the push endpoint if any `src.push` node exists (F8); then one entry per `src.poll`, `src.jenkins` and `src.manual` node in global node order (at most 1 + 4 + 4 entries, F18 f). The **source id** given to the glue is `(load generation << 8) | index`. `src.timer` has no id (the engine owns its due time). The glue lists the table with `flow_engine_source_info(e, index, &info)` (kind, flow, node id, port count) after each commit and does not guess ids.
5. Set every source `state` cell valid `unknown` with `produced_ms = now_ms`; every other cell invalid **except** the cells with a valid initial output (annex 6.4): the `latch` output and the `stale` output (valid, false); `hyst` stays invalid until its first input; arm `src.timer` (`now + interval`) and `stale` (`now + after_ms`); clear every `FIRED` flag.
6. **Initial pass** (annex 6.0): mark all nodes dirty and run the evaluation loop once with the rule "a node with no wired input but a default runs". Effects commanded by this pass are applied.
7. Clear the fault state of the loaded flows and `load_failed`; set `load_ms` and `push_last_ms` to `now_ms`.

### 6.2 Inbox: `flow_engine_post` and the queue

Called from other threads. It does **no evaluation**.

- Under the lock: look up the output port. A **value port** (state, level, value, text, ok) has one pending slot (`struct flow_pend`: flag and cell). A new post overwrites an unhandled one and increments `coalesced`. An **event port** (heartbeat, error, manual `out`) appends `(cell, produced_ms)` to the ring of [16]; a full ring sets the flow fault bit for the owning flow, increments `overruns` and returns `-ENOSPC` (never a silent drop, SW-020).
- Rate limit (annex 6.6): a window of 1000 ms per port, [10] posts ([2] for `src.manual`). The window start is the `produced_ms` of the first post; wrap-safe subtraction. An excess post is coalesced (value ports) or dropped from the queue **and counted and reported** through `coalesced` (events), and a log line is written by the glue through the status counters (rate limited by SW-016).
- Value slots exist only for value ports of sources: 2 for push (`state`, `level`) and at most 3 for each of at most 4 poll or Jenkins nodes: 14 in all. The slot of the `text` port carries its own 33-byte buffer; the text is copied into the engine's text slot during the drain (6.3 step 1), so a later post cannot overwrite a text that a pass is reading. An overrun of the event ring caused through the shared push endpoint sets the fault bit of **every** flow that contains a `src.push` node.
- `flow_engine_post_error(source)`: under the lock, increments `fails`, posts the `error` event, and for `src.poll` sets `ok` false through its value slot. Three successive fails set `in_error` (annex 6.7) and, by F19, set the source `state` cell to valid `unknown` and request a pass; any valid value post for that source clears `fails` and `in_error`. Every source entry keeps `last_post_ms` (set by a valid post or by `post_error`, and at load); the push endpoint's value is the input of `src_stale` (a) and each poll or Jenkins entry gives `src_stale` (b), both of annex 6.7 (F15 answered). The test is `(uint32_t)(now - last_post_ms) >= max(3 * interval_ms, [300000])`.
- A post whose id carries another load generation than the current one is refused with `-ENOENT`. The check is under the lock, and `_commit` changes the generation under the same lock, so a post can never land on a different node of a new image.

### 6.3 Evaluation (`flow_engine_run`)

Run on the flow thread every [20] ms. Steps, in this order:

1. **Drain.** Under the lock, move the event ring (in arrival order) and then the pending value slots (in source-table and port order) into a private run list of at most 16 + 14 entries, and clear them. The lock is then released: **evaluation runs without the lock**. The order "events first, then values" is a design choice; the annex fixes only "queued events in arrival order" (6.5). The text of a text slot is copied into the engine's text slot here. A value source contributes **one run-list entry per source**, not per port, so the `state` and `level` of one push or poll are written together and evaluated in one pass (no mixed state).
2. **One pass per run-list entry, in list order.** A pass:
   - writes the entry into its source cell (the push endpoint writes **every** `src.push` node's cell: the single post reaches all of them), clears all `FIRED` flags first, sets `FIRED` for an event;
   - marks the consumers of that cell dirty (index of 6.1);
   - scans `rt_node[]` from the first dirty node upward (a bit scan over the dirty words) and evaluates each dirty node **once**. Rule **R-P (F9):** a node that computes (annex 6.2) **and emits** clears its dirty bit and marks the consumers of its output cells dirty, whether or not the output value changed. A node that does not compute (a wired non-event input is invalid, or an event-input node such as `latch` or `fx.off` with no `FIRED` input) marks nothing. `delay` and `debounce` compute on arrival but emit only when due, so they mark nothing on arrival; their consumers run in the timer pass. Evaluation never goes backwards because the order is topological, so each node runs at most once per pass and a diamond gives no glitch.
3. **Timer pass** (annex 6.5). `FIRED` flags are cleared at the start of the pass and set on the output of each `src.timer` that fires. Every timed node whose `due_ms` has passed (`(uint32_t)(now - due) < 0x80000000`) is collected; nodes that emit mark their consumers dirty; one scan evaluates the union once. A tick has one timer pass.
4. **Effect commands.** An `fx.*` node evaluated in a pass appends a `struct flow_fx_cmd` to a private command buffer of [16] entries (one per effect node; a later command of the same node in the same run replaces the earlier one) and, for `fx.off`, sets bit `zone * 8 + priority` of a 32-bit mask. **After the whole run** the commands are applied to `flow_fx`, which belongs to the flow thread (6.5), so no lock is needed: `flow_fx_apply` per command, then the mask. The commands of a flow that faulted during the run are **discarded**. For `fx.level`, `a` is the level, `b` the start and `c` bit 0 the "background none" flag; a `fx.gradient` whose `enable` is false issues `flow_fx_stop_node`.
5. **Cost.** The counter is read in a fixed sequence: once at the start of `run`, once after each pass and once at the end (T21 relies on it). The glue supplies **thread execution time**, not wall-clock time, so a preemption by Wi-Fi or TLS does not count. The limits are **detected after the fact, not enforced**: a pass cannot be interrupted, so the real bound is the 64-node limit and the time per node, which only the spike (T13) can establish. A pass above [2] ms or a run above [5] ms sets the fault bit of the flow that was running (the node's `flow` field) and **stops evaluating that flow** (its nodes are skipped); the other flows continue. The fault effect is immediate: the fault bit is read by `frame_mux` at its next tick (plan 4.7: indication at the first fault).
6. **Render and publish.** After step 4 the flow thread calls `flow_fx_render` (section 7) and, in **one** lock section, copies the composed frame, its reference frame and `struct flow_status` (fault bits, `load_failed`, `src_error`, `src_stale`, counters, a run heartbeat) into the published block, so the mux never sees new effects with old status. The heartbeat and a fault word are also written as atomics that the mux reads without the lock (6.5). `src_stale` follows annex 6.7 (a) and (b).

The fault state is **sticky until `flow_engine_load`** (annex 6.8), so a faulted flow cannot recover silently into a stale green. A flow that faults is also reported to the glue so that the store marks it disabled and applies the boot-loop guard of SYS-062 (1b).

### 6.4 Per-node evaluation

A table of function pointers indexed by node type would put code addresses in data; the design uses one `switch (type)` in `flow_nodes_logic.c` (a dispatch the compiler turns into a jump table, easy to cover and to mutate). Each case is a small function `static bool ev_<node>(struct flow_engine *e, struct flow_rt_node *n, uint32_t now)` that returns "computed". It reads inputs only through cell indices, writes outputs only to its own cells, and **never touches another node**. Arithmetic follows annex 6.4 literally (64-bit intermediates, truncation toward zero, unsigned time differences). The `fx.*` evaluators do not render; they build the command (annex 9 field use). Their code lives in `flow_fx.c` (step 3) and the engine reaches it through `flow_engine_config.fx_eval`, a recording stub in step 2, as plan 5.2 says for source and effect nodes. The equality test of lifetime rule 2 is inside `flow_fx_apply`.

| Node group | State kept | Notes |
|------------|------------|-------|
| `cmp`, `in_range`, `and`, `or`, `not`, `scale`, `math`, `map_*`, `select`, `latest` | none | pure functions of input cells; `latest` compares `produced_ms` with wrap-safe subtraction |
| `edge`, `hyst`, `latch` | one or two bits | initial values by annex 6.0 and 6.4 |
| `delay` | held cell and `due_ms` | a new value replaces the held one and its due time (annex 6.4); at due time it emits with `produced_ms` = emit time (annex 6.3) |
| `debounce` | candidate, `since_ms`, last emitted | restart only on change |
| `stale` | `due_ms` | always valid output |
| `src.timer` | `due_ms`, `done` | first fire at load + interval |

### 6.5 Concurrency

Three contexts: the **network threads** (call `post`, `post_error`), the **flow thread** (`load_*`, `run`; owns the engine state **and `flow_fx`**) and the **main LED loop** (`frame_mux_step`). **Design change against plan 5.3 [P] (owner to confirm):** the flow thread **renders** after each run and publishes the composed frame, its reference and the status in one short lock section; the main loop does not render, it copies the published block. The lock therefore protects exactly the inbox and the published block, and is held for a copy of about 440 bytes. No evaluation or rendering runs under it, and `flow_fx` needs no lock. One lock (`config.lock`, a `k_mutex` with priority inheritance in the glue).

**Fail-closed lock miss.** The main loop takes the lock with a bounded wait (`K_MSEC(5)`, glue detail). On a miss it resubmits the previous frame and counts the miss, and it reads two atomics written by the flow thread, the run heartbeat and the fault word, **without** the lock. After [3] consecutive lock misses, or a heartbeat that did not change for [3] ticks (an atomic `loading` flag, set by the glue for the length of `_commit`, suspends this count so that a long rebuild is not a missed tick), the mux forces rank 3 on its own. A hung or crashed flow thread, even one that holds the lock, ends in the fault indication and not in a frozen green. The first heartbeat value is 1 at commit. Worst-case latency from a post to a frame: flow period 20 ms, one mux tick 20 ms and the 50 ms loop bound of SW-011; stated, not measured.

![A pushed value is posted by the network thread without evaluation; the flow thread evaluates, applies effect commands, renders and publishes; the main LED loop copies the published frame, chooses the frame by precedence, filters it for flashes and submits it to the limiter.](../diagrams/generated/plantuml/sw-flow-event-tick-sequence.svg)

*Figure: one pushed value from the network thread to the LED driver. Source: [sw-flow-event-tick-sequence.puml](../diagrams/plantuml/sw-flow-event-tick-sequence.puml).*

## 7. Light layer (`flow_fx`)

**Slots.** Each `fx.*` node owns one slot (index = node's effect ordinal, assigned at load; at most [16]). A slot holds the last command, `start_ms`, a start sequence number and, for a fade, the per-LED origin (`from[32]`).

**`flow_fx_apply`.** Implements lifetime rules 1 to 3. The first command after enable starts the slot. A command equal to the held one (all fields except time) returns without change (rule 2). A different one replaces it, takes a new sequence number, and for a fade samples the origin: it renders the node's zone **from the last composed frame** (`c->last`, kept by `render`) so the fade starts from what was shown (annex 9). Colour `none` stops the node's effect (rule 4). `fx.off` ends every slot with the same zone id and priority (annex 9) and holds no slot.

**`flow_fx_render`** (flow thread, once at the end of each run): one pass, no allocation:
1. Expire slots: `e = (uint32_t)(now - start) >= expiry_ms` or `blink` count done: clear the slot.
2. For every LED k of 36 start with `winner[k] = none`, `ref[k] = 0`.
3. For every used slot in index order, for every LED k of its zone (an index table maps zone to a LED range), compute the effect output of annex 9 into `(rgb, opaque?)`, **widening to 64 bits before any multiplication**, and:
   - `ref[k] = max(ref[k], peak(slot, k))` per channel. The peak is declared per kind (annex and plan 4.4) and is **independent of the phase**, so a blink in its off phase still counts (the scale does not change);
   - if opaque and `(priority, seq, slot order)` beats the current winner of k, it becomes the winner.
4. The frame is the winners (dark where none). Return true if the frame differs from `c->last`; store it.
Cost: at most 16 slots x 32 LEDs = 512 effect evaluations per tick, each a few integer operations. The table `zone -> first LED, count` is the index map of annex 5 (`flow_fx_set_index_map` applies the board map **at the end**, on the output copy, so the effect arithmetic stays in logical order).

**Idle test.** `flow_fx_any_opaque` is true if any winner exists after the last render.

**Known consequence (F12).** `ref[k]` includes the peaks of hidden effects; a hidden bright effect can make the limiter scale a visible dim one. Safe, constant, documented.

## 8. Flash safety stage (`flow_safety`)

Normative definition: annex 10 revision 6. **Superseded where rows D25 to D31 of section 2.2 or the annex differ:** the numbers, the table, the signature and the trial copies.

**State.** 8 region detectors (`ring`, `arc_a`, `arc_b`, `centre` x `y`, `red`) with 32-bit timestamp rings, 72 LED detectors (36 LEDs x `y`, `red`) with 16-bit timestamp rings (ages stay below 1000 ms because every call purges, so 16-bit subtraction is wrap-safe), the previous output frame and its reference. Each ring holds `FLOW_SAFETY_RING` ([8]) entries, a static assert requires it to exceed `FLOW_SAFETY_MAX_CHANGES`. The `lin[]` table (256 bytes, flash) is generated by a script kept beside it and checked by a test against the sRGB formula.

`flow_safety_filter(s, now, in, out, n, holdable, ref_in, ref_out)`:
1. **Purge** every detector's timestamps older than 1000 ms (also while holding).
2. **Signals.** Per LED: `lr, lg, lb = lin[r], lin[g], lin[b]`; `y = (2126 lr + 7152 lg + 722 lb) / 10000`; `red = lr` if `4 lg <= lr` and `4 lb <= lr` else 0. Region value = sum / LED count, truncated; sums fit `uint32_t`.
3. **Trial.** For each of the 80 detectors, run the swing step on a **temporary copy of that one detector** (about 36 bytes) and note whether it makes a change and what its change count would be. The candidate is **over the limit** if any trial count exceeds `FLOW_SAFETY_MAX_CHANGES`.
4. If not over the limit, or `holdable` is false: commit every trial copy, store `out = in` and `ref_out = ref_in`, return `FLOW_SAFETY_PASS`.
5. Otherwise: output the previous output frame and **previous reference**, feed the held frame to the detectors as the new sample (a repeat of the previous output, so a release is checked like any change), record the hold, return `FLOW_SAFETY_HELD`.
6. The first frame passes.

Cost: 80 trials x a few integer operations plus 36 table lookups x 3, O(300) per 20 ms tick. The numbers `pp` 10 and 5, the window 1000 ms and `FLOW_SAFETY_MAX_CHANGES` are `flow_config.h` values. **F2 is deferred (owner):** the tests run the table of section 2 (F2) with the constant at 6 and at 3 (T32); the product value is set after the Q-D analysis. The per-LED detectors make a fast chase flagged: a `fx.rotate` with `turn_ms` below about 333 ms gives 2 changes per LED per turn and is held at the paired value 6; the validator minimum `turn_ms` 100 (annex 8) is then only a courtesy, as for blink.

**What the stage does not see:** the scaling of the limiter after it (a cap change, at most one per [60] s by SW-007) and the standard that applies to an indicator light (open). It is recorded as a residual item for the Q-D analysis.

## 9. `frame_mux`

`frame_mux_step(m, now)` runs in the main LED loop through the hook of plan 5.3. At most one tick per call, and only when `(uint32_t)(now - last_tick) >= 20`.

1. Read `frame_mux_inputs` (device off, device pattern) from the glue callback. Take the lock with the bounded wait and **copy the published block** (composed frame, reference, status). If the wait fails: resubmit the last output frame, count the miss, apply the fail-closed rule of 6.5 (rank 3 after [3] misses or a frozen heartbeat) and return.
2. **Candidate by precedence** (annex 11, SYS-058), first match wins:

| Rank | Condition | Candidate frame | `holdable` | Reference |
|------|-----------|-----------------|------------|-----------|
| 1 | `device_off` | all dark | no | cleared |
| 2 | `pattern != DP_NONE` | pattern frame (placeholder in step 4) | no | cleared |
| 3 | `status.fault`, `status.load_failed`, or the fail-closed rule of 6.5 | ring `#ff00ff` pulse | no | cleared |
| 4 | `status.src_error` | ring orange pulse | no | cleared |
| 5 | `status.src_stale` | ring cyan pulse | no | cleared |
| 6 | the published frame has an opaque LED | composed flow frame | yes | set to the published reference |
| 7 | otherwise | idle: centre white 5 %, ring dark | yes | cleared |

3. The composed and reference frames of one published block belong together (6.3 step 6); the mux does not render.
4. Indication frames are **generated** from the closed formulas of annex 11 (`pulse`: the `fx.pulse` brightness function over `period_ms` since the indication started, `min_percent` 20); their start time is the tick at which that rank became the winner, so the phase is reproducible in tests.
5. `flow_safety_filter(candidate, holdable)`; on `HELD` the output **and the reference** are the previous ones.
6. `led_out_set_reference` is called when the rank changes or the reference changes (never every tick for a static frame); `led_out_submit(out)` is called when the frame or the reference differs from the last submitted one, or when [1000] ms have passed since the last submit (plan 4.4). The loop bound of SW-011 criterion 11 holds because `power_cap_zephyr_pass` still runs `led_out_poll` on every pass.

The **only** caller of `led_out_submit` and `led_out_set_reference` is this function (T8, the choke-point rule).

## 10. Failure behaviour (consolidated)

| Failure | Detected by | Reaction | Visible | Recovers |
|---------|-------------|----------|---------|----------|
| Stored flow invalid at load | `flow_import_compact`, `flow_engine_load_add`, glue note | flow not loaded, error code to the caller, `load_failed` set (F20) | fault indication (rank 3), also when every flow failed | on a successful load |
| Pass over [2] ms or run over [5] ms | cost counter (thread time) | flow stops evaluating, its commands are discarded, fault bit | rank 3 at the next tick | on `load_commit` |
| Event ring full | `post` | `-ENOSPC`, fault bit of the owner flow (all flows with `src.push` for the push endpoint) | rank 3 within one run plus one mux tick (up to about 40 ms); the flow output may show until then | on `load_commit` |
| Source: 3 failed polls | `post_error` | `in_error`, source `state` cell set to valid `unknown` and a pass run (F19); the **engine indication** shows | rank 4 | next valid post |
| Push-only (a `src.push` node and no poll or Jenkins node) and 5 min without a valid push | status | `src_stale` | rank 5 | next valid push |
| Poll or Jenkins glue hangs and never calls `post_error` | per-source `last_post_ms` age (annex 6.7 b, SYS-033 amendment **Draft**) | `src_stale` | rank 5 | next valid post |
| Safety violation | `flow_safety_filter` | previous frame held, count and log (rate limited) | previous frame | window passes |
| Main loop cannot take the lock in 5 ms | `frame_mux_step` | previous frame again, miss counted; after [3] misses rank 3 (fail closed, lock-free atomics) | unchanged, then rank 3 | next successful take |
| Flow thread stalls (heartbeat unchanged for [3] ticks, no load in progress) | atomic heartbeat read by the mux without the lock | rank 3 forced by the mux | rank 3 | restart of the thread and `load_commit` |
| Internal assertion (`FLOW_ASSERT` on an index out of table) | node evaluators | same as a time overrun | rank 3 | on `load_commit` |

No path in this table leaves a flow output visible after a fault of that flow: rank 3 outranks rank 6. The F15 row depends on the SYS-033 amendment, which is Draft until the owner approves it.

## 11. Configuration, build and CI

- **Kconfig (`Kconfig.lumnal`):** `LUMNAL_FLOW_NODES_MAX` [64], `_WIRES_MAX` [128], `_FLOWS_STORED_MAX` [8], `_FLOWS_ENABLED_MAX` [4], `_ARENA_MAX` [6144], `_POOL_MAX` [2048], `_FX_MAX` [16], `_POLL_MAX` [4], `_MANUAL_MAX` [4], `_QUEUE` [16], `_TICK_MS` [20], `_EVENT_BUDGET_US` [2000], `_TICK_BUDGET_US` [5000], `_RAM_MAX` [24576]. Each has a `range` where F11 needs one. No Kconfig value is a rule: the annex rules do not move (plan 5, increment 0).
- **Host build:** `ci_sw.sh` `PURE_C` gets the modules of plan 5.1. The CLI `flow_validate_cli` (plan 5.1) builds without Zephyr and also serves as the oracle for the corpus and the preset checks.
- **Coverage:** 100 % statement and branch for `flow_validate.c`, `flow_parse.c`, `flow_safety.c`, `flow_hosts.c` (plan 5.1); 90 % and 80 % for the rest of `flow/`. The `switch` of 6.4 is covered by the per-node unit tests (T3), the property test (T4) and the golden presets (T9).
- **Sanitizers:** the existing ASan, LSan and UBSan run. The no-heap check of T4 uses the `--wrap` method of plan 5; if it is not usable on `native_sim` the replacement is recorded by step 2.

## 12. Test design

### 12.1 Seams

| Seam | Real | In tests |
|------|------|----------|
| Time | `now_ms` argument everywhere | explicit values, including near 2^32 (T18) |
| Cost counter | `flow_engine_config.cost_us` | a fake that advances by a scripted amount, to force the 2 ms and 5 ms faults (T21) |
| Lock | `config.lock`, `unlock` | NULL, or a counting fake that records the call depth: no node evaluator, `flow_fx_apply` or `flow_fx_render` may run while it is held (a section 6.5 rule becomes a test), and a fake that never returns tests the fail-closed rule |
| Effects | `flow_fx_apply`, `fx_eval` | a recording sink and a stub evaluator for engine tests (step 2); the real `flow_fx` for compositor tests (step 3) |
| Limiter and driver | `led_out`, `led_driver_send` | the real `led_out` with a recording driver stub (T16) |
| Safety | `flow_safety_filter` | direct calls with generated frame sequences; the F2 constant parametrised (section 8) |

### 12.2 Traceability: requirement to module to test

| Requirement | Module | Plan 30 test | TC |
|-------------|--------|--------------|----|
| SYS-056 | `flow_engine`, `flow_nodes_logic`, `flow_fx` | T3, T4, T5, T7 | TC-351 |
| SW-012 | `flow_parse`, `flow_validate`, `flow_desc` | T1, T23, T25 | TC-352 |
| SW-013 | `flow_parse`, `flow_validate`, `flow_export` (compact) | T2 | TC-353 |
| SYS-057 | `flow_safety` | T6 (and the open analysis) | TC-354 |
| SYS-058 | `frame_mux`, `check_led_choke_point.py` | T8, T24, T26 | TC-355 |
| SYS-059 | `flow_export` | T11 | TC-356 |
| SW-014 (pure cases) | `flow_hosts`, `flow_credentials` | T10 | TC-358 |
| SYS-061 | presets, `flow_engine`, `flow_fx` | T9 | TC-359 |
| SYS-062, SW-020 | `flow_engine` faults and queue | T15, T21 | TC-360, TC-367 |
| SW-015 | all, `_Static_assert` of 4.1 | T4, T13 (spike) | TC-361 |
| SW-017 (compact form only) | `flow_export` | T11 | TC-364 |
| SW-019 | `flow_engine` load and initial pass | T20 | TC-366 |
| SW-021 | `flow_fx` `fx.level` | T5, T16 | TC-368 |

SYS-060, SW-016, SW-018, SW-022 and the store part of SW-017 are increment 1b and are not covered here.

### 12.3 Tests this design adds to the plan (to be added to plan 30 section 6 and to the TC files when approved)

| New | Level | What | Reason |
|-----|-------|------|--------|
| T27 | Unit | `_Static_assert` and Kconfig range checks compile-fail tests (a build with `NODES_MAX` 255 fails) | F11 |
| T28 | Unit | Lock discipline and fail closed: a fake lock fails the test when evaluation or rendering runs under it; a lock that never returns, or a frozen heartbeat, gives rank 3 after [3] ticks; a long `_commit` (loading flag) does not | 6.5, A1 |
| T29 | Unit | Compact import: one vector per `FLOW_ERR_COMPACT`, `FLOW_ERR_CRC`, `FLOW_ERR_NEWER` case; `in_wire` mismatch; counts above limit before table read; CRC check value `0xCBF43926` | F7, 5.3 |
| T30 | Unit | Text to compact to text and text to text give identical bytes for `"green"`, `"#00ff00"` and `off` / `"#000000"` | F5 |
| T31 | Script | `check_flow_annex.py` against `--dump-desc`, with a mutant table | 3.2 |
| T32 | Unit | Flash count: the table of section 2 F2 as expected values for both readings; a held frame is followed by a release that is checked | F2 |
| T33 | Integration | Switch between a flow frame and a non-holdable frame at 10 Hz: output stays within the limit; a held frame after an indication lasts at most 1000 ms | F3 |
| T41 | Unit | `lin[]` equals the sRGB formula for all 256 codes; a 230 to 255 step counts as a change; one moving bright LED (`fx.rotate` tail 1) is held at turn 300 ms and passes at turn 400 ms (paired value) | F13, F14 |
| T42 | Unit | A poll or Jenkins source with no post and no error becomes stale after `max(3 x interval, 5 min)` (tolerance 10 s); a valid post restores the state; near 2^32 ms | F15 |
| T34 | Unit | The push endpoint reaches every `src.push` node of two flows with one post; a post with an old load generation gets `-ENOENT` | F8, A2 |
| T35 | Unit | Load: a failing `_add` leaves the running image unchanged; `load_failed` shows rank 3; documents are added one at a time | F16, F20 |
| T36 | Unit | Two-phase parser: `type` after `params`, `states` after `nodes`, wires before nodes; error precedence per corpus file; a node with too many parameter ranges | 5.1 |
| T37 | Unit | `in_wire` and `n_in` after the canonical rewrite equal an independent recomputation; pool records of 544 bytes survive the compact round trip | F17, 5.2 |
| T38 | Unit | Source error sets the `state` cell to `unknown` and the flow stops showing the old state; recovery on the next valid post | F19 |
| T39 | Unit | A held frame keeps its reference frame; a hold ends within 1000 ms; timestamps near 2^32 are purged while holding | 8, B4, B6 |
| T40 | Unit | R-P: `delay`, `debounce` and event-input nodes do not wake consumers when they do not emit | 6.3 |

## 13. Open items, annex revision 4 and review status

| Item | Decided by | Blocks |
|------|------------|--------|
| F2 value of the change limit, thresholds and final numbers (Q-D analysis) | Decided by the owner, 2026-12-24 (`docs/journal/2026-12-24-flash-limit-and-settings-approval.md`). Open: a standard for a status light, and a luminance measurement | Release |
| Text of annex revisions 4 and 5 | Approved by the owner, 2026-12-24 | none |
| SYS-033 amendment (all sources) | Text approved by the owner, 2026-12-24. The base text of SYS-033 is Draft | Release |
| System RAM peak of the loading path (25.1 KiB with one transient document) | Owner, after the spike and with plan 31 | Plan 31 |
| F1, F6, F8, F9, F10, F11, F19, F20 | Decided here (Design); the owner reviews this document | none; the owner may override |
| Q-L, Q-M, Q-I, spike numbers | As in plan 30 | As in plan 30 |

**Annex revision 4: edits made (Draft, owner answer 2026-12-19)** in `docs/schema/lumnal-flow-1-nodes.md`, marked (r4) there. The list below is what changed:
1. Section 2: colour canonical spelling (F5); "exactly as present" limited to which parameters are present.
2. Section 3: text values may feed only `cmp` and `map_state` (F18 b); the first wired **data** input gives the type of a polymorphic node (`select`: `a`, then `b`).
3. Section 6.1 and 6.2: a node that computes and emits triggers its consumers; `delay`, `debounce` and event-input nodes without a fired input do not trigger on arrival (F9, R-P); value ports of one source are evaluated in one pass; a source in error outputs valid `unknown` (F19).
4. Section 6.7: `src_stale` needs at least one `src.push` node and no poll or Jenkins node.
5. Section 8 limits: `priority` 0 to 7, delete "0 to 5 in user flows" (F18 a); at most [4] `src.manual` nodes (F18 f); arena limit on the decoded size (F10).
6. Section 10: flash count rule (F2), luminance and area (F13, F14), `holdable` frames (F3).
7. Section 12: add `FLOW_ERR_COMPACT`, `FLOW_ERR_CRC`, `FLOW_ERR_NEWER` (F7); define `_TYPE` for a wrong JSON type, `_SCHEMA` for a missing top-level key, `_SYNTAX` for a malformed wire pair (F18 c); error precedence (5.1).
8. Section 13: pool record length 2 bytes (F17); tag byte for `map_state` keys and `cmp.value` (F4); id = table index + 1 (F18 e); state ids 0 to 5 built-in, 6 and up declared (F18 d); `FLOW_ERR_COMPACT` for an unknown tag.
Plan 30 edits made (approved by the owner answers of 2026-12-19): 5.2 load API (F16), 5.3 render location and `holdable` filter (6.5, F3), 4.7 row for a flow that does not load.

**Review status:** round 1 (two stateless goldfish) is recorded in `docs/reviews/RV-040-flow-detailed-design-goldfish.md`. The comprehension reviewer returned **NO-GO for steps 1 and 2** because they needed the annex revision 4 decisions. The decisions are now drafted; **revision 3 of this document and annex revision 4 have not been re-reviewed**, so a readiness pass must run before any GO (skill `egm-review`). No GO is claimed.

**Diagrams:** the sequence diagram was rendered with PlantUML 1.2026.8 (the jar of the CI pin, checksum verified); the Mermaid figure is inline and was **not rendered** here (`mmdc` is not installed); `scripts/build_diagrams.sh --check` was not completed for that reason.

**Not claimed:** that this design is correct or sufficient, or that any GO exists. Revision 2 has been read by its author and, in revision 1, by two goldfish. No code, test or target measurement was run; the only computations are the scratchpad programs named in the header (struct sizes `rt2.c`, flash count `flash.py`).
