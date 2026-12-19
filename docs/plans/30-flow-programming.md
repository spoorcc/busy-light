# 30 -- Flow-based programming of the light (design doc)

- **Status:** Draft, revision 2 (after goldfish round 1, see section 9). Not approved. Only the owner approves.
- **Date:** 2026-12-19  **Owner:** Ben Spoor
- **Area:** sw (engine, flow format, presets), later web (editor); docs
- **Requirements addressed (status read from the repo on 2026-12-19):** Approved: SYS-032, SW-011. **Draft:** NEED-004, NEED-007, SYS-002, SYS-006, SYS-007, SYS-008, SYS-009, SYS-010, SYS-011, SYS-017, SYS-018, SYS-033, SYS-040, SYS-041, SYS-047. New requirements are drafted in section 8 (R1 to R20); they do not exist yet.
- **Decision record:** a new ADR is needed (section 3). It supersedes ADR-0005 items 1, 6, 7 and 8 and keeps items 2 to 5 by reference (section 8). ADR-0005 is Accepted and immutable. The next free ADR number is ADR-0040 (the folder holds ADR-0001 to ADR-0039; ADR-0031 and ADR-0032 do not exist and are not reused).
- **EGM review record:** round 1 in `docs/reviews/RV-039-plan-30-goldfish.md`. Round 2 (implementation readiness): **NO-GO** on the first revision; gaps in structs, ports and tests were closed afterwards and the pass has not been repeated. See the record.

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

**In scope (increment 1):** flow format, validator, engine, node catalogue, compositor with priorities, safety stage, predefined flows,
import and export (JSON), storage, a minimal authenticated list/enable/import/export page, user documentation.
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
- A-F3: Compact stored form of a [64]-node flow fits [4] KiB. Engine RAM fits [8] KiB. **Poll and TLS buffers are not in that figure**: polls run one at a time (serialised), share one [8] KiB response buffer, and obey SW-002 (two TLS sessions).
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
3. **Built-in source error and stale indication.** The engine, not the flow, enforces it. If any enabled source node fails ([3] successive polls fail: SYS-010) or is stale (SYS-033: no valid update or heartbeat for [5] min where a push is the only source), the connection-error or stale indication shows over the flow output, until the source is valid again. A user flow cannot remove this. Rationale: SYS-010 is a Safety requirement ("a stale green ring would mislead the user"). If the owner prefers that users may remove it, SYS-010 and SYS-033 need an owner decision and a hazard entry (Q-H).
4. **Flow output**, priorities 0 to 5 for user flows. Priorities 6 and 7 are reserved for shipped presets.
5. Idle pattern when no effect is active (documented, distinct).

The engine and safety stage never see the device indications and never call `led_out_submit`. Only `frame_mux.c` calls it.

### 4.2 Value types and timing

`event` (a pulse), `bool`, `number` (int32; levels in permille), `colour` (r, g, b), `state` (building, success, unstable, failure, aborted, unknown as in SYS-002, plus user-named states, at most [8] per flow, names stored in the flow), `text` (at most [32] bytes, comparison only).
Every value from a source carries a **produced-at time** (event time or request start time of a poll), as SYS-009 requires. Implicit conversions: `state -> text`, `bool -> number`, `number -> bool` only.
All times are milliseconds (`*_ms`) in the format. `now_ms` is `uint32_t`; all differences use unsigned subtraction and are tested near wrap (T18).
**Initial output** of every source node is `unknown` until its first valid value (SYS-011). `stale` starts "not stale" and counts from enable. `latch` starts reset. `delay` and `debounce` start empty.

### 4.3 Node catalogue, version 1 (closed set; a new node type needs a requirement and tests)

Every input accepts **exactly one wire** (the validator rejects fan-in). Fan-out is allowed. To merge, use `latest`, `or` or `select`. Nodes run once per event in topological order, so no node runs twice and diamonds give no glitch.
Ports and parameters are normative in the annex `docs/schema/lumnal-flow-1-nodes.md` (a draft exists; the spike fixes the bracketed numbers). The table below lists names and purpose. Port names in the example of 4.5 follow the annex.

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

