# 30 -- Flow-based programming of the light (design doc)

- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "I approve all"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-owner-approval.md`). Revision 4, after goldfish round 1 and four readiness passes, **all NO-GO; no GO was obtained**. The approval covers this plan, the defaults of its open questions and annex 11a; it does not cover the requirement drafts, the ADR or the risk entries, which are drafted after it. **Update 2026-12-19:** the owner approved the drafted requirements (NEED-024, NEED-025, SYS-056 to SYS-063, SW-012 to SW-022) and ADR-0040 (`docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`). Still Draft: the amendments to existing requirements, the risk entries, ARCH-020 and the test cases. Still open: the photosensitivity analysis (gates step 3 and the final numbers of SYS-057) and the spike (gates the bracketed numbers).
- **Update 2026-12-19 (detailed design, RV-040; owner answers in `docs/journal/2026-12-19-plan-30-detailed-design-decisions.md`):** sections 5.2 and 5.3 changed (incremental load API; the flow thread renders; device frames are observed by the flash stage) and annex revision 4 is drafted (Draft). The detailed design is `docs/architecture/flow-engine-detailed-design.md`.
- **Date:** 2026-12-19  **Owner:** Ben Spoor
- **Area:** sw (engine, flow format, presets), later web (editor); docs
- **Requirements addressed (status read from the repo on 2026-12-19):** Approved: SYS-032, SW-011. **Draft:** NEED-004, NEED-007, SYS-002, SYS-006, SYS-007, SYS-008, SYS-009, SYS-010, SYS-011, SYS-017, SYS-018, SYS-033, SYS-040, SYS-041, SYS-047. New requirements are drafted in section 8 (R1 to R20); they do not exist yet.
- **Decision record:** a new ADR is needed (section 3). It supersedes ADR-0005 items 1, 6 and 8 (item 7, the push body, stays as SYS-040) and keeps items 2 to 5 by reference (section 8). ADR-0005 is Accepted and immutable. The next free ADR number is ADR-0040 (the folder holds ADR-0001 to ADR-0039; ADR-0031 and ADR-0032 do not exist and are not reused).
- **EGM review record:** round 1 in `docs/reviews/RV-039-plan-30-goldfish.md`. Four readiness passes: **NO-GO** each time. Revisions 3 and 4 close the document defects they found (interfaces, annex, scope split, arithmetic, parameters). **A fifth pass has not been run.** See the record.

## 1. Problem definition

**Who and why.** A Lumnal user wants the ring to react to many things (a Jenkins job, a pushed value, a timer) and to show them in
their own way: fade, blink, gradient, a level arc. The requirements today describe fixed behaviour: one mapping table per source
(SYS-008), six states with one of four animations each (SYS-002) and a level arc (SYS-032). The owner asked for the model of Homey
Advanced Flow: pick triggers, add logic, drive the light, with predefined flows and sharing by export.

**This is greenfield.** `sw/app/src` holds only `led_out`, `power_cap`, `app_config`, `main` and the driver stub. No mapper,
extractor, source adapter, push endpoint, poller, web server or status logic exists, and SYS-002, SYS-007, SYS-008, SYS-009,
SYS-010, SYS-033 and SYS-040 are Draft. The flow engine is therefore the **first implementation** of status behaviour, not a replacement
of shipped code. The behavioural baseline is the **text of the requirements** (golden frame tables written from their acceptance criteria), not code.

**Owner answers of 2026-12-19 (interview):**

| # | Question | Answer |
|---|----------|--------|
| Q1 | Where does the flow run? | On the device, as a bounded graph (data, not code). The editor runs in the browser. |
| Q2 | What does "like Pd" mean? | Event-driven flow with timed light nodes. Numeric wiring of data nodes is allowed. No continuous signal graph. |
| Q3 | Existing fixed functions? | Built as predefined flows on one engine. Device patterns and the current limiter stay outside the engine. |
| Q4 | First increment? | Engine and JSON flow format with validator, presets, import and export, tested on the PC. The graphical editor is the second increment. |

**In scope, increment 1a (this plan's approval scope, pure C that runs on the PC):** flow format, parser, validator, canonical export, engine, node catalogue, compositor with priorities, flash safety stage, device indication frames, `frame_mux`, predefined flows as data, pure host and credential-slot matching functions.
**Increment 1b (own plan 31, written after its dependencies have plans):** source glue to the network (poll, push endpoint), credential storage, flow store and migration, the authenticated page for list, enable, import and export, summary, user documentation. Its dependencies do not exist yet and have no plan: the SW-001 extractor, the SYS-040 push endpoint, the web server and login (SYS-016), the settings store (ARCH-018), the HTTP and TLS client. Tests T10 (network cases), T12, T17, T19 and T22 belong to 1b.
**In scope (increment 2, own plan later):** the graphical editor.
**Out of scope:** scripting (Lua, WASM, JavaScript on the device); a flow marketplace or cloud sync (A3); continuous signal graphs;
new hardware; changes to the current limiter or to the device patterns; **Teams** (`src.teams` and its preset wait for SYS-055 and its ADR; the format reserves the name only);
wall-clock schedules, counters and random values (see the gap list in section 4.3).

## 2. Constraints and assumptions

| ID | Constraint | Source |
|----|------------|--------|
| C1 | Bounded memory and time. No heap during evaluation. Input from the network and from imported files is untrusted. | SYS-005, SYS-026, SW-001, SW-003 |
| C2 | The current limiter is the last step before the LED driver. Nothing else calls the driver. | SW-011, `scripts/check_led_choke_point.py` |
| C3 | Device status patterns (SYS-018) and the on/off function (SYS-017) outrank any flow. | SYS-018, SYS-017 |
| C4 | Logic runs on the PC in automated tests, with no target hardware. | SYS-025 |
| C5 | No Lumnal cloud service and no program on the user's PC. The editor works offline from the device. | A3, SYS-055 |
| C6 | Flash holds two image slots with 25 % margin; the editor files add to the image. | SYS-026, SYS-029 |
| C7 | Credentials and tokens never leave the device through a network or user interface; a factory reset removes them, **and removes user flows and credential slots** (SYS-041 amendment, R17). | SYS-041 |
| C8 | Assumption A7 (one logical status at a time) is replaced by prioritised layers. | A7 |
| C9 | Integers and fixed point only. C code follows CERT C and the MISRA C subset. | `docs/standards/` |
| C10 | The flow engine runs inside the bounds of the main loop that runs the cap logic and feeds the watchdog; it never blocks it. | SW-011 criterion 11, SW watchdog requirement |
| C11 | Ring LEDs 0 to 31 and centre LEDs 32 to 35 (36 in all), as in ADR-0027. Zones: `ring` (0 to 31), `arc_a`, `arc_b` (16 each), `centre` (32 to 35). The index map is an interface in `flow_fx.h`. | ADR-0027, SYS-001 |

**Assumptions (not measured; to settle by the spike of increment 0, which is a gate for approving the limits):**
- A-F1: A bounded graph of [64] nodes covers the use cases of the first release. The use-case list for the check is: Jenkins state, level gauge from a push or poll value, stale indication, error indication, two sources with priority.
- A-F2: A 50 Hz tick ([20] ms) is enough, and `led_driver_send` can send 36 LEDs in that time. Static frames are sent only on change plus a refresh every [1] s, so a steady colour does not cost 50 Hz traffic.
- A-F3: The compact stored form of a flow at the limits is about 4.7 KB (annex section 13), so [5] KiB per flow and [40] KiB for [8] stored flows. The engine holds the enabled flows as `struct flow_doc` (about 4.7 KB each), so engine RAM is [24] KiB for [4] enabled flows plus state. **Poll and TLS buffers are not in that figure**: polls run one at a time (serialised), share one [8] KiB response buffer, and obey SW-002 (two TLS sessions).
- A-F4: A gzip-compressed editor fits [150] KiB. Not needed for increment 1; part of the increment 2 go/no-go.
- A-F5: Users share flows by file or pasted text, not by URL import.

## 3. Alternatives considered

Criteria (weights 1 to 5): bounded and testable (5), safe against hostile imported flows (5), fits flash and RAM (4),
usable without programming (4), expressive for fades, blinks, gradients and logic (4), one mechanism for presets and user flows (3), room to grow (3).

| Option | Description | Verdict |
|--------|-------------|---------|
| **A. Bounded graph interpreter on the device (owner, Q1)** | Flow is JSON; validated; stored compact; fixed node set, static pools, run-to-completion per event, timed light layer. | Recommended. |
| B. ADR-0005 mapper plus more animations | No graph. Per-source tables and more effects. | "Do nothing" in effect. Cannot express "if busy and build failed then ...". Fails the owner's goal. Note: nothing of it is built yet, so there is no installed base to protect. |
| C. Expression language on the device (ADR-0005 option B) | Text formulas per rule. | Poor for light timing; not graphical; higher fuzz cost per feature. |
| D. Browser compiles flows to bytecode, device runs a VM | Fast and small per node. | A VM, compiler and bytecode format to version and secure. Close to the scripting runtime ADR-0005 rejected (option D). |
| E. Editor hosted outside the device | Static page on a public host. | Breaks offline use (C5); mixed-content and certificate problems. Rejected for increment 1. |

**Why the owner's reasoning of 2026-11-07 no longer holds:** ADR-0005 deferred option B because "nobody has the need yet". The owner stated the need on 2026-12-19.
The new ADR records this and keeps the limits of ADR-0005 items 2 to 5 for the extractor.

**Strongest case against A:** a general graph interpreter in a small device multiplies test cases per node and widens the attack surface through imported files.
The answer is a closed node set, hard limits, no loops, no user code, a safety stage on the final frame that no flow can change, authenticated and confirmed import, and credentials that a flow cannot move. The combinatorial risk is answered by a reference interpreter and property tests (T4).

**Execution model.** Two layers:
1. *Event layer.* Sources produce values with a produced-at time. Nodes run once per event in topological order. No cycles (the validator rejects them).
2. *Light layer.* Output nodes start timed effects on a zone. A 50 Hz tick advances all active effects. The compositor builds one frame.

## 4. Technical plan

### 4.1 Layers, priorities and the choke point

```mermaid
flowchart TD
  S[Sources: push, poll, Jenkins, timer, manual] --> Q[Event queue]
  Q --> E[Flow engine: event layer]
  E --> L[Light layer: effects per zone and priority]
  L --> C[Compositor: one frame and its reference frame]
  C --> F[Flow safety stage: flash-rate limit on the final frame]
  F --> M[frame_mux]
  P[Device patterns SYS-018, built-in error and stale indication, on/off SYS-017] --> M
  M --> O[led_out_submit: current limiter]
  O --> R[LED driver]
