# ADR-0040: Flow engine for the behaviour of the light

- **Status:** Accepted (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)
- **Date:** 2026-12-19
- **Deciders / reviewers:** Ben Spoor (owner). Reviewed through plan 30 and RV-039 (goldfish); no separate ADR review.
- **Related:** NEED-024, NEED-025, SYS-056 to SYS-063, SW-012 to SW-022, ARCH-020, RISK-062 to RISK-066; supersedes in part ADR-0005; plan `docs/plans/30-flow-programming.md`; annex `docs/schema/lumnal-flow-1-nodes.md`

## Context and problem
The owner asked (2026-12-19) for flow-based programming of the light in the style of Homey Advanced Flow and Pure Data: triggers, logic, fades, blinks, gradients, predefined flows and sharing by file. ADR-0005 chose a fixed path-table-scale mapper for release 1, rejected embedded scripting on resource and security grounds, and deferred an expression language until a need exists. The need now exists. No mapper, source or status code has been written yet, so nothing has to be migrated.
Forces: bounded memory and time (SYS-005, SYS-026), hostile imported files, photosensitive users (NEED-025), no cloud service (A3), tests on the PC (SYS-025), usable without programming (NEED-016).
Not known yet: RAM, flash and time on the target (spike, increment 0); which standard applies to flashing light on an indicator.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Bounded and testable (time, memory, PC tests, fuzz) | 5 | SYS-005, SYS-025 |
| Safe against hostile imported flows | 5 | SYS-005, NEED-025 |
| Expressive: sources, logic, fades, blinks, gradients | 4 | NEED-024 |
| Fits flash and RAM | 4 | SYS-026 |
| Usable without programming | 4 | NEED-016 |
| One mechanism for presets and user flows | 3 | NEED-004 |
| Room to grow | 3 | NEED-007 |

## Alternatives considered

### A. Bounded graph interpreter on the device (flow as data)
Closed node set, JSON flow, validator at import, compact stored form, event layer plus timed light layer, safety stage on the final frame. Strongest case: bounded by construction, testable on the PC, one mechanism for presets and user flows. Cons: a general engine in a small device; many node cases to test; a format to keep compatible.

### B. Keep ADR-0005 (path, table, scale) and add animations
Smallest change. Cannot combine sources or conditions ("busy and build failed"). Fails the request. This is also "do nothing".

### C. Expression language on the device (ADR-0005 option B)
Expressive for arithmetic and conditions. Not graphical; poor for light timing; a language to specify, test and fuzz.

### D. Browser compiles flows to bytecode and the device runs a VM
Fast and small per node. Adds a VM, a compiler and a bytecode format to secure and version; close to the scripting runtime that ADR-0005 rejected.

### E. Editor hosted outside the device
Saves flash. Breaks offline use and meets mixed-content and certificate problems. Concerns the editor, not the engine; rejected for increment 1.

## Comparison
Scores 0 to 5, assistant judgement.

| Criterion (weight) | A | B | C | D | E |
|--------------------|---|---|---|---|---|
| Bounded and testable (5) | 4 | 5 | 3 | 2 | 4 |
| Safe against hostile flows (5) | 4 | 5 | 3 | 1 | 4 |
| Expressive (4) | 4 | 1 | 4 | 5 | 4 |
| Flash and RAM (4) | 3 | 5 | 4 | 3 | 5 |
| No programming (4) | 4 | 3 | 1 | 3 | 4 |
| One mechanism (3) | 5 | 2 | 3 | 4 | 5 |
| Room to grow (3) | 4 | 1 | 4 | 5 | 4 |
| **Weighted sum (max 140)** | 112 | 99 | 87 | 83 | 114 |

E scores by omitting the engine question: it is an editor-hosting alternative and combines with A. A is the recommended engine; the hosting of the editor is decided in increment 2.

## Decision
Choose **A** for the engine. Rules that the design keeps (details in plan 30 and the annex):
1. Flows are data. No scripting, no loops, no user code. Closed node set; every input takes one wire; nodes run once per event.
2. Device off, device patterns, the flow fault, the source error and the stale indication outrank any flow; every frame passes the limiter of SW-011. The engine enforces the error and stale indication (owner decision Q-H).
3. A flash stage on the composed final frame limits flashing whatever the flows (SYS-057). The numbers are the working design basis (owner, Q-D) and wait for the analysis.
4. Credentials are bound to scheme, host and port; imported flows start disabled; a host list is default-deny.
5. The C validator is the oracle of the format `lumnal.flow/1`; the schema documents it.
6. Increment 1a (pure C on the PC) is built first; network, store and page (1b) follow in their own plan.

### What this ADR does to ADR-0005
| ADR-0005 item | Fate |
|---------------|------|
| 1 Interface of a mapper in `core/` returning state or level | Replaced: the sources and the flow engine take its role |
| 2 Restricted JSON Pointer (depth [8], length [64]) | Kept by reference, used by `src.poll` |
| 3 Limits (8 KiB input, number rules, nesting [32], [16] table rows) | Kept by reference; rows per node |
| 4 Exact comparison, null and boolean values, unmapped gives unknown | Kept by reference, used by `map_state` |
| 5 Level scaling and clamp | Kept by reference, used by `scale` |
| 6 Jenkins preset as a special two-step rule | Replaced: `src.jenkins` is a source node with the same logic |
| 7 Push carries a neutral body | Kept as SYS-040; `src.push` is this endpoint |
| 8 A later expression language as a second mapper | Replaced: not planned; the node set grows by requirement |
ADR-0005 stays Accepted. Its header gets "Superseded in part by ADR-0040" only when the owner accepts this ADR.

## Consequences
- Positive: one mechanism for presets, user flows and sharing; fully testable on the PC; the behaviour is data.
- **Negative / trade-offs accepted:** a general engine and a file format to maintain; many test cases (answered with a reference interpreter, golden frames, fuzz and mutation); the closed node set leaves out counters, random values, schedules, loops and alpha blending in version 1; the engine costs RAM (about [24] KiB for four flows, to measure) and flash.
- New risks: RISK-062 to RISK-066 (drafted).
- Requirements created or changed: SYS-056 to SYS-063, SW-012 to SW-022, NEED-024, NEED-025; proposed amendments to SYS-002, SYS-008, SYS-009, SYS-010, SYS-018, SYS-033, SYS-040, SYS-041 (all Draft).

## Verification and revisit
Verified by the tests of plan 30 section 6 (TC-351 to TC-370). Revisit when: the spike shows the budgets cannot be met (then reduce the node set and limits first); the photosensitivity analysis changes the flash numbers; users need counters, schedules or blending; the editor plan (increment 2) finds the format hard to edit.

## Critical review notes
Strongest objection: "A graph interpreter is an embedded scripting runtime in disguise." Answer: it has no loops, no user code, no allocation, a closed node set and hard limits, and the security-relevant parts (credentials, the safety stage, device indications) are outside the flow's reach. Second objection: "The weights favour A." Answer: B wins on size and bounded input, and loses the owner's goal; the sum shows it. Not run: no measurement; all scores are judgement until the spike.