**Flash safety on the final frame (answers the Critical findings).** The check runs in `flow_safety` on the **composited frame sequence** that leaves the flow path, so it also covers event-driven toggling (a `select` or a push that flips two `fx.solid` nodes), `fx.rotate`, scrolling gradients, fades, and overlapping zones. Definition (working text, to be fixed by the analysis in Q-D):
- Relative luminance of each region (`arc_a`, `arc_b`, `centre`, and the whole ring) is computed per frame from the frame **before** the current limiter.
- A *flash* is a pair of opposite luminance changes, each of at least [10] % of full scale, within one second. A saturated-red transition counts at a lower threshold ([5] %, to be set by the analysis).
- More than [3] flashes in any sliding one-second window, in any region, is a violation.
- On a violation the stage **holds the last compliant frame** until the window clears, counts the event and logs it (rate-limited). It does not change the flow.
- The validator also rejects flows that name a blink, pulse or rotation rate that can only violate this, so the author sees the problem at import. The run-time stage is the guarantee; the validator is a courtesy.
The 3 Hz figure follows the usual guidance of "no more than three flashes in any one second" (WCAG 2.3.1 style). **Which standard applies to a light indicator, and the thresholds, are not known.** The analysis is a **gate**: R4 is not drafted as final, and no `fx.*` code is written, until `regulatory-check` and a photosensitivity analysis are recorded in `docs/regulatory/` (Q-D is blocking).

**Limiter and reference frame (SW-011, Approved).** The compositor builds the *reference frame* for `led_out_set_reference` on every composed frame: per LED, the componentwise maximum over the **declared peak** of all active effects that cover it (solid: its colour; fade: the larger endpoint; blink and pulse: the on colour; gradient and rotate: the componentwise maximum of the stops over the zone, for every position; level: the arc colour over the whole arc). The reference is cleared when `frame_mux` switches to a device indication and set again on return. For `fx.level` the SYS-032 amendment applies: lit LEDs may dim at DEFAULT as the arc grows. T16 runs the real `led_out` at the DEFAULT and HIGH budgets.

**Input queue and storms.** Network threads and timers post events to a queue of [16] entries (no direct call into the engine). Each source has a rate limit ([10] events per second; excess is dropped and counted). If the queue overflows, the engine does **not** drop silently: it raises the flow fault indication (fail safe, never a stale green). Effect starts are limited to [10] per second per node.

**Time and count budget.** Each node runs at most once per event, so the cost is at most the node count; the earlier "[256] activations" figure is **removed** (it was unreachable). The enforced limit is **time**: one event at most [2] ms and one tick at most [5] ms, measured with a monotonic counter; if exceeded, the flow fault indication shows and that flow is disabled. The figures are placeholders until the spike.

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

**Resources (to measure, section 6 T13):** engine RAM [8] KiB, one stored flow at most [4] KiB compact, settings-area use at [8] flows at most [32] KiB and within the SYS-026 25 % margin, response buffer [8] KiB shared by serialised polls.

### 4.5 Flow format (version 1)

JSON text, UTF-8, at most [16] KiB. Canonical export: stable key order, no credentials, no device identity, no Wi-Fi data. Two exports of one flow are byte-identical; export of an imported foreign (non-canonical) file is the canonical form of the same flow.

```json
{
  "schema": "lumnal.flow/1",
  "name": "Jenkins job",
  "description": "Building, success, failure on the ring",
  "nodes": [
    {"id": "j",  "type": "src.jenkins", "params": {"credential": "jenkins-main", "url": "https://ci.example.org/job/app", "interval_ms": 30000}},
    {"id": "m",  "type": "map_colour", "params": {"rows": [["success", "green"], ["failure", "red"], ["building", "blue"]]}},
    {"id": "fx", "type": "fx.solid", "params": {"zone": "ring", "priority": 3}}
  ],
  "wires": [["j.state", "m.in"], ["m.out", "fx.colour"]]
}
```

This example is also a golden test vector (T1). Ports of each node are in the annex.

### 4.6 Predefined flows (shipped in the image)

| Preset | Requirement it implements | Content |
|--------|---------------------------|---------|
| `default-status` | SYS-002, SYS-008, SYS-011 | `src.push` state, `map_colour`, effects per state, `unknown` at start |
| `jenkins-build` | SYS-007 | `src.jenkins`, `map_colour`, effects |
| `level-gauge` | SYS-032 | `src.push` or `src.poll`, `scale`, `fx.level` |
| `blink-on-failure` | example | Failure blinks red within the safety limit, then solid |
| `meeting-and-build` | example | Two sources, priority; the failed build above a busy light |