```

*Figure: sources feed the engine, the engine feeds the compositor, the safety stage checks the composed frame, and `frame_mux` gives device indications priority. The limiter stays last.*

Order of authority, highest first. A lower level cannot read, stop or imitate a higher one:
1. **Device off** (SYS-017). The ring is dark. A flow cannot consume the short press in version 1 (there is no `src.button` node; Q-E stays for a later version).
2. **Device patterns** (SYS-018: start, AP, connecting, connection lost, update, reset) and the **flow fault indication** (new pattern, distinct from all job states; extends SYS-018 and its blind test).
3. **Built-in source error and stale indication.** The engine, not the flow, enforces it. If any enabled source node fails ([3] successive polls fail: SYS-010) or is stale (SYS-033: no valid update or heartbeat for [5] min where a push is the only source), the connection-error or stale indication shows over the flow output, until the source is valid again. A user flow cannot remove this. Rationale: SYS-010 is a Safety requirement ("a stale green ring would mislead the user"). **Decided by the owner on 2026-12-19 (Q-H): the engine enforces it.** SYS-010 and SYS-033 keep their meaning and apply to every flow; they are amended only to name the engine as the place that enforces them.
4. **Flow output**, priorities 0 to 7. There is no reserved band: the built-in indications above are a higher layer.
5. Idle pattern when no effect is active (documented, distinct).

The engine and safety stage never see the device indications and never call `led_out_submit`. Only `frame_mux.c` calls it.

### 4.2 Value types and timing

`event` (a pulse), `bool`, `number` (int32; levels in permille), `colour` (r, g, b), `state` (building, success, unstable, failure, aborted, unknown as in SYS-002, plus user-named states, at most [8] per flow, names stored in the flow), `text` (at most [32] bytes, comparison only).
Every value has a `valid` flag (invalid = no value yet) and a **produced-at time** (event time or request start time of a poll), as SYS-009 requires. Implicit conversions: `state -> text`, `bool -> number`, `number -> bool` only.
All times are milliseconds (`*_ms`) in the format. `now_ms` is `uint32_t`; all differences use unsigned subtraction and are tested near wrap (T18).
**Initial output** of every source node is `unknown` until its first valid value (SYS-011). `stale` starts "not stale" and counts from enable. `latch` starts reset. `delay` and `debounce` start empty.

### 4.3 Node catalogue, version 1 (closed set; a new node type needs a requirement and tests)

Every input accepts **exactly one wire** (the validator rejects fan-in). Fan-out is allowed. To merge, use `latest`, `or` or `select`. Nodes run once per event in topological order, so no node runs twice and diamonds give no glitch.
`docs/schema/lumnal-flow-1-nodes.md` (the annex, revision 2) is **normative** for ports, parameters, types, evaluation, effect arithmetic, colours, zones, device indication frames, error codes and the stored form. The table below is a summary for reading and is not a specification; where it differs, the annex wins. Additions made after review round 2: `edge` (bool to event), `in_range`, a constant `value` on `cmp`, an `enable` input on `fx.gradient`, `states` declaration at the top of a flow.

| Group | Node | Inputs -> outputs | Notes |
|-------|------|-------------------|-------|
| Source | `src.push` | -> `state`, `level`, `heartbeat` | The one push endpoint of SYS-040 with its fixed body forms. No channels. |
| Source | `src.poll` | -> `value`, `error` | URL (<= [128] bytes), interval >= [10 000] ms, restricted JSON Pointer (ADR-0005 items 2 to 5). Serialised with other polls. |
| Source | `src.jenkins` | -> `state`, `error` | Preset source: `building` then `result` (SYS-007); URL filter `?tree=building,result`. |
| Source | `src.timer` | -> `event` | Interval >= [1000] ms |
| Source | `src.manual` | -> `event` | "Try it" from the page; rate-limited |
| Logic | `cmp` | a, b -> `bool` | `==`, `!=`, `<`, `<=`, `>`, `>=`, in-range; on `state` and `text` only `==` and `!=` |
| Logic | `and`, `or`, `not` | bool -> bool | Two inputs; chain for more |
| Logic | `map_state` | value -> `state` | Rows [16] per node; exact match; unmapped gives `unknown` (ADR-0005 item 4) |
| Logic | `map_colour` | state -> `colour` | Rows [16]; named colours from the colour table in the annex |
| Logic | `scale` | number -> number | Linear, clamp, min and max (SYS-032); min equal to max rejected |
| Logic | `math` | a, b -> number | add, sub, mul, min, max; saturating int32 |
| Logic | `hyst` | number -> bool | Threshold with hysteresis |
| Logic | `latch` | set, reset -> bool | One bit, RAM only |
| Logic | `delay` | any -> same | Delay by N ms. **A value that arrives while one waits replaces the waiting value** (newest wins); documented. |
| Logic | `debounce` | any -> same | Passes a value that stayed N ms |
| Logic | `stale` | any -> `bool` | True when no input for N ms. A failed source gives no input, so it becomes stale; the built-in indication of 4.1 level 3 is independent of it |
| Logic | `latest` | a, b -> same | The input with the later produced-at time (SYS-009) |
| Logic | `select` | cond, a, b -> same | number, colour, state |
| Light | `fx.solid` | colour | |
| Light | `fx.fade` | colour -> | Fade to the colour in N ms, curve linear or ease |
| Light | `fx.blink` | colour | On and off times |
| Light | `fx.pulse` | colour | Breathing |
| Light | `fx.gradient` | stops (2 to 4 colours) | Along the zone; optional rotation speed |
| Light | `fx.rotate` | colour | Chase or comet |
| Light | `fx.level` | level, colour, background | **Ring only** (not centre). Fill order and start LED as SYS-047; input `start` (default: the built-in orientation value; fixed 0 when the sensor is failed or the ring is flat) |
| Light | `fx.off` | | Clears the node's own zone and priority |

**Effect lifetime (normative, one rule set, tested per rule in T5 and T7):**
1. An `fx.*` node starts its effect when it receives its first value after enable.
2. A new value equal to the current one changes nothing and **does not restart** the effect (polls and heartbeats re-send equal values).
3. A new different value replaces the effect of the same node; a fade starts from the colour on the ring at that moment.
4. An effect ends on `fx.off` of the same zone and priority, on its `expiry_ms` (optional parameter), when its flow is disabled, or when its source goes `unknown` and the node has no input.
5. When the highest-priority effect on an LED ends, the next lower one shows. Same priority: the effect that started last wins.
6. Several enabled flows write to the same compositor; only priority and rule 5 decide.

**Gaps against the owner's wish, accepted for version 1 (to list in the ADR and the user guide):** no counters, no random values, no wall-clock or schedule nodes, no loops or feedback, no alpha blending, no custom curves, no button node, no Teams node.

### 4.4 Safety, security and limits (a flow cannot change any of these)

**Flash safety on the final frame (answers the Critical findings).** The check runs in `flow_safety` on the **composited frame sequence** that leaves the flow path, so it also covers event-driven toggling (a `select` or a push that flips two `fx.solid` nodes), `fx.rotate`, scrolling gradients, fades, and overlapping zones. Definition: annex section 10 (a swing detector per region on a luminance signal and a red signal; a flash is two consecutive changes of at least [10] percentage points of luminance or [5] of the red signal; at most [3] flashes whose second change is less than 1000 ms old; the candidate frame is committed only if it keeps every region within the limit, otherwise the previous output frame is held). The detectors see the output frames, so a release from a hold is tested like any other change. The validator also rejects flows that name a blink, pulse or rotation rate that can only violate this, so the author sees the problem at import. The run-time stage is the guarantee; the validator is a courtesy.

The 3 per second figure follows the usual guidance of "no more than three flashes in any one second" (WCAG 2.3.1 style, from memory, *(verify)*). **Owner decision of 2026-12-19 (Q-D): this is adopted as the working design basis.** It is a design choice, not evidence. `regulatory-check` was run on 2026-12-19 and wrote a guidance record (`docs/regulatory/technical-file/03-risk-and-safety/flow-flash-safety-basis.md`, matrix section "Regulatory check of plan 30", findings F34 to F37). **Which standard applies to a light indicator is still not established**, no standard text was read and nothing was measured. The numbers stay in brackets. The remaining analysis (the open work in section 4 of that record) is a **gate for `fx.*` code and for finalising R4**, not for drafting the requirements and the ADR.

**Limiter and reference frame (SW-011, Approved).** The compositor builds the *reference frame* for `led_out_set_reference` on every composed frame: per LED, the componentwise maximum over the **declared peak** of all active effects that cover it (solid: its colour; fade: the larger endpoint; blink and pulse: the on colour; gradient and rotate: the componentwise maximum of the stops over the zone, for every position; level: the arc colour over the whole arc). The reference is cleared when `frame_mux` switches to a device indication and set again on return. For `fx.level` the SYS-032 amendment applies: lit LEDs may dim at DEFAULT as the arc grows. T16 runs the real `led_out` at the DEFAULT and HIGH budgets.

**Input queue and storms.** Annex section 6, rules 5 to 7: each source has one slot that keeps the latest pending value (coalescing, so a dropped intermediate value never leaves an old state); event sources share an ordered queue of [16] entries whose overflow raises the flow fault (never a silent drop); rate limits count and log excess posts. An effect cannot be started more often than its node is activated.

**Time and count budget.** Each node runs at most once per event, so the cost is at most the node count; the earlier "[256] activations" figure is **removed** (it was unreachable). The enforced limit is **time**: one event at most [2] ms and one tick at most [5] ms, measured with an injected microsecond counter (a fake in tests); if exceeded, the flow fault indication shows and that flow is disabled. The figures are placeholders until the spike.

**Execution context.** One flow thread of lower priority than the cap and LED loop runs the event layer, the tick and the compositor; `frame_mux` is called from the main LED loop, which keeps the watchdog (C10). Network threads only enqueue. A hung flow thread cannot block the watchdog, and a missed deadline of the flow thread shows the fault indication.

**Hard limits (validator, enforced again at load):** file at most [16] KiB; at most [8] flows stored, [4] enabled; [64] nodes and [128] wires over all enabled flows; names and text at most [32] bytes; URL at most [128] bytes; other parameters at most [64] bytes; at most [16] concurrent effects; at most [4] poll sources.

**Parser contract.** Non-recursive; nesting at most [8]; duplicate keys rejected; invalid UTF-8, NUL and control characters rejected; no exponent numbers (as SW-001); unknown keys and unknown schema versions rejected. Strings shown on the page or in a log are limited to `[A-Za-z0-9 _.-]`, and are output-encoded on the page and escaped in logs. The **C validator is the oracle**: a host build of it checks the preset files, serves as the editor's reference, and a shared accept/reject corpus keeps any second implementation (editor) equal. The JSON Schema file documents the format and is checked against the corpus; it is not the validator.

**Credentials and hosts.**
- A flow names a *credential slot*. The slot holds user, token, **scheme `https` only when a credential is attached**, one host (lower-case, no trailing dot, no userinfo, IDN as punycode) and one port. The engine sends the credential only to an exact match of scheme, host and port. A flow URL with userinfo is rejected.
- No redirect is followed when a credential is attached. Without a credential, a redirect must keep the same scheme and host.
- Plain `http` with a credential is not allowed (this tightens SYS-007, which only requires a warning; the owner decides, Q-I). Plain `http` without a credential is allowed with the warning of SYS-007.
- **Host allow-list is default-deny.** A poll host must be on the list the user approved when enabling the flow. Loopback, link-local, the device's own address and multicast are always refused. The address is checked again at connect time (DNS rebinding). Imported flows list their hosts in the import summary; enabling adds them to the list.
- HTTPS polls verify the server certificate against the trust store of SYS-030 and need valid time (SYS-031): they wait for time and show the connection-error indication if time is missing.
- Export writes the slot name only. Import leaves the slot unbound.

**Who may change flows.** Import, enable, disable, delete, "restore presets" and the slot editor need the logged-in web session (SYS-016, ADR-0006, ADR-0039), a CSRF token on every state-changing request, and the rate limit of SYS-016. Imported flows start **disabled**. The page shows a summary generated from the stored compact form: every host, slot, zone, priority and node count, and any rejected construct. A test builds the summary from random flows and compares it with a model (T17). The summary cannot be hidden by a long name (names are limited, section above).

**Presets and user flows.** Presets are part of the signed image and pass the same validator at build time and at start. A user may copy a preset and edit the copy; "restore presets" reinstalls the shipped set and does not touch user copies.

**Recovery and faults.** A flow fault disables only that flow, shows the fault indication at the **first** fault, and keeps the web interface reachable. A flow that faults within [10] s of start is not enabled again at the next start (boot-loop guard). The user re-enables it from the page, or "restore presets" reinstalls the defaults. A factory reset (10 s press, SYS-041) removes user flows and slots. The button-based recovery path without the network is the factory reset only; a lighter path (safe mode) is Q-J.

**Persistence and update.** Flows are stored in the compact form in the settings store (ARCH-018) after validation, with checksum and power-cut safety. The save endpoint is rate-limited ([6] saves per hour) to bound flash wear. Run-time state is RAM only. The stored form carries the schema number. A new image migrates by a migration function per schema; a rolled-back older image finds a newer schema, disables those flows and shows the fault indication (it does not rewrite them). `flow_store_load` treats stored bytes as untrusted and is a fuzz target.

**Audit.** Log lines at flow enable, disable, import, delete, fault, clamp and safety-stage hold, each with flow id, a name limited as above, and a hash (first [8] hex digits of SHA-256 over the canonical export text). Fault and hold lines are rate-limited to [1] per [10] s per flow. No values, no credentials, no URLs with query strings. Engine and schema versions are shown in the page and the log (SYS-042).

**Privacy of sharing.** Export carries URLs and hosts of the flow, which may reveal internal servers. The page warns before export. `author` and `licence` are free text chosen by the user and are personal data of the user; they are optional (Q-F). The licence of shared flows is the owner's decision (Q-F).

**Resources (to measure, section 6 T13):** engine RAM [24] KiB, one stored flow at most [5] KiB compact, settings-area use at [8] flows at most [40] KiB and within the SYS-026 25 % margin, response buffer [8] KiB shared by serialised polls.

### 4.5 Flow format (version 1)

JSON text, UTF-8, at most [16] KiB. Canonical export: stable key order, no credentials, no device identity, no Wi-Fi data. Two exports of one flow are byte-identical; export of an imported foreign (non-canonical) file is the canonical form of the same flow.

```json
{
  "schema": "lumnal.flow/1",
  "name": "Jenkins job",
  "description": "Building, success, failure on the ring",
  "nodes": [
    {"id": "j", "type": "src.jenkins", "params": {"url": "https://ci.example.org/job/app", "interval_ms": 30000, "credential": "jenkins-main"}},
    {"id": "m", "type": "map_colour", "params": {"rows": [["success", "green"], ["failure", "red"], ["building", "blue"]]}},
    {"id": "fx", "type": "fx.solid", "params": {"zone": "ring", "priority": 3}}
  ],
  "wires": [["j.state", "m.in"], ["m.out", "fx.colour"]]
}
```

The example is shown with white space for reading. The golden file `sw/app/tests/flow_corpus/accept/jenkins_job.json` holds the same flow in the compact canonical form of annex section 2 (T1, T11). Ports of each node are in the annex.

### 4.6 Predefined flows (shipped in the image)

| Preset | Requirement it implements | Content |
|--------|---------------------------|---------|
| `default-status` | SYS-002, SYS-008, SYS-011 | `src.push` state, `map_colour`, effects per state, `unknown` at start |
| `jenkins-build` | SYS-007 | `src.jenkins`, `map_colour`, effects |
| `level-gauge` | SYS-032 | `src.push` or `src.poll`, `scale`, `fx.level` |
| `blink-on-failure` | example | Failure blinks red within the safety limit, then solid |
| `meeting-and-build` | example | Two sources, priority; the failed build above a busy light |

Each preset has golden frame tables written from the acceptance criteria of the requirement it implements; where the requirement gives no values, the table uses annex 11a (Q-L). Presets use the transparent colour `none` of `map_colour` to choose one effect per state. Where the requirement is Draft, the table records the text it was written from (requirement version or commit).
The `teams-busy-light` preset is not part of version 1.

### 4.7 Failure behaviour

| Failure | Behaviour |
|---------|-----------|
| Stored flow fails validation at start | That flow is disabled; fault indication; other flows and the web interface keep working |
| Time or queue overflow, or an internal error | Fault indication at the first occurrence; that flow disabled; never a stale green |
| Source fails ([3] successive polls) | Built-in error indication (4.1, level 3); the source node outputs `unknown` |
| No valid update for [5] min on a push-only source | Built-in stale indication |
| Safety stage violation | Last compliant frame held; counted; logged |
| All flows disabled | Idle pattern (documented) |
| Time not available | HTTPS polls wait; connection-error indication shown (SYS-031) |
| A stored flow does not load (any reason) | `load_failed` set; fault indication (also when every flow failed); other flows keep running |
| Flash write fails on save | Old flow set stays; page reports the error |
| Newer schema after an image rollback | Those flows disabled; fault indication |

## 5. Detailed implementation plan (increment 1a)

Nothing here starts before the owner approves this plan, the requirements R1 to R20 and the ADR. The photosensitivity analysis (Q-D, open work) gates the `fx.*` code and the safety stage (step 3) and the final R4; it does not gate steps 1 and 2.

**Increment 0, before code: spike.** Branch `spike/flow-engine` (never merged as-is). Measure engine RAM, compact flow size, event cost, tick time and the 36-LED send time on `native_sim` and the ESP32-C3 build; build all presets and the use-case list of A-F1 as flows. The result may change **Kconfig values only**, not the rules of the annex. Steps 1 and 2 use the bracketed values as Kconfig defaults and may start before the spike ends. `regulatory-check` ran on 2026-12-19 (guidance record only); the photosensitivity analysis (Q-D, open work) runs in parallel.

**Conventions.** `core` in ADR-0005 item 1 is read as "pure C, no Zephyr include", as `led_out.c` is; no `core/` directory is created. Pure modules take their limits from `flow_config.h`, which uses `CONFIG_LUMNAL_FLOW_*` when defined and the bracketed values as `#ifndef` fallbacks, so the host compile of `ci_sw.sh` works without Kconfig. The fuzz method is a **seeded mutation loop inside a ztest suite** (a fixed seed, [10000] mutants per run, a count set by an environment variable for the one-hour release run); no libFuzzer. The "no heap" check links the test with `-Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free` and fails when a wrapper is called after init. Seeds are logged.