Each preset has golden frame tables written from the acceptance criteria of the requirement it implements. Where the requirement is Draft, the table records the text it was written from (requirement version or commit).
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
| Flash write fails on save | Old flow set stays; page reports the error |
| Newer schema after an image rollback | Those flows disabled; fault indication |

## 5. Detailed implementation plan (increment 1)

Nothing here starts before the owner approves this plan, the requirements R1 to R20 and the ADR, and before the gate of Q-D is closed.

**Increment 0, before code: spike and decisions.** Branch `spike/flow-engine` (never merged as-is). Measure engine RAM, compact flow size, event cost, tick time, settings-area use and the 36-LED send time on `native_sim` and the ESP32-C3 build. Build all presets and the use-case list of A-F1 as flows. Write the ADR and the requirement drafts from the findings. The spike result is a **gate for the numbers in section 4.4**. Run `regulatory-check` and the photosensitivity analysis (Q-D) in parallel.

**Files to create (exact paths).** `core` in ADR-0005 item 1 is read as "pure C, no Zephyr include", as `led_out.c` is; no `core/` directory exists and none is created.

| Path | Content |
|------|---------|
| `sw/app/src/flow/flow_types.h` | Value types, limits from Kconfig, error enum `flow_err` |
| `sw/app/src/flow/flow_parse.c/.h` | Bounded non-recursive tokenizer. `int flow_parse(const char *text, size_t len, struct flow_doc *out, struct flow_error *err)` |
| `sw/app/src/flow/flow_validate.c/.h` | Schema, ports, types, fan-in, limits, cycles, order. `int flow_validate(const struct flow_doc *doc, struct flow_error *err)` |
| `sw/app/src/flow/flow_export.c/.h` | Canonical writer. `int flow_export(const struct flow_doc *doc, char *buf, size_t cap, size_t *len)` |
| `sw/app/src/flow/flow_summary.c/.h` | Plain-language summary from the compact form: hosts, slots, zones, priorities |
| `sw/app/src/flow/flow_engine.c/.h` | `flow_engine_init`, `flow_engine_load`, `flow_engine_post(engine, source_id, const struct flow_value *v)` (queue), `flow_engine_run(engine, uint32_t now_ms)` |
| `sw/app/src/flow/flow_nodes_logic.c` | Logic nodes of 4.3 |
| `sw/app/src/flow/flow_nodes_src.c` | Source glue: `src.push`, `src.poll`, `src.jenkins`, `src.timer`, `src.manual`; uses the ADR-0005 extractor (a pure file; the extractor itself is built under the requirement SW-001, not here) |
| `sw/app/src/flow/flow_fx.c/.h` | Effects, compositor, reference frame. `void flow_fx_render(struct flow_fx_ctx *c, uint32_t now_ms, struct led_rgb *frame, struct led_rgb *reference, uint16_t n_led)` |
| `sw/app/src/flow/flow_safety.c/.h` | Flash-rate stage on the final frame: `bool flow_safety_filter(struct flow_safety *s, uint32_t now_ms, const struct led_rgb *in, struct led_rgb *out)`; no dependency on the engine |
| `sw/app/src/flow/flow_store.c/.h` | Persistence, migration, hash |
| `sw/app/src/flow/flow_credentials.c/.h` | Slots; `flow_cred_for(slot, scheme, host, port)` returns a handle or `-EACCES` |
| `sw/app/src/flow/flow_hosts.c/.h` | Host normalisation, allow-list, refused addresses |
| `sw/app/src/flow/presets/*.json` | Preset flows |
| `sw/app/src/frame_mux.c/.h` | Device off, device patterns, built-in error and stale, then flow frame; the only caller of `led_out_submit` and `led_out_set_reference` |
| `docs/schema/lumnal-flow-1.schema.json`, `docs/schema/lumnal-flow-1-nodes.md` | Format documentation and the normative port annex |
| `sw/app/tests/flow_corpus/` | Shared accept/reject corpus, golden frame tables |
| `sw/app/Kconfig.lumnal` (change) | Kconfig for all limits in 4.4 |
| `sw/app/CMakeLists.txt` (change) | Add `flow/` sources and `frame_mux.c` |
| `scripts/check_led_choke_point.py` (change) | **New rule**, not an edit of an existing one: only `frame_mux.c` may name `led_out_submit` and `led_out_set_reference`; `flow/` may not. Own test and mutant in `scripts/tests/` |
| `scripts/ci_sw.sh` (change) | Add the flow suites; add `flow_validate.c`, `flow_parse.c` and `flow_safety.c` to the 100 % statement and branch list; the other flow files use the 90 % and 80 % rule |
| `scripts/run_mutants.sh`, `sw/app/tests/mutants/` (change) | Mutants of M1 |
| `scripts/check_flow_presets.py` | Runs the host build of the validator over `presets/*.json`; own test in `scripts/tests/test_check_flow_presets.py` with one valid and one invalid preset, and a mutant that skips the check |

**Data structures (header contracts, fixed in step 1 and reviewed with it):**
- `struct flow_value { enum flow_type type; int32_t num; struct led_rgb colour; uint8_t state; char text[32]; uint32_t produced_ms; }`.
- `struct flow_node { uint8_t type; uint8_t n_in; uint8_t n_out; uint8_t in_wire[LUMNAL_FLOW_MAX_IN]; uint8_t params_off; }`, `struct flow_wire { uint8_t from_node; uint8_t from_port; uint8_t to_node; uint8_t to_port; }`. `struct flow_doc` holds `name[33]`, `n_nodes`, `n_wires`, the arrays, and a parameter byte pool; all arrays are sized by Kconfig, no pointers into the input text.
- `struct flow_error { enum flow_err code; uint16_t node; uint16_t offset; }` with named codes (`FLOW_ERR_LIMIT`, `_CYCLE`, `_FANIN`, `_TYPE`, `_SCHEMA`, `_UTF8`, `_DUP_KEY`, `_DEPTH`, `_HOST`).
- `source_id` is the index of the source node in the enabled node table, assigned at `flow_engine_load`; the push endpoint, the poller and the timer glue hold the index of their node.
- `struct flow_fx_ctx` holds the active effect table ([16] entries: node index, zone, priority, start time, phase, peak frame reference) and the per-LED output. `struct flow_safety` holds per-region ring buffers of the last [50] luminance samples (20 ms each) and counters.
- The compact stored form is the node and wire arrays and the parameter pool of `struct flow_doc` plus a header (schema number, length, CRC-32); the spike fixes its size. Text of `description` is kept only in the stored form of the export (at most [128] bytes).
- `main.c` change (step 4): the LED loop replaces its direct `led_out_submit` call by `frame_mux_step(&mux, now_ms)`. `frame_mux` owns the call to `led_out_submit` and `led_out_set_reference`; the existing power-cap glue calls stay in `main.c`. `led_driver_stub.c` keeps being the recording sink of the tests.

**Order of work (each step ends with passing tests and a reviewed change):**
1. Types, parser, validator, annex, corpus, canonical export, fuzz targets (`flow_parse`, `flow_store_load`).
2. Logic nodes and the engine with queue and fake clock.
3. Effects, compositor, reference frame, safety stage against a recording frame sink.
4. `frame_mux`, hook into `led_out_submit` with the real limiter, new choke-point rule.
5. Presets with golden frame tables.
6. Credential slots, host rules, source glue (needs the extractor of SW-001 and the push endpoint of SYS-040 from their own plans).
7. Store, migration, authenticated list/enable/import/export page, summary, user documentation (`write-user-docs`), glossary, CHANGELOG.
8. Editor plan (increment 2), own EGM review.

## 6. Test and verification plan

Zephyr ztest on `native_sim/native/64`, new suites `sw/app/tests/flow_*`, run by `scripts/ci_sw.sh`. TC numbers are assigned when the requirements are drafted. Seeds of random tests are fixed and logged.