### 5.1 Files to create (exact paths)

| Path | Step | Content |
|------|------|---------|
| `sw/app/src/led_rgb.h` | 1 | **New neutral header** with `struct led_rgb` only; `led_out.h` includes it (no behaviour change; the `led_out` suite must still build and pass) |
| `sw/app/src/flow/flow_config.h` | 1 | Limits with fallbacks (see above) |
| `sw/app/src/flow/flow_types.h` | 1 | Enums, `struct flow_value`, `struct flow_doc`, `struct flow_error`, `enum flow_err` (annex section 12) |
| `sw/app/src/flow/flow_parse.c/.h` | 1 | Syntax, charset, number grammar, unknown keys, duplicate keys, depth, limits on size and strings; resolves node type and port names to ids; fills `flow_doc` |
| `sw/app/src/flow/flow_validate.c/.h` | 1 | Semantics: ports, types, fan-in, unwired inputs, parameters, cycles, topological order (written into the doc), per-flow limits; plus the cross-flow check `flow_set_check` |
| `sw/app/src/flow/flow_export.c/.h` | 1 | Canonical writer (annex section 2) and compact form writer and reader (annex section 13) |
| `sw/app/src/flow/flow_nodes_logic.c` | 2 | Logic nodes of annex section 8 |
| `sw/app/src/flow/flow_engine.c/.h` | 2 | Engine, queue, timers, status, cost check; source and fx nodes enter as ports (stubs in tests) |
| `sw/app/src/flow/flow_fx.c/.h` | 3 | Effect table, compositor, reference frame (annex section 9) |
| `sw/app/src/flow/flow_safety.c/.h` | 3 | Flash stage (annex section 10) |
| `sw/app/src/flow/flow_hosts.c/.h` | 5 | Pure functions: authority normalisation, allow-list match, refused addresses (no network) |
| `sw/app/src/flow/flow_credentials.c/.h` | 5 | Pure slot table and `flow_cred_match(slot, scheme, host, port)`; storage is 1b |
| `sw/app/src/flow/presets/default-status.json`, `jenkins-build.json`, `level-gauge.json`, `blink-on-failure.json`, `meeting-and-build.json` | 5 | Presets, compact canonical form |
| `sw/app/src/frame_mux.c/.h` | 4 | Multiplexer and device indication frames (annex section 11) |
| `sw/app/src/flow_thread.c/.h` | 4 | Zephyr glue: the flow thread (`flow_engine_run` every [20] ms) and the lock; excluded from coverage like the main loop, run by the native_sim app build |
| `sw/app/src/main.c` (change) | 4 | Registers the frame hook (5.3) |
| `scripts/flow_presets_to_c.py` | 5 | Turns `presets/*.json` into `flow_presets_data.c` at build time (CMake `add_custom_command`); own test in `scripts/tests/` |
| `scripts/flow_corpus_to_c.py` | 1 | Turns `flow_corpus/**` into a header read by the suites (no file access from ztest); own test |
| `scripts/requirements-ci.txt` (new) | 1 | `jsonschema`; `ci_sw.sh` installs it with the other pip packages |
| `sw/app/tools/flow_validate_cli.c` | 1 | Host command line wrapper. `flow_validate_cli [--canonical] FILE`: exit 0 and (with `--canonical`) the canonical text on stdout when the file is valid; exit 2 and one line `FLOW_ERR_x node=N offset=N` on stderr when it is not; exit 3 for an unreadable file |
| `scripts/build_flow_tools.sh` | 1 | Builds the CLI into the scratch build folder; own test in `scripts/tests/` |
| `scripts/check_flow_presets.py` | 5 | Runs the CLI over `presets/*.json`; own test `scripts/tests/test_check_flow_presets.py` (one valid, one invalid preset, one mutant that skips the check) |
| `scripts/check_flow_schema.py` | 1 | Checks that `docs/schema/lumnal-flow-1.schema.json` accepts every file in `flow_corpus/accept/` and rejects every file in `flow_corpus/reject_schema/` (cases that a schema can express); own test; uses `jsonschema` |
| `scripts/check_flow_corpus.py` | 1 | Runs the CLI over `flow_corpus/`: each `accept` file exits 0 and re-exports to itself, each `reject` file exits 2 with the `FLOW_ERR_*` code in its file name; own test |
| `docs/schema/lumnal-flow-1.schema.json` | 1 | Format documentation |
| `sw/app/tests/flow_corpus/accept/*.json`, `reject/*.json`, `reject_schema/*.json` | 1 | Shared corpus; each reject file name starts with the `FLOW_ERR_*` code it must give |
| `sw/app/tests/flow_parse/`, `flow_validate/`, `flow_engine/`, `flow_fx/`, `flow_safety/`, `flow_mux/`, `flow_hosts/`, `flow_presets/` | 1 to 5 | One ztest suite each (`CMakeLists.txt`, `prj.conf`, `testcase.yaml`, `src/main.c`), as `sw/app/tests/led_out/` |
| `sw/app/Kconfig.lumnal` (change) | 1 | `LUMNAL_FLOW_*` limits |
| `sw/app/CMakeLists.txt` (change) | 4 | Add `flow/*.c` and `frame_mux.c` to the app |
| `sw/app/src/power_cap_zephyr.c/.h` (change) | 4 | One new call, see 5.3 |
| `scripts/check_led_choke_point.py` (change) | 4 | **New rule** next to the existing `led_driver` rule, which stays: scanning every `.c` and `.h` under `sw/app/src`, only `frame_mux.c` (and `led_out.c`, `led_out.h`, which define them) may name `led_out_submit` and `led_out_set_reference`; files under `flow/` may include `led_rgb.h` but not `led_out.h`. Negative tests in `scripts/tests/test_check_led_choke_point.py` with fixture files that break each rule |
| `scripts/ci_sw.sh` (change) | 1 to 5 | `PURE_C` gets the pure flow modules (host compile, clang-tidy); the 100 % statement and branch list gets `flow_validate.c`, `flow_parse.c`, `flow_safety.c`, `flow_hosts.c`; the generic 90 % and 80 % rule covers the other flow files; the flow suites; `check_flow_schema.py`; `check_flow_presets.py` |
| `scripts/run_mutants.sh`, `sw/app/tests/mutants/mutants.json` (change) | 1 to 5 | Mutants of M1 for the C files (the Python checks are covered by their own negative tests, since `run_mutants.sh` patches only `sw/app`) |