| Label | Level | What | Pass criterion |
|-------|-------|------|----------------|
| T1 | Unit | Parser and validator: every limit one over and at the limit; unknown schema, node, port, key; type mismatch; cycle; duplicate id; **fan-in**; duplicate JSON keys; deep nesting; invalid UTF-8, NUL; userinfo in URL; the 4.5 example as golden vector | Named error each; nothing stored on error |
| T2 | Fuzz | `flow_parse`, `flow_validate`, `flow_store_load`, and `src.poll` and `src.push` bodies through the flow glue, at least [10000] mutated inputs per run, [1] h before release (SW-003) | No crash, hang or sanitizer finding |
| T3 | Unit | Each node: normal, edge, wrong input; `delay` replacing rule; `stale`; `latest` with produced-at times | Expected outputs; coverage as in section 5 |
| T4 | Property | Random valid graphs at the limits and random event sequences against a **reference interpreter** (a second, simple implementation in the test) | Same outputs; each node once per event; no heap; time budget not exceeded |
| T5 | Unit | Effects and lifetime rules 1 to 6; fade, blink timing, gradient, rotation wrap; level at 0, 25, 50, 51.6, 75, 100 % with start LED from several `start` values and the sensor-failed case | Exact frame values (integer arithmetic) |
| T6 | Unit | Safety stage: 10 Hz blink; **event-driven toggling through the compositor**; rotation and gradient scroll; overlapping zones; red-to-green alternation; steady frames | Never more than [3] flashes per second in any region on the output; steady frames pass unchanged |
| T7 | Unit | Compositor priorities, expiry, same-priority rule | Highest priority wins per LED |
| T8 | Integration | Choke point: device off and patterns override; built-in error and stale override; fault shows fault indication; reference frame set and cleared on mux switch | New choke-point rule passes and its mutant fails; recorded frames match |
| T9 | Golden | Each preset against golden frame tables from the requirement text, **no difference allowed**; if the text is wrong, amend the requirement | Identical frames |
| T10 | Security | Slot host matching: other host, other port, scheme downgrade, userinfo, case, trailing dot, IDN, redirect (same host other scheme and other host), rebinding at connect, loopback and link-local targets, oversize answer, plain `http` with credential, no time for HTTPS | Credential never sent; request refused or cut; logged |
| T11 | Unit | Export: canonical, byte-identical on repeat, round trip of a non-canonical foreign file, no credential, no device identity; log search finds no token | Byte comparison and search |
| T12 | Unit | Store: power cut at each write step, corrupt checksum, full store, save rate limit | Old set valid or fault shown; no partial flow runs |
| T13 | Target (bench) | Engine RAM, event cost, tick time, 36-LED send time, settings-area use, SW-002 and SYS-026 stress test with flows, TLS, update and LED running | Within section 4.4 figures; **not run** until the spike and board build exist |
| T14 | Demonstration | A person builds the three example flows from the user documentation | Steps work as written; usability finding list |
| T15 | Unit | Queue: overflow gives fault indication, not silent drop; per-source rate limit; storm of pushes | No stale green; bounded memory |
| T16 | Integration | Real `led_out` at DEFAULT and HIGH budgets with a growing level arc plus a second effect; pulse peak | Scale constant as SW-011 criterion 10 requires; documented dimming of `fx.level` at DEFAULT |
| T17 | Security | `flow_summary` against a model that lists the hosts, slots, zones and priorities of a random flow (the model is written in the test from the flow, not from the code under test); login and CSRF on every flow endpoint; import without session refused; XSS and log injection strings in name, description, `text`, `map` rows; summary completeness against a model; long names | Refused or encoded; summary lists every host, slot, zone and priority |
| T18 | Unit | `now_ms` near 2^32 for `delay`, `debounce`, `stale`, `src.timer`, safety window | Same behaviour as without wrap |
| T19 | Integration | Update with stored flows (old to new schema), rollback to older image, factory reset removes flows and slots | Flows migrated, disabled with fault on rollback, removed on reset |
| T20 | Unit | Initial state: first frame `unknown` (SYS-011); `stale` and `latch` start values | As 4.2 |
| T21 | Unit | Fault never shows stale success: time overrun, queue overflow, internal error | Fault indication at the first occurrence |
| T22 | Unit | Boot-loop guard and fault recovery; "restore presets"; presets unchanged user copies | As 4.4 |
| M1 | Mutation | `flow_validate.c` (skip cycle or fan-in check, off-by-one limits), `flow_safety.c` (raise rate, wrong window), `flow_hosts.c` (skip port check), new choke-point rule | Each mutant fails a suite |

**Requirement to test matrix** is part of the requirement drafts (each R lists its T); `check_traceability.py` enforces it once TC IDs exist.

**Hardware verification:** none; no hardware change. The photosensitivity assessment is an analysis (Q-D) and is **not run**.
**Not shown by this plan:** usability of the graphical editor (increment 2); timing and memory on the target (spike, T13); behaviour with a real Jenkins server; Teams.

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

**Open questions for the owner (blocking ones first):**
- **Q-D (blocking).** Photosensitivity: which standard applies to a light indicator, and are 3 flashes per second, 10 % luminance and the red threshold right? Needs `regulatory-check` and an analysis before any `fx.*` code and before R4 is final.
- **Q-H (blocking).** Built-in error and stale indication that a flow cannot remove (recommended). The alternative is to amend the Draft SYS-010 and SYS-033 so that they hold only for shipped presets, with a hazard entry. Which one?
- **Q-C (decided in this draft, confirm).** Default-deny host list for polls (recommended, built in). Confirm.
- **Q-I.** Plain `http` with a credential: refuse (recommended, stricter than SYS-007) or allow with the warning of SYS-007?
- **Q-K.** SYS-009 "latest produced wins" becomes the `latest` node plus priority. Presets use `latest` where two sources feed one state. Confirm that this keeps your intent, or amend SYS-009.
- **Q-A.** Are [64] nodes and [4] enabled flows enough?
- **Q-B.** Priority only, no alpha blending in version 1 (recommended)?
- **Q-E.** A button node as a flow trigger in a later version. Not in version 1. OK?
- **Q-F.** Do shared flows carry `author`, `licence`, `version` (optional, recommended)? What licence do shared flows get?
- **Q-G.** Name: "flow" (Homey term) or "rule" or "scene"? Needs the glossary before the schema string is frozen.
- **Q-J.** A lighter recovery path than a factory reset (safe mode on a button combination) later?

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

**Existing records that change when the owner approves (all Draft except SYS-032 and SW-011):** SYS-002 and SYS-008 (behaviour comes from flows), SYS-009 (`latest` node),
SYS-010 and SYS-033 (engine-enforced, or Q-H), SYS-011, SYS-014 and SYS-015 (web interface), SYS-016 (flow endpoints), SYS-018 (fault and idle patterns), SYS-027, SYS-041, SYS-047, SW-001 (limits per node), SW-011 (compositor reference frame; no change of its Approved text is planned, the plan only uses it), ARCH-012, ARCH-013, ARCH-014 and a new ARCH item for the flow engine.
**ADR:** new ADR supersedes ADR-0005 items 1, 6, 7, 8 and keeps items 2 to 5 by reference; the ADR gets a table of what is kept and what is replaced. ADR-0005 gets a "Superseded in part by" line only when the owner accepts the new ADR.

**Other items:** `CHANGELOG.md` (`[Unreleased]`, Added), `docs/user/glossary.md` (flow, node, wire, zone, effect, credential slot) **before** the user documents, `docs/regulatory/` (`regulatory-check` **at approval**, not after: flow import is a new input surface for CRA, photosensitivity, personal data in `author`), SBOM (own parser; any library is listed), diagrams in `docs/diagrams/` (`write-diagrams`), risk register entries, `python3 -I scripts/check_traceability.py` and `python3 -I scripts/check_docs_style.py`.

**Rollback:** increment 0 is a spike branch only. Nothing is shipped that the flow engine replaces, because no status code exists yet; ADR-0005 stays Accepted until the new ADR is accepted. If the spike shows that the limits cannot meet SYS-026 or the time budgets, re-plan: reduce the node set and limits first; the fall-back is to implement ADR-0005 (path, table, scale) as written. Each step of section 5 is a separate reviewed change that can be reverted alone.

## 9. Goldfish review, round 1 (summary; full record in RV-039)

Four stateless goldfish: comprehension, and three antagonistic lenses (safety and security; testability and NFRs; integration and dependencies).
The comprehension goldfish rebuilt the intent correctly and found factual errors that this revision fixes: greenfield (no mapper code), the choke-point script (new rule, not an edit), Draft status of the requirements, loose parents, node-semantics gaps.
Findings accepted and changed in this revision: flash safety on the final frame (Critical x2); effect lifetime and port rules; silent drop of events and the unreachable activation budget; fault indication at the first fault and recovery; greenfield baseline and T9; choke-point rule; reference frame; credential host binding, default-deny hosts, authentication and CSRF, encoding, summary test; SYS-009, SYS-010, SYS-032, SYS-040, SYS-041, SYS-017 interactions; storage, resource and threading budgets; migration and rollback; test additions T15 to T22; ADR scope.
Findings accepted as open questions (owner decision): Q-D, Q-H, Q-I, Q-K.
Findings rejected or reduced: none rejected outright. "Closed node set versus Pd" is kept as a conscious scope decision with a gap list (4.3) rather than adding counters, random and schedule nodes now. "Editor hosted outside the device" stays rejected for version 1.