### 5.2 Data structures and signatures (contracts; byte layout of the stored form is annex section 13)

```c
#include "led_rgb.h"   /* struct led_rgb { uint8_t r, g, b; } (new neutral header, 5.1) */

enum flow_type { FLOW_T_EVENT, FLOW_T_BOOL, FLOW_T_NUMBER, FLOW_T_COLOUR, FLOW_T_STATE, FLOW_T_TEXT };

struct flow_value {
	enum flow_type type;
	bool valid;
	bool transparent;               /* colour 'none' */
	uint32_t produced_ms;
	int32_t num;                    /* number, bool (0/1), state id, event count */
	struct led_rgb colour;
	char text[LUMNAL_FLOW_TEXT_MAX + 1]; /* 32 + NUL */
};

/* Amended 2026-12-20 (owner approval, journal 2026-12-20-plan-30-5-2-flow-error-amendment.md): the core holds no
 * text, so no offset. node_a is the canonical index of the node at fault, or the source node of a wire; node_b is
 * the destination node of a wire, FLOW_NODE_NONE (0xFFFF) when the error is not on a wire. The text adapter maps
 * the index to a byte offset (SW-023). */
#define FLOW_NODE_NONE 0xFFFFu
struct flow_error { enum flow_err code; uint16_t node_a; uint16_t node_b; };
/* Adapter error (text or compact input, outside the core, ADR-0042): the core error plus the byte offset in the input (SW-023). */
struct flow_input_error { struct flow_error core; uint32_t offset; };

struct flow_node { uint8_t type; char id[17]; uint8_t n_in; uint8_t in_wire[LUMNAL_FLOW_MAX_IN]; /* wire index or 0xFF */ uint16_t params_off, params_len; };
struct flow_wire { uint8_t from_node, from_port, to_node, to_port; };

/* All arrays are sized by flow_config.h; no pointer points into the input text.
 * After flow_validate the nodes and wires are in canonical order (annex section 2). */
struct flow_doc {
	char name[33], description[129], author[33], licence[33], version[17];
	uint8_t n_states;  char state_name[LUMNAL_FLOW_STATES_MAX][17];
	uint16_t n_nodes;  struct flow_node nodes[LUMNAL_FLOW_NODES_MAX];
	uint16_t n_wires;  struct flow_wire wires[LUMNAL_FLOW_WIRES_MAX];
	uint16_t pool_len; uint8_t pool[LUMNAL_FLOW_POOL_MAX];
};

int  flow_parse(const char *text, size_t len, struct flow_doc *out, struct flow_input_error *err);   /* 0 or -EINVAL; syntax, charset, numbers, keys, limits of size and strings; resolves type and port names */
int  flow_validate(struct flow_doc *doc, struct flow_error *err);                               /* semantics; rewrites doc in canonical order */
/* Cross-flow limits, checked one document at a time (update 2026-12-19: no two documents are resident together). */
int  flow_set_add(struct flow_set_acc *acc, const struct flow_doc *doc, struct flow_error *err);   /* first call after memset of acc */
int  flow_set_end(const struct flow_set_acc *acc, struct flow_error *err);
int  flow_export_text(const struct flow_doc *doc, char *buf, size_t cap, size_t *len);          /* canonical; -ENOSPC if cap too small */
int  flow_export_compact(const struct flow_doc *doc, uint8_t *buf, size_t cap, size_t *len);
int  flow_import_compact(const uint8_t *buf, size_t len, struct flow_doc *out, struct flow_input_error *err); /* checks length and CRC, then flow_validate */

/* Engine (opaque struct flow_engine is defined in flow_engine.h with fixed arrays; struct flow_fx_ctx in flow_fx.h) */
struct flow_engine_config {
	uint32_t (*cost_us)(void *user);                /* microsecond counter; a fake in tests */
	void (*lock)(void *user); void (*unlock)(void *user);  /* optional, NULL in tests */
	void *user;
	struct flow_fx_ctx *fx;
};
struct flow_status { bool fault; uint8_t faulted_flows; /* bit per enabled flow */ bool src_error; bool src_stale; uint32_t posts_coalesced; uint32_t overruns; };
int  flow_engine_init(struct flow_engine *e, const struct flow_engine_config *cfg);
/* The enabled flows, one document at a time (update 2026-12-19). begin and add only stage and check, so a failure leaves the running image unchanged; commit swaps the image under the lock, increments the load generation, assigns source ids (generation << 8 | index; all src.push nodes share index 0), sets source `state` outputs to valid `unknown`, runs the initial pass (annex 6.0) and clears the faults. */
int  flow_engine_load_begin(struct flow_engine *e, uint32_t now_ms);
int  flow_engine_load_add(struct flow_engine *e, const struct flow_doc *doc, struct flow_error *err);
int  flow_engine_load_commit(struct flow_engine *e);
void flow_engine_note_load_failure(struct flow_engine *e);   /* glue: a stored flow did not load; shows the fault indication */
int  flow_engine_source_info(const struct flow_engine *e, uint8_t index, struct flow_source_info *out);
/* One value to one output port of a source node. -ENOSPC: event queue full (fault raised). */
int  flow_engine_post(struct flow_engine *e, uint16_t source_id, uint8_t port, const struct flow_value *v);
void flow_engine_post_error(struct flow_engine *e, uint16_t source_id);
void flow_engine_run(struct flow_engine *e, uint32_t now_ms);   /* events, then timers, then effect commands */
void flow_engine_status(const struct flow_engine *e, struct flow_status *out);

/* Effects. Field use of struct flow_fx_cmd per kind: annex section 9. */
enum flow_fx_kind { FX_SOLID, FX_FADE, FX_BLINK, FX_PULSE, FX_GRADIENT, FX_ROTATE, FX_LEVEL, FX_OFF };
struct flow_fx_cmd { uint16_t node; enum flow_fx_kind kind; uint8_t zone, priority; uint32_t expiry_ms;
                     struct led_rgb colour; struct led_rgb stops[4]; uint8_t n_stops; int32_t a, b, c; };
void flow_fx_init(struct flow_fx_ctx *c);
int  flow_fx_apply(struct flow_fx_ctx *c, const struct flow_fx_cmd *cmd, uint32_t now_ms);   /* start, replace, or ignore an equal value (lifetime rules 1 to 3); colour none stops the node's effect */
void flow_fx_stop_node(struct flow_fx_ctx *c, uint16_t node);
void flow_fx_stop_all(struct flow_fx_ctx *c);
bool flow_fx_render(struct flow_fx_ctx *c, uint32_t now_ms, struct led_rgb *frame, struct led_rgb *reference, uint16_t n_led);  /* true when the frame differs from the previous one */
bool flow_fx_any_opaque(const struct flow_fx_ctx *c);           /* idle test: any opaque LED in the last frame */
/* Logical to chain index map (identity by default; a board fact supplied through app_config): */
void flow_fx_set_index_map(struct flow_fx_ctx *c, const uint8_t *map, uint16_t n_led);

/* Safety (annex section 10) */
enum flow_safety_result { FLOW_SAFETY_PASS, FLOW_SAFETY_HELD };
void flow_safety_init(struct flow_safety *s);
enum flow_safety_result flow_safety_filter(struct flow_safety *s, uint32_t now_ms, const struct led_rgb *in, struct led_rgb *out, uint16_t n_led);

/* Multiplexer */
enum device_pattern { DP_NONE, DP_START, DP_AP, DP_CONNECTING, DP_CONN_LOST, DP_UPDATE, DP_RESET };
struct frame_mux_inputs { bool device_off; enum device_pattern pattern; };
int  frame_mux_init(struct frame_mux *m, struct led_out_ctx *lo, struct flow_engine *e, struct flow_fx_ctx *fx,
                    struct flow_safety *sf, const struct frame_mux_inputs *(*get_inputs)(void *user), void *user);
enum led_out_result frame_mux_step(struct frame_mux *m, uint32_t now_ms);   /* see 5.3 */

/* Pure host and slot functions */
struct flow_host_ctx { const char *own_names[4]; uint32_t own_ipv4; };       /* what the device calls itself */
struct flow_host_entry { char host[65]; uint16_t port; };
struct flow_cred_slot { char name[17]; char host[65]; uint16_t port; };       /* scheme is always https */
/* authority = "host[:port]" as in a URL without userinfo. Lower-cases, removes one trailing dot, applies default_port.
 * Rejects: '@', IPv6 literals, IPv4 in any form but canonical dotted decimal, empty host. Returns 0 or -EINVAL. */
int  flow_host_normalise(const char *authority, uint16_t default_port, char *host_out, size_t cap, uint16_t *port_out);
bool flow_host_refused(const char *host_norm, const struct flow_host_ctx *self);   /* loopback, link-local, multicast, "localhost", own names and address */
bool flow_host_allowed(const struct flow_host_entry *list, size_t n, const char *host_norm, uint16_t port);
int  flow_cred_match(const struct flow_cred_slot *slot, const char *scheme, const char *authority); /* normalises authority itself; 0 or -EACCES (also for userinfo, other port, scheme other than https) */
```

`source_id` is the index of a source node in the engine's source table, assigned in `flow_engine_load` in node order over the enabled flows; glue code (1b) keeps the ids it was given; `port` is the output port index of annex section 8. One push endpoint delivers each value to every `src.push` node. The preset JSON enters the firmware through `flow_presets_data.c` (generated).

### 5.3 The hook into the existing loop (step 4)

`led_out_submit` has no caller today. The limiter context `lo` is static in `power_cap_zephyr.c` and reachable through `power_cap_zephyr_led_out()`; the main loop is `power_cap_zephyr_pass()` called from `power_cap_zephyr_run()`. Step 4 adds `void power_cap_zephyr_set_frame_hook(void (*hook)(void *user, uint32_t now_ms), void *user)`, and `power_cap_zephyr_pass()` calls the hook once, before the first `led_out_poll`. `main.c` registers a function that calls `frame_mux_step`. The `power_cap_zephyr` suite gets a test for the hook (called once per pass, before the first poll, none registered gives the old behaviour). The flow thread (`flow_thread.c`, 5.1) runs `flow_engine_run` every [20] ms under the lock; the engine posts effect commands to `flow_fx`. **Update 2026-12-19:** the **flow thread renders** (`flow_fx_render` at the end of each `flow_engine_run`) and publishes the composed frame, its reference and the status in one short lock section. **`frame_mux_step` runs in the main loop** and keeps its own 20 ms tick: when at least [20] ms have passed since its last tick it runs one tick (no catch-up of several), in which it copies the published block (bounded lock wait; a lock miss or a frozen heartbeat for [3] ticks forces the fault indication), chooses the candidate frame by the precedence of annex section 11, calls `flow_safety_filter` exactly once on the candidate with the flag `holdable` (device indications are observed and never held), sets or clears the reference frame (the previous one while held; cleared whenever a device indication or the idle frame is shown), and calls `led_out_submit`. Details: `docs/architecture/flow-engine-detailed-design.md` sections 6.5 and 9. A static frame is submitted again every [1000] ms. Device indication frames are built in the mux and pass through the safety stage in tests, not in the product path (they are flash-safe by construction). A hung flow thread leaves the last effects in place; the engine's own watchdog is the cost check, and a missed deadline of [3] consecutive ticks sets the flow fault. Step 4 begins by reading `power_cap_zephyr.c` and `main.c` again and records any difference from this section in its change.

### 5.4 Order of work (each step ends with passing tests and a reviewed change)

1. `flow_config.h`, types, parser, validator, set check, canonical and compact export, annex, corpus, CLI, schema check, `ci_sw.sh` entries. Tests T1, T2 (parser and validator), T11, T23, M1 for these files.
2. Logic nodes and the engine with queue, timers, cost check and status; source and fx nodes as test stubs. Tests T3, T4, T15, T18, T20, T21.
3. Effects, compositor, reference frame and flash stage. **Gated by Q-D (open work).** Tests T5, T6, T7.
4. `frame_mux`, device indication frames, the hook, the new choke-point rule. Tests T8, T16, T24.
5. Presets, pure host and slot functions. Tests T9, T10 (pure cases), M1.
6. (1b) Source glue, credential storage, store, page, summary, user documentation, glossary, CHANGELOG; plan 31.
7. (increment 2) Editor plan, own EGM review.

## 6. Test and verification plan

Zephyr ztest on `native_sim/native/64`, suites under `sw/app/tests/flow_*` (names in 5.1), run by `scripts/ci_sw.sh`. TC numbers are assigned when the requirements are drafted; every test cites its TC. Seeds are fixed and logged.

| Label | Step | Level | What | Pass criterion |
|-------|------|-------|------|----------------|
| T1 | 1 | Unit | Parser and validator: every limit one over and at the limit; each `FLOW_ERR_*` code by a corpus file (unknown schema, node, port, key; duplicate key and id; fan-in; unwired; cycle; type mismatch; number grammar; charset; UTF-8; depth); the Jenkins example as golden vector, text and compact bytes; required and optional parameters and every range of the annex parameter table, one over and at the limit | Each reject file gives its named code; nothing is stored on error |
| T2 | 1 | Fuzz | Seeded mutation loop over `flow_parse`, `flow_validate` and `flow_import_compact`, [10000] mutants per run, one hour before release (SW-003) | No crash, hang or sanitizer finding |
| T3 | 2 | Unit | Each logic node: normal, edge, invalid inputs; `delay` replacing rule; `stale`; `latest` with produced-at times; `scale` rounding and inversion; `math` saturation; `hyst` initial output | Exact outputs; coverage as in `ci_sw.sh` |
| T4 | 2 | Property | Random valid graphs at the limits and random event sequences against a **reference interpreter** written in the test; a wrapped `malloc` fails the test (if `--wrap` is unusable on native_sim with ASan, step 2 records the replacement: a malloc counter checked before and after) | Same outputs; each node once per event; no heap call after init; cost clock stays within budget |
| T5 | 3 | Unit | Each effect by the arithmetic of annex section 9 (fade ease, blink phase and transparency, pulse, gradient and rotation, rotate tail, level at 0, 25, 50, 51.6, 75, 100 % and several `start` values), lifetime rules 1 to 6 | Exact frame values |
| T6 | 3 | Unit | Flash stage: 10 Hz blink; **event-driven toggling through the compositor**; rotation and gradient scroll; overlapping zones; red alternation; steady frames; the four device indications; release from a hold | Never more than [3] flashes per second in any region on the output; steady frames and device indications pass unchanged |
| T7 | 3 | Unit | Priorities, expiry, same-priority rule, transparency | Highest opaque priority wins per LED |
| T8 | 4 | Integration | Precedence of annex section 11 (off, device pattern, fault, error, stale, flow, idle); the six device patterns use test placeholder frames, so T8 tests selection and reference handling, not appearance; reference frame set and cleared on a mux switch; one safety call per 20 ms tick; static frame refresh | New choke-point rules pass and their negative tests fail on the fixtures; frames match |
| T9 | 5 | Golden | Each preset against golden frame tables. Where the requirement gives no values (SYS-002 "a default appearance"), the table uses the working appearance of annex 11a, which the owner approves or replaces (Q-L). **No difference allowed** between table and frames; a wrong table is changed in the same change as the requirement | Identical frames |
| T10 | 5 / 1b | Security | Pure cases (5): slot match on scheme, port, host case, trailing dot, userinfo, IDN given as punycode, refused addresses. Network cases (1b): redirects, rebinding at connect, oversize answer, `http` with a credential, no time for HTTPS | Credential never matched wrongly; network cases in plan 31 |
| T11 | 1 | Unit | Export: canonical and byte-identical on repeat; round trip of a non-canonical foreign file; compact form round trip; no credential in the output | Byte comparison |
| T12 | 1b | Unit | Store: power cut at each write step, corrupt checksum, full store, save rate limit | Old set valid or fault shown |
| T13 | spike | Target (bench) | Engine RAM, event cost, tick time, 36-LED send time, settings-area use, stress test with flows, TLS, update and LED | Within 4.4 figures; **not run** until the spike and board build exist |
| T14 | 1b / 2 | Demonstration | A person builds the three example flows from the user documentation | Steps work as written |
| T15 | 2 | Unit | Queue: coalescing of a state source; event queue overflow gives the fault; rate limit counts and logs; a storm of pushes | No stale value, no stale green, bounded memory |
| T16 | 4 | Integration | Real `led_out` at DEFAULT and HIGH budgets with a growing level arc plus a second effect; pulse peak; a recording frame sink (a new stub for `led_driver_send`, as `led_driver_stub.c`) | Scale constant as SW-011 criterion 10 requires; `fx.level` dims at DEFAULT as documented |
| T17 | 1b | Security | Summary against a model written in the test; login and CSRF; XSS and log injection strings | Plan 31 |
| T18 | 2 | Unit | `now_ms` near 2^32 for `delay`, `debounce`, `stale`, `src.timer` stub and the safety window | Same behaviour as without wrap |
| T19 | 1b | Integration | Update with stored flows, rollback, factory reset removes flows and slots | Plan 31 |
| T20 | 2 | Unit | Initial state: invalid outputs, first frame `unknown` (SYS-011), `stale`, `latch`, `hyst` start values | As annex section 6 |
| T21 | 2 | Unit | Fault never shows stale success: time overrun, queue overflow, internal error | Fault frame at the first occurrence |
| T22 | 1b | Unit | Boot-loop guard, recovery, "restore presets" | Plan 31 |
| T23 | 1 | Script | `check_flow_schema.py` accepts the accept corpus and rejects `reject_schema` | Script exits 0; its own negative test passes |
| T25 | 1 | Script | `check_flow_corpus.py`: the CLI accepts every `accept` file and re-exports it byte-identically, and rejects every `reject` file with the code in its name; `build_flow_tools.sh` builds the CLI | Script exits 0; its own test passes |
| T26 | 1 | Regression | `led_rgb.h` split: the `led_out` and `power_cap_zephyr` suites build and pass unchanged | Existing suites pass |
| T24 | 4 | Unit | `power_cap_zephyr` hook: called once per pass before the first poll; none registered gives the old behaviour | Existing suite plus new cases pass |
| M1 | 1 to 5 | Mutation | `flow_validate.c` (skip cycle or fan-in check, off-by-one limits), `flow_parse.c` (accept duplicate keys), `flow_safety.c` (raise rate, wrong window), `flow_hosts.c` (skip port check), the choke-point rule | Each mutant fails a suite |

The requirement-to-test matrix is part of the requirement drafts (each R lists its T); `check_traceability.py` enforces it once TC IDs exist.

**Hardware verification:** none; no hardware change. The photosensitivity assessment is an analysis (Q-D) and is **not run**.
**Not shown by this plan:** usability of the graphical editor (increment 2); anything about the network, web page, store and credential storage (increment 1b); timing and memory on the target (spike, T13); behaviour with a real Jenkins server; Teams.

## 7. Risks and open questions

Risks are to be added to `docs/risk/risk-register.md` when the requirements are drafted (RISK-nnn assigned then).

| ID | Risk | Mitigation |
|----|------|------------|
| Rk1 | Imported flow exfiltrates a token or probes the LAN | Slots bound to scheme, host, port; default-deny host list; refused addresses; disabled on import; summary (4.4, T10, T17) |
| Rk2 | Flashing harms a photosensitive person | Safety stage on the final frame; analysis gate (4.4, T6, Q-D) |
| Rk3 | A flow hides a real fault | Built-in error and stale; device patterns; fault indication; no flow-visible device layer (4.1, T8, T21) |
| Rk4 | Combinatorial test growth | Closed node set; reference interpreter; golden frames; mutation (T4, T9, M1) |
| Rk5 | RAM, flash or time over budget | Spike gate; Kconfig limits; time budgets (4.4, T13) |
| Rk6 | Users cannot read a graph | Summary; descriptions; editor in increment 2 |
| Rk7 | Format becomes a compatibility burden | Schema string, migration function, annex as interface (T19) |
| Rk8 | Scope creep to full Pd | Closed set; gap list in 4.3; ADR non-goals |
| Rk9 | Built on Draft requirements that later change | Golden tables record the source text; a change of the text changes the table in the same change |
| Rk10 | Hostile or malformed stored data after corruption | `flow_store_load` fuzzed; checksum; disable on fail |
| Rk11 | Flow thread starves or races the LED loop | One queue; only `frame_mux` writes frames; watchdog stays in the LED loop (4.4) |

**Questions for the owner: answered on 2026-12-19 ("I approve all"): the defaults below stand, Q-L and Q-M as stated, Q-D in part (analysis open), Q-H closed.** The text of this plan is therefore the default and is what an implementation builds: Q-C default-deny hosts; Q-I plain `http` with a credential refused; Q-K `latest` node plus priority; Q-A [64] nodes and [4] enabled flows; Q-B priority only; Q-E no button node; Q-F `author`, `licence` and `version` optional, no signature; Q-G the name "flow"; Q-J factory reset is the only recovery path. An answer that differs changes the plan and the affected requirement drafts before approval.

- **Q-D (decided in part, 2026-12-19).** Working basis adopted (3 flashes per second, 10 % luminance, 5 % red, on the final frame). **Still open:** which standard applies, and the analysis in the record `flow-flash-safety-basis.md` section 4. It gates `fx.*` code and the final R4, not the drafting of R1 to R20 and the ADR.
- **Q-H (decided, 2026-12-19).** The engine enforces the built-in error and stale indication; no flow can remove it. Closed.
- **Q-C (decided in this draft, confirm).** Default-deny host list for polls (recommended, built in). Confirm.
- **Q-I.** Plain `http` with a credential: refuse (recommended, stricter than SYS-007) or allow with the warning of SYS-007?
- **Q-K.** SYS-009 "latest produced wins" becomes the `latest` node plus priority. Presets use `latest` where two sources feed one state. Confirm that this keeps your intent, or amend SYS-009.
- **Q-A.** Are [64] nodes and [4] enabled flows enough?
- **Q-B.** Priority only, no alpha blending in version 1 (recommended)?
- **Q-E.** A button node as a flow trigger in a later version. Not in version 1. OK?
- **Q-F.** Do shared flows carry `author`, `licence`, `version` (optional, recommended)? What licence do shared flows get?
- **Q-G.** Name: "flow" (Homey term) or "rule" or "scene"? Needs the glossary before the schema string is frozen.
- **Q-J.** A lighter recovery path than a factory reset (safe mode on a button combination) later?
- **Q-L (new, owner).** Default appearance of the six job states (SYS-002 gives none). The plan proposes the table in annex 11a (unknown: white 20 %, building: blue rotate, success: green, unstable: yellow, failure: red blink at 1 Hz, aborted: purple). Approve or change. It sets the golden frames of the presets (T9).
- **Q-M (new, owner).** The six device patterns of SYS-018 (start, access point, connecting, connection lost, update, reset) have no frames. Step 4 uses test placeholders. The real patterns must be distinct from all job states and pass a blind test; they need your decision and a SYS-018 amendment before release, not before step 4.

## 8. Rollout / rollback and traceability

**Requirement drafts to write with skill `write-requirements` after approval of this plan (none exist yet).** Parents are checked against the repo text.

| Label | Draft title | Parent |
|-------|-------------|--------|
| R1 | The device shall store, validate and run flows from a closed set of node types, with the effect-lifetime rules of 4.3 | NEED-004, NEED-007 |
| R2 | The device shall reject any flow that breaks a limit, cycle, fan-in or type rule, with a named error | SYS-005 |
| R3 | The flow parser, validator and store loader shall be fuzzed | SW-003 |
| R4 | The device shall limit flashing on the composited output (definition from the Q-D analysis) | SYS-001, SYS-018; new NEED for photosensitive safety to be drafted (NEED-003 is not a safety need) |
| R5 | Device off, device patterns and the built-in error and stale indication shall outrank flows; all frames shall pass the limiter; the reference frame is derived from the active effects | SYS-017, SYS-018, SYS-010, SYS-033, SW-011 |
| R6 | The device shall export a flow in canonical form without credentials, device identity or Wi-Fi data | NEED-016, SYS-041 |
| R7 | An imported flow shall start disabled and its summary shall list every host, slot, zone and priority | SYS-005, SYS-016 |
| R8 | A credential shall be sent only to its slot's scheme, host and port; hosts need approval; refused addresses | SYS-004, SYS-007, SYS-041 |
| R9 | The device shall ship presets that give the behaviour of SYS-002, SYS-007, SYS-008, SYS-011, SYS-032 | NEED-004, NEED-006 |
| R10 | A flow fault shall show the fault indication at the first fault and keep the device reachable | SYS-027, SYS-018 |
| R11 | Engine resources and time shall stay within limits, and the engine shall not block the watchdog | SYS-026, SW-011 |
| R12 | The device shall log flow changes, faults and safety holds, rate-limited, with the flow hash | SYS-042 |
| R13 | User documentation shall describe every node and the three example flows in ASD-STE100 style | NEED-016 |
| R14 | Flow storage shall survive power cut, update and rollback without a partial flow running | SYS-019, SYS-029 |
| R15 | Flow management endpoints shall need login and a CSRF token; imported strings shall be encoded | SYS-016, SYS-039 |
| R16 | Every source shall produce `unknown` until its first valid value; produced-at times drive `latest` | SYS-011, SYS-009 |
| R17 | A factory reset shall remove user flows and credential slots (amends SYS-041) | SYS-041 |
| R18 | The input queue shall not drop events silently; overflow shall give the fault indication | SYS-005, SYS-010 |
| R19 | `fx.level` shall follow SYS-032 and SYS-047 including the start LED input | SYS-032, SYS-047 |
| R20 | HTTPS polls shall verify certificates and wait for time | SYS-030, SYS-031 |

**IDs assigned on 2026-12-19 (drafts, waiting for the owner):** R1 = SYS-056, R2 = SW-012, R3 = SW-013, R4 = SYS-057, R5 = SYS-058, R6 = SYS-059, R7 = SYS-060, R8 = SW-014, R9 = SYS-061, R10 = SYS-062, R11 = SW-015, R12 = SW-016, R13 = SYS-063, R14 = SW-017, R15 = SW-018, R16 = SW-019, R17 = SYS-041 (amendment), R18 = SW-020, R19 = SW-021, R20 = SW-022. New needs: NEED-024 (flows), NEED-025 (light effects that cannot harm). Risks: RISK-062 to RISK-066. Architecture: ARCH-020. Test cases: TC-351 to TC-370 (T-label to TC mapping in each TC). ADR-0040 was Proposed and is Accepted since the owner's answer.

**Existing records that change when the owner approves (all Draft except SYS-032 and SW-011):** SYS-002 and SYS-008 (behaviour comes from flows), SYS-009 (`latest` node),
SYS-010 and SYS-033 (engine-enforced, or Q-H), SYS-011, SYS-014 and SYS-015 (web interface), SYS-016 (flow endpoints), SYS-018 (fault and idle patterns), SYS-027, SYS-041, SYS-047, SW-001 (limits per node), SW-011 (compositor reference frame; no change of its Approved text is planned, the plan only uses it), ARCH-012, ARCH-013, ARCH-014 and a new ARCH item for the flow engine.
**ADR:** new ADR supersedes ADR-0005 items 1, 6 and 8 (item 7 stays) and keeps items 2 to 5 by reference; the ADR gets a table of what is kept and what is replaced. ADR-0005 gets a "Superseded in part by" line only when the owner accepts the new ADR.

**Other items:** `CHANGELOG.md` (`[Unreleased]`, Added), `docs/user/glossary.md` (flow, node, wire, zone, effect, credential slot) **before** the user documents, `docs/regulatory/` (`regulatory-check` **at approval**, not after: flow import is a new input surface for CRA, photosensitivity, personal data in `author`), SBOM (own parser; any library is listed), diagrams in `docs/diagrams/` (`write-diagrams`), risk register entries, `python3 -I scripts/check_traceability.py` and `python3 -I scripts/check_docs_style.py`.

**Increment 1b** (plan 31) is written when the plans for the extractor, the push endpoint, the web server and login, the settings store and the HTTP client exist; until then the flow engine runs only in tests and in the app build with test presets.

**Rollback:** increment 0 is a spike branch only. Nothing is shipped that the flow engine replaces, because no status code exists yet; ADR-0005 stays Accepted until the new ADR is accepted. If the spike shows that the limits cannot meet SYS-026 or the time budgets, re-plan: reduce the node set and limits first; the fall-back is to implement ADR-0005 (path, table, scale) as written. Each step of section 5 is a separate reviewed change that can be reverted alone.

## 9. Goldfish review, round 1 (summary; full record in RV-039)

Four stateless goldfish: comprehension, and three antagonistic lenses (safety and security; testability and NFRs; integration and dependencies).
The comprehension goldfish rebuilt the intent correctly and found factual errors that this revision fixes: greenfield (no mapper code), the choke-point script (new rule, not an edit), Draft status of the requirements, loose parents, node-semantics gaps.
Findings accepted and changed in this revision: flash safety on the final frame (Critical x2); effect lifetime and port rules; silent drop of events and the unreachable activation budget; fault indication at the first fault and recovery; greenfield baseline and T9; choke-point rule; reference frame; credential host binding, default-deny hosts, authentication and CSRF, encoding, summary test; SYS-009, SYS-010, SYS-032, SYS-040, SYS-041, SYS-017 interactions; storage, resource and threading budgets; migration and rollback; test additions T15 to T22; ADR scope.
Findings accepted as open questions (owner decision): Q-D and Q-H were decided on 2026-12-19 (Q-D in part, see section 7); Q-I and Q-K remain.
Findings rejected or reduced: none rejected outright. "Closed node set versus Pd" is kept as a conscious scope decision with a gap list (4.3) rather than adding counters, random and schedule nodes now. "Editor hosted outside the device" stays rejected for version 1.
