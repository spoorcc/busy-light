# lumnal.flow/1 annex (revision 5)

- **Status:** Revisions 4 and 5 Approved (owner, Ben Spoor, 2026-12-24, chat answer "Accept and go"; recorded by the assistant, `docs/journal/2026-12-24-simulator-and-flow-text-approval.md`), **except the numbers of section 10**, which wait for the owner decision on `docs/verification/reports/analysis-flash-limit.md`. Part of plan 30 (`docs/plans/30-flow-programming.md`). **Revision 4 (2026-12-19)** applies the owner answers of `docs/journal/2026-12-19-plan-30-detailed-design-decisions.md` and the findings of RV-040 (`docs/architecture/flow-engine-detailed-design.md` section 2); the changed places are marked **(r4)**. **Revision 5 (2026-12-24), marked (r5),** applies the owner answers of `docs/journal/2026-12-19-plan-30-readiness-decisions.md` and closes gaps found by RV-041 and RV-043. It is Draft too, and the owner has not read it. Values in brackets are the Kconfig defaults; the spike of plan 30 (increment 0) may change them, never the rules.
- **Role:** normative definition of the format, node types, ports, evaluation rules, effect arithmetic and device indication frames for schema `lumnal.flow/1`. Where the plan text and this annex differ, **this annex wins**. The host build of the validator (`flow_validate.c`) is the oracle; the JSON Schema `lumnal-flow-1.schema.json` documents what a schema can express.
- **Dependencies on Draft records:** fill order and start LED of `fx.level` depend on SYS-047 (Draft); device indication frames depend on SYS-018 (Draft). Section 11 gives working definitions that the owner approves or replaces.

## 1. Document

Top-level keys, in canonical order: `schema`, `name`, `description`, `author`, `licence`, `version`, `states`, `nodes`, `wires`.
Required: `schema`, `name`, `nodes`, `wires`. All others optional. **(r5)** `wires` may be an empty array (a lone `fx.gradient` needs no wire); `name` and `nodes` may not be empty. Unknown keys at any level are rejected.

| Key | Type | Rule |
|-----|------|------|
| `schema` | text | exactly `lumnal.flow/1` |
| `name` | text | 1 to 32 characters |
| `description` | text | at most [128] characters |
| `author`, `licence` | text | at most [32] characters |
| `version` | text | at most [16] characters |
| `states` | array of text | at most [8] user-named states; each `[a-z][a-z0-9_]{0,15}`; must not equal a built-in state (`unknown`, `building`, `success`, `unstable`, `failure`, `aborted`) |
| `nodes` | array | objects `{"id", "type", "params"}`; `params` optional when the node has no required parameter |
| `wires` | array | pairs `["node.port", "node.port"]` |

Character rules: display text (`name`, `description`, `author`, `licence`, `version`) uses `[A-Za-z0-9 _.-]`. Node ids `[a-z][a-z0-9_]{0,15}`. Credential slot names `[a-z][a-z0-9-]{0,15}`. Other strings (URL, JSON Pointer, text constants) are ASCII 0x20 to 0x7E except `"` and `\`. **No JSON escape sequence is accepted** (a backslash is `FLOW_ERR_SYNTAX`). Check order for one string: a byte of 0x80 or more that is not valid UTF-8 gives `_UTF8`, any other disallowed byte gives `_CHARSET`. `nodes` must have at least one node (`_SCHEMA`).
Numbers are JSON integers matching `-?(0|[1-9][0-9]*)` and fitting int32; `-0` is rejected (`_NUMBER`). Fractions, exponents and leading zeros are rejected. Booleans are `true` and `false`. Nesting depth at most [8]; the parser is not recursive; duplicate keys are rejected.

## 2. Canonical form (export)

Compact JSON, no whitespace, one `\n` at the end, ASCII only. Keys in the order of section 1; inside a node `id`, `type`, `params`; inside `params` in the order of the parameter column of section 8. Integers in decimal. Strings contain no escapes (the charset has none). Nodes are in **topological order** by Kahn's algorithm that always takes, from the nodes whose inputs are all placed, the one with the smallest id (byte order). `flow_validate` **rewrites the document in this order** (nodes and wires), so a validated document is always canonical in order; there is no separate order array. **(r4)** Which parameters are present is kept: a parameter that equals its default is not added or removed. Values are written in one spelling: integers in decimal, enums by name, and a colour by the first entry of the colour table (section 4, in table order) with equal rgb, else `#rrggbb`; `none` stays `none`. So `"#00ff00"` is exported as `"green"`, and a flow loaded from the compact form exports the same bytes as the text it came from. Wires are sorted by the topological index of the target node, then by the port order of section 8, and then by the source node index. **(r5)** An empty optional text, an empty `states` and an empty `params` mean the same as an absent key, and are not written. `wires` is always written. A document is canonical if re-exporting it gives the same bytes. The 4.5 example of the plan is canonical and is a golden vector.

## 3. Types, validity and conversions

Types: `event`, `bool`, `number` (int32; levels in permille 0 to 1000), `colour` (r, g, b, 8 bits), `state` (built-in or user-named), `text` (at most [32] bytes of ASCII).
Every value has a `valid` flag and a `produced_ms` (`uint32_t`). An invalid value means "no value yet". **At load** (enable), every source node's `state` output is set **valid with `unknown`**; its other outputs are invalid; an initial pass then runs (section 6, rule 0). Implicit conversions: `state -> text`, `bool -> number` (0 or 1), `number -> bool` (non-zero). `event` has no conversions. Use `edge` for `bool -> event`.
An input port takes **one wire**. An unwired input is allowed only where section 8 gives a default; otherwise the validator rejects the flow. `cmp` unifies by the type of `a`: number with number (a `bool` converts); state with state or text (state converts to text); a constant `value` takes the type of `a` (a state name must be built-in or declared, else `_STATE_NAME`). **(r4)** A `text` value may feed only `cmp` and `map_state` (any other input gives `_TYPE`). State ids: the built-in states are 0 to 5 in the order `unknown`, `building`, `success`, `unstable`, `failure`, `aborted`; declared states are 6 and up in declaration order. Polymorphic nodes (`delay`, `debounce`, `stale`, `latest`, `select`) take the type of their first wired **data** input (`a` before `b`; never `cond`); `latest` and `select` need `a` and `b` of the same type; `latest` does not accept `event`.

## 4. Colour table (working values, to be checked against SYS-001 at 2 m)

`red` ff0000, `green` 00ff00, `blue` 0000ff, `yellow` ffd000, `orange` ff6000, `white` ffffff, `purple` a000ff, `cyan` 00ffff, `off` 000000 (opaque black). Also `"#rrggbb"` (lower case hex). `none` is the **transparent colour**: it is a valid colour value, allowed as a `map_colour` output, in `select`, and in `fx.level` `background`. An effect whose colour is `none` is inactive and shows nothing (lifetime rule 4); a `fx.fade` to `none` ends the effect.

## 5. Zones and LED order

Logical LED order is the chain order of ADR-0027: ring `0` to `31`, centre `32` to `35`. `ring` = 0 to 31, `arc_a` = 0 to 15, `arc_b` = 16 to 31, `centre` = 32 to 35. The index map from logical to chain position is a board fact supplied by `app_config` (identity by default). Fill order of `fx.level`: from the start LED `s` increasing with wrap over the 32 ring LEDs (the order of SYS-047, Draft; until it is approved this rule stands, and `s` is 0 unless wired).

## 6. Evaluation

0. **Initial pass.** At load the engine sets the source `state` outputs to valid `unknown` and then runs every node once in topological order, with these rules: a node whose wired inputs are all valid computes; nodes with no wired input but a default (for example `fx.gradient` `enable`) run. So `map_colour(unknown -> colour)` shows the unknown state at start (SYS-011) and an unwired gradient starts.
1. A source posts a value **to one output port** (`flow_engine_post(source_id, port, value)`); the engine runs every node downstream of that port **once**, in topological order. Timed nodes (`delay`, `debounce`, `stale`, `src.timer`) also run when due. A node that computes **and emits** makes its downstream run, even when the value equals the previous one (effect rule 2 absorbs equal values). **(r4)** A node that does not compute marks nothing. `delay` and `debounce` compute on arrival but emit only when due, so they do not wake their consumers on arrival; an event-input node (`latch`, `fx.off`) with no fired input does not compute.
2. A node computes only when all its wired **non-event** inputs are valid. **Event inputs never block**: a node with event inputs (`latch`, `fx.off`) runs when one of them fires, and takes the other event input as "not fired" in that run. Otherwise its outputs stay as they were. Exceptions: `stale` always has a valid output; `latest` computes when at least one input is valid; `edge` has no previous value at start (false), so a first `true` is a rise.
3. `produced_ms` of a node output is the largest `produced_ms` of the inputs that took part, except `latest`, which takes that of the chosen input, **(r5)** `select`, where `cond` and the chosen input take part, `latch`, where the events that fired take part, and timed nodes, which take the time they emit.
4. Integer rules. `scale`: the input is first clamped to `[min(in_min,in_max), max(in_min,in_max)]`, then `out_min + (x - in_min) * (out_max - out_min) / (in_max - in_min)` in 64 bits, truncating toward zero; all four parameters are within +-1 073 741 824 so the product stays below 2^62; `in_min` equal to `in_max` is rejected. `math`: 64-bit intermediates, saturating to int32; division is not offered. `hyst`: inclusive; the output becomes true when the input is >= `high` and false when it is <= `low`; initial output false, valid after the first input. `in_range` is inclusive and needs `min` <= `max`. `delay`: every value gets its own due time (arrival + `delay_ms`), a value arriving while one waits replaces it and takes the new due time. `debounce`: the timer restarts when the input **changes**, not on an equal repeat; it emits once the input has been stable for `stable_ms`, and only if it differs from the last emitted value. `stale`: starts false; each input restarts the timer; it emits true at `after_ms` without input and false at the next input. **(r5)** It emits false at every input, also when it is false already. `src.timer`: first fire at enable time + `interval_ms`, then every `interval_ms`; `once` fires only the first.
5. Timing: `flow_engine_run(now_ms)` is called every [20] ms. Per call the engine first handles queued events in arrival order, then pending source values (**(r4)** all pending value ports of one source in one pass, so `state` and `level` of one push or poll are seen together), then due timers (`(uint32_t)(now_ms - due) < 0x80000000`), in topological order.
6. Queue: each source **output port** has one slot that holds the latest pending value (a newer value replaces an unhandled older one; a post on another port never overwrites it). Event-type outputs (`src.timer`, `src.manual`, `heartbeat`, `error`) share an ordered queue of [16] entries; its overflow raises the flow fault. The caller sets `produced_ms` to the time of production; the engine uses it for the rate window. **(r5)** A value post over the rate still replaces the pending value and returns 0; an event post over the rate is dropped and returns `-EAGAIN`; both are counted. A full event queue returns `-ENOSPC`, an old or unknown source id `-ENOENT`, and a wrong port or type `-EINVAL`. Rate limits: [10] posts per second per port and [2] per second for `src.manual`; excess posts are coalesced, counted and logged. `ok` of `src.poll` is false after a failed poll and true after a good one. **(r5)** The glue posts `value`, `text` or both after **every** good poll, also when nothing changed; the engine sets `ok` and derives `state`. The derived `state` of `src.poll` is the built-in or declared state whose name equals the posted `text`, else `unknown`; a post of `value` alone gives `unknown`.
7. Source failure: the glue calls `flow_engine_post_error(source_id)`. After [3] successive errors of one source the engine reports `src_error` until that source posts a valid value, **(r4)** and sets the `state` output of that source to valid `unknown`. `src_stale` is reported **(r4)** (a) **(r5)** for every set with at least one `src.push` node, whatever the other sources are (owner answer 2026-12-19), when no valid push or heartbeat arrived for [5] min, counted from load (SYS-033); (b) for every `src.poll` and `src.jenkins` node when it has had neither a valid post nor an error post for the larger of 3 x `interval_ms` and [5] min, counted from load or its last post (proposed amendment of SYS-033, owner answer 2026-12-19; **Draft**). A set with no `src.push` node and no poll or Jenkins node is never stale.
8. Cost: the engine reads an injected microsecond counter. One event over [2] ms or one tick over [5] ms raises the fault for the flow that was running. **(r5)** Each pass evaluates the nodes of one flow only: an event that reaches several flows gives one pass per flow, and so does the timer pass. A tick over [5] ms faults the flow that used the most time in that tick. The fault clears when that flow is loaded again.
9. Concurrency: `flow_engine_config` has optional `lock` and `unlock` callbacks; the engine calls them around the inbox only (both NULL in tests). **(r5)** Evaluation and effect commands run without the lock.
10. **(r5)** Timed nodes in one timer pass. A due node first emits what it holds and then takes an input that arrives in the same pass, so of two `delay` nodes in a chain neither loses a value. `src.timer` that is late by more than one interval fires once, and its next due time is the first one after `now`. For `debounce` every event is a change. `stale` that is due and gets an input in the same pass emits false.
11. **(r5)** Effect commands of one run are applied in the order in which the nodes ran, `fx.off` included. A later command of a node removes its earlier one and goes to the end.

## 7. Port and parameter notation

`in:` input ports, `out:` output ports. Defaults in `()`. `p:` parameters in canonical order.

## 8. Nodes

| Node | Ports | Parameters |
|------|-------|------------|
| `src.push` | out: `state` (state), `level` (number), `heartbeat` (event) | none. One endpoint (SYS-040); each value goes to every enabled `src.push` node |
| `src.poll` | out: `value` (number), `text` (text), `ok` (bool), `error` (event), **(r5)** `state` (state, section 6 rule 6) | p: `url` (text, <= [128]), `interval_ms` (>= [10000]), `pointer` (text, restricted JSON Pointer, ADR-0005 items 2 and 3), `credential` (slot name, optional) |
| `src.jenkins` | out: `state` (state), `error` (event) | p: `url`, `interval_ms`, `credential` |
| `src.timer` | out: `out` (event) | p: `interval_ms` (>= [1000]), `once` (bool, false) |
| `src.manual` | out: `out` (event) | none |
| `cmp` | in: `a`, `b` (number, state or text; `b` optional when `value` is set) | p: `op` (`eq`, `ne`, `lt`, `le`, `gt`, `ge`; the last four on numbers only, else `_TYPE`), `value` (constant for `b`); out: `out` (bool). Exactly one of wired `b` and `value`, else `_CMP_OPERAND` |
| `in_range` | in: `in` (number) | p: `min`, `max`; out: `out` (bool) |
| `and`, `or` | in: `a`, `b` (bool) | out: `out` (bool) |
| `not` | in: `in` (bool) | out: `out` (bool) |
| `edge` | in: `in` (bool) | p: `on` (`rise`, `fall`, `both`; `rise`); out: `out` (event) |
| `map_state` | in: `in` (number, text or bool) | p: `rows` (<= [16] pairs `[value, state]`); out: `out` (state). Unmapped gives `unknown` (valid) |
| `map_colour` | in: `in` (state) | p: `rows` (<= [16] pairs `[state, colour]`, colour may be `none`); out: `out` (colour). Unmapped gives `none` |
| `scale` | in: `in` (number) | p: `in_min`, `in_max`, `out_min` (0), `out_max` (1000); out: `out` (number) |
| `math` | in: `a`, `b` (number) | p: `op` (`add`, `sub`, `mul`, `min`, `max`); out: `out` (number) |
| `hyst` | in: `in` (number) | p: `high`, `low` (`low` <= `high`); out: `out` (bool) |
| `latch` | in: `set`, `reset` (event) | out: `out` (bool). Starts false and valid; reset wins on the same event |
| `delay` | in: `in` (any) | p: `delay_ms` (<= [3600000]); out: `out` (same type). A value that arrives while one waits replaces it |
| `debounce` | in: `in` (any) | p: `stable_ms`; out: `out` (same type) |
| `stale` | in: `in` (any) | p: `after_ms`; out: `out` (bool). Starts false; counts from enable; each input restarts it |
| `latest` | in: `a`, `b` (same type) | out: `out` (same type); the input with the later `produced_ms`; equal picks `a` |
| `select` | in: `cond` (bool), `a`, `b` (same type: number, colour or state) | out: `out`; `cond` true gives `a` |
| `fx.solid` | in: `colour` (colour) | p: `zone`, `priority`, `expiry_ms` |
| `fx.fade` | in: `colour` (colour) | p: `zone`, `priority`, `expiry_ms`, `duration_ms`, `curve` (`linear`, `ease`; `linear`) |
| `fx.blink` | in: `colour` (colour) | p: `zone`, `priority`, `expiry_ms`, `on_ms`, `off_ms`, `count` (0 = forever) |
| `fx.pulse` | in: `colour` (colour) | p: `zone`, `priority`, `expiry_ms`, `period_ms`, `min_percent` (10) |
| `fx.gradient` | in: `enable` (bool, true) | p: `zone`, `priority`, `expiry_ms`, `stops` (2 to 4 colours), `turn_ms` (0 = fixed) |
| `fx.rotate` | in: `colour` (colour) | p: `zone`, `priority`, `expiry_ms`, `turn_ms`, `tail` (1 to 8) |
| `fx.level` | in: `level` (number, permille; clamped 0..1000), `start` (number, optional, clamped 0..31 at run time) | p: `priority`, `expiry_ms`, `colour`, `background` (`none`); zone is always `ring` |
| `fx.off` | in: `trigger` (event) | p: `zone`, `priority` |

### Parameter table (required `req`, optional `opt(default)`; ranges inclusive)

| Parameter | Rule |
|-----------|------|
| `zone` | req on `fx.*` except `fx.level`; one of `ring`, `arc_a`, `arc_b`, `centre` |
| `priority` | req; 0 to 7 (no reservation: the built-in indications are a higher layer) |
| `expiry_ms` | opt (none); 1 to 2147483647 |
| `duration_ms` (fade) | req; 1 to [3600000] |
| `on_ms`, `off_ms` (blink) | req; 1 to [3600000]; `on_ms + off_ms` >= [334] (else `_PARAM_RANGE`: it can only violate the flash limit) |
| `count` (blink) | opt(0); 0 to 1000 |
| `period_ms` (pulse) | req; [334] to [3600000] |
| `min_percent` (pulse) | opt(10); 0 to 100 |
| `turn_ms` (gradient, rotate) | gradient opt(0 = fixed); rotate req; 100 to [3600000] |
| `tail` (rotate) | opt(3); 1 to 8 |
| `stops` (gradient) | req; 2 to 4 colours (not `none`) |
| `colour`, `background` (level) | `colour` req (not `none`); `background` opt(`none`) |
| `delay_ms`, `stable_ms`, `after_ms` | req; 1 to [3600000] |
| `interval_ms` (timer) | req; [1000] to [3600000]; (poll, jenkins) req; [10000] to [3600000] |
| `once` (timer) | opt(false) |
| `rows` | req; 1 to [16] rows (more: `_LIMIT_ROWS`); each key unique (`_DUP_ROW`); a key or value of the wrong type is `_TYPE` |
| `in_min`, `in_max`, `out_min`, `out_max`, `high`, `low`, `min`, `max`, constants | int32; for `scale` within +-1 073 741 824; `high` >= `low`; `min` <= `max` |
| `url`, `pointer`, `credential` | `url` req (<= [128], ASCII, `http` or `https`, no userinfo: a `@` in the authority is `_HOST`); `pointer` opt; `credential` opt |

A parameter that is not listed for a node is `_UNKNOWN_KEY`; a missing `req` is `_PARAM_MISSING`; a value out of range is `_PARAM_RANGE`. A wire that names an id that is not in `nodes` is `_UNKNOWN_ID`; a wire written input first is `_WIRE_DIR`. The pool limit is `_LIMIT_POOL`.

Limits: at most [16] `fx.*` nodes over all enabled flows (each owns one effect slot, so the effect table cannot overflow); at most [4] `src.poll` and `src.jenkins` nodes over all enabled flows; **(r4)** at most [4] `src.manual` nodes over all enabled flows (`_LIMIT_NODES`); the decoded parameters of all enabled flows at most [6144] bytes (`_LIMIT_POOL`); `priority` is 0 to 7 for every flow (no reservation; the "0 to 5" of revision 3 is deleted); time parameters at most [3600000] ms.

## 9. Effect lifetime and arithmetic

Lifetime rules 1 to 6 are in the plan, 4.3. Per-LED output of an effect is an RGB value plus **opaque** or **transparent**. The compositor takes, per LED, the opaque value of the effect with the highest priority (same priority: latest start; equal start tick: the node that comes later in canonical order); if none, the LED is dark. **Time base:** `e = (uint32_t)(now - start)` for every effect (elapsed since its start), widened to 64 bits before any multiplication. A phase may jump once when `now` wraps past 2^32 ms (49.7 days) and the period does not divide 2^32; this is accepted and tested (T18) for no crash and bounded jump.
- `fx.solid`: opaque colour on the zone. `off` is opaque black. Colour `none` makes the effect inactive.
- `fx.fade`: from the colour shown on that LED in the composed frame (before the safety stage) at the moment of the change, to the target over `duration_ms`. Progress `t = min(e, duration_ms) * 1000 / duration_ms`; `linear`: f = t; `ease`: f = `t*t*(3000 - 2*t) / 1000000` (integer, truncating). Value = `from + (to - from) * f / 1000` per channel, truncating toward zero. After the end it holds the target.
- `fx.blink`: starts in the on phase. With `c = e % (on_ms + off_ms)`: on when `c < on_ms` (opaque colour), else **transparent**. After `count` cycles (`e >= count * (on_ms + off_ms)`, `count` > 0) the effect ends.
- `fx.pulse`: `ph = e % period_ms`, `half = period_ms / 2`; if `ph < half` then `b = 100 - (100 - min_percent) * ph / half` else `b = min_percent + (100 - min_percent) * (ph - half) / (period_ms - half)`; channel = `colour * b / 100`, truncating. Opaque.
- `fx.gradient`, N LEDs in the zone, n stops. **Fixed** (`turn_ms` 0): stop i sits at position `i * 1000 / (n - 1)`; LED k has `p = k * 1000 / (N - 1)`; no wrap. **Rotating**: the stops form a loop, stop i at `i * 1000 / n`, and the last segment runs from stop n-1 back to stop 0 at 1000; LED k has `p = (k * 1000 / N + shift) mod 1000`, `shift = (e % turn_ms) * 1000 / turn_ms`, so the pattern moves toward increasing index. Between stops, per channel `c_a + (c_b - c_a) * (p - p_a) / (p_b - p_a)`, truncating toward zero. Active while `enable` is true (default true); opaque.
- `fx.rotate`: head `h = (e * N / turn_ms) mod N`, increasing LED index; the LED at distance d behind the head (0 <= d < `tail`) shows `colour * (tail - d) / tail`, truncating; other LEDs transparent.
- `fx.level`: `lit = level * 32 / 1000` full LEDs in fill order from `start`; `rem = (level * 32) mod 1000`; **a partial LED exists only when `lit < 32` and `rem > 0`**, and shows `colour * rem / 1000`; LEDs beyond show `background`. At 1000 permille all 32 are full.
- `fx.off`: ends every effect of the **same zone id and same priority** (identical ids, no overlap logic). It holds no effect slot of its own.
- `expiry_ms`: when `e >= expiry_ms` the effect ends.
- Idle: no opaque LED anywhere in the composed frame.
- `flow_fx_cmd` field use: solid `colour`; fade `colour`, `a` = duration_ms, `b` = curve (0 linear, 1 ease); blink `colour`, `a` = on_ms, `b` = off_ms, `c` = count; pulse `colour`, `a` = period_ms, `b` = min_percent; gradient `stops`, `n_stops`, `a` = turn_ms; rotate `colour`, `a` = turn_ms, `b` = tail; level `colour`, `stops[0]` = background, `a` = level, `b` = start (0 unless wired), `c` = 1 when background is `none` **(r5)**; off nothing.

## 10. Flash safety stage (working definition, brackets pending Q-D analysis) **(r4)**

Called once per 20 ms tick with the **candidate output frame chosen by `frame_mux`** (section 11), before the limiter, with a flag `holdable`: true for the flow frame and the idle frame; false for device off, device patterns, flow fault, source error and stale. A non-holdable frame always passes, but its changes are observed, so the next holdable frame is held if the combined sequence would break the limit (owner answer, finding F3).

**Signals.** A 256-entry const table `lin[]` converts an 8-bit code to linear light 0..255 (working definition: the sRGB decoding, rounded; generated by a script that is kept with the table). Per LED, with `lr`, `lg`, `lb` the linear values: `y = (2126 lr + 7152 lg + 722 lb) / 10000` truncated (0..255); `red = lr` if `4 lg <= lr` and `4 lb <= lr`, else 0. Threshold `T = ceil(255 * pp / 100)` with pp = [10] for `y` and [5] for `red`, on the linear value (finding F13).

**Detectors.** A *swing detector* (state `dir` none/up/down and `ref`) with a ring of the timestamps of its last [8] changes runs on each of: the **region value** of `arc_a`, `arc_b`, `centre` and `ring` (sum over the LEDs divided by their number, truncated) for `y` and for `red` (8 detectors), **and on every LED** for `y` and `red` (72 detectors; finding F14, so one bright LED that chases around the ring is seen). Swing rule: first sample `ref = v`. With `dir` none: if `|v - ref| >= T` then `dir` = sign of the move, `ref = v`, and this is a **change** (timestamp = this tick). With `dir` up: if `v > ref` then `ref = v`; else if `ref - v >= T` then a change, `dir` = down, `ref = v`. With `dir` down: mirror. Plateaus keep `ref`. Timestamps older than 1000 ms (`(uint32_t)(now - t) >= 1000`) are dropped on every call, held or not.

**Limit.** A detector is over the limit when its changes inside the window exceed `FLOW_SAFETY_MAX_CHANGES`. **The value is a parameter until the Q-D analysis decides (owner answer 2026-12-19):** [6] for the reading "a flash is a pair of opposing changes, [3] flashes per second" (paired), [3] for the literal reading "every change after the first is a flash". Both are tested; the product value is set by the analysis. The ring of timestamps must be larger than the value.

**Decision.** Each detector is first evaluated on a temporary copy of itself (no full copy of the state). If no detector would exceed the limit, or the frame is not holdable, the detectors are committed and the candidate is output. Otherwise the **previous output frame and its reference frame** are output ("held"), the detectors are not changed except that the held frame is fed as the new sample, and the hold is recorded. A release is therefore tested like any other change. A hold cannot last longer than the window. At the first frame there is no previous output and the candidate passes.

`flow_safety_filter` returns `FLOW_SAFETY_PASS` or `FLOW_SAFETY_HELD`. The indication frames of section 11 are never held. **Not covered:** the scaling of the limiter after this stage (a cap change); the flash standard for an indicator light (open, Q-D); the numbers.

## 11. Device indication frames (working definitions; the owner approves or replaces them, Q-L and Q-M)

Precedence, highest first: device off, device pattern (SYS-018), flow fault **(r4: also a load that failed, and a flow thread that stopped)**, source error, stale, flow output, idle.

| Indication | Frame | Notes |
|------------|-------|-------|
| Device off | all dark | SYS-017 |
| Flow fault | ring `#ff00ff` pulse, period 2000 ms, `min_percent` 20 | |
| Source error (SYS-010) | ring orange pulse, period 1500 ms, 20 % | |
| Stale (SYS-033) | ring cyan pulse, period 3000 ms, 20 % | |
| Idle (no opaque LED in the flow output, no fault, error or stale) | centre `white` at 5 %, ring dark | |
| Device patterns `DP_START`, `DP_AP`, `DP_CONNECTING`, `DP_CONN_LOST`, `DP_UPDATE`, `DP_RESET` | **test placeholders**: ring solid in six distinct colours (`white`, `purple`, `yellow`, `red`, `blue`, `green` in that order) | SYS-018 (Draft) owns the real patterns. Step 4 and T8 test selection, priority and reference-frame handling, not appearance |

### 11a. Default appearance of the six job states (working proposal for Q-L, used by the preset `default-status`)

| State | Appearance |
|-------|-----------|
| `unknown` | `white` solid at 20 % of full (`#333333`) |
| `building` | `blue` rotate, `turn_ms` 2000, tail 4 |
| `success` | `green` solid |
| `unstable` | `yellow` solid |
| `failure` | `red` blink, `on_ms` 500, `off_ms` 500 |
| `aborted` | `purple` solid |

Each row is one `map_colour` that maps only its state (the others give `none`) feeding one `fx.*` node on the ring at the same priority; only one is active at a time.

## 12. Error codes (`enum flow_err`)

`FLOW_OK`, `FLOW_ERR_SIZE`, `_SYNTAX`, `_DEPTH`, `_DUP_KEY`, `_UNKNOWN_KEY`, `_UTF8`, `_CHARSET`, `_NUMBER`, `_SCHEMA`, `_UNKNOWN_NODE` (a node `type` that does not exist), `_UNKNOWN_ID` (a wire names a missing id), `_UNKNOWN_PORT`, `_WIRE_DIR`, `_PARAM_MISSING`, `_PARAM_RANGE`, `_TYPE`, `_CMP_OPERAND`, `_FANIN`, `_UNWIRED`, `_CYCLE`, `_DUP_ID`, `_DUP_ROW`, `_STATE_NAME`, `_LIMIT_NODES`, `_LIMIT_WIRES`, `_LIMIT_FX`, `_LIMIT_POLL`, `_LIMIT_FLOWS`, `_LIMIT_ROWS`, `_LIMIT_POOL`, `_LIMIT_STRING`, `_HOST` (URL userinfo or scheme; also from `flow_hosts`), `_SLOT` (**(r5)** a `credential` that is not a slot name of section 1). **(r4)** Compact form only: `_COMPACT` (magic, reserved bytes, length, an index, count or tag out of range, or `n_in` and `in_wire` that disagree with the wire table), `_CRC`, `_NEWER` (schema number above the one this image knows). Usage of existing codes: a wrong JSON type of a parameter is `_TYPE`; a missing or empty required top-level key is `_SCHEMA`; a wire that is not a pair of strings with a dot is `_SYNTAX`. **Precedence (r5):** the first error found wins, in this order:
1. size, then syntax, depth, UTF-8 and number grammar over the whole text, in byte order;
2. unknown and duplicate keys outside `params`, top-level values and their characters, node `id` and `type`, and the counts of nodes, wires and states, in byte order; then missing top-level keys, then declared states that repeat;
3. parameters, node by node: first unknown and duplicate keys, then the values in the parameter order of section 8;
4. ids and missing parameters, node by node;
5. wires, in the order of the text;
6. cycle, types, relations between parameters, limits per flow.

**Causes that the names do not show (r5):**

| Cause | Code |
|-------|------|
| `schema` is another text, or `name` or `nodes` is empty | `_SCHEMA` |
| A top-level value, a node or a node key has the wrong JSON type | `_TYPE` |
| A node without `id` or `type` | `_SCHEMA` |
| A text or id over its length | `_LIMIT_STRING` |
| More than [8] states | `_LIMIT_ROWS` |
| A declared state that repeats a built-in or declared one | `_STATE_NAME` |
| An unknown name of an enum or a colour, or a colour that is not `#rrggbb` | `_PARAM_RANGE` |
| `none` where a colour is needed, 0 `rows`, or not 2 to 4 `stops` | `_PARAM_RANGE` |
| A `pointer` that is not a restricted JSON Pointer | `_PARAM_RANGE` |
| `in_min` equal to `in_max`, `min` over `max`, `low` over `high` | `_PARAM_RANGE` |
| Plain `http` with a `credential` (plan 30, Q-I), or a wrong host or port | `_HOST` |

## 13. Stored (compact) form

Little-endian, fixed sizes, no pointers. **Ids:** node type ids are the 1-based position of the node in the table of section 8 (rows with two names such as `and`, `or` count separately in the order written); port ids are the 0-based position in the port order of that row (inputs first, then outputs); parameter ids are the 1-based position in the canonical parameter order of that row; enums are the 0-based position in the list given for the parameter (`zone`: ring, arc_a, arc_b, centre; `curve`: linear, ease; `op` as listed; `on`: rise, fall, both).
**(r4)** Node type ids are the table index plus 1 (the same rule as written below). Header 16 bytes: magic `LFL1` (4), schema number (2, value 1), reserved (2, zero), total length including the header (4), CRC-32 (4) over every byte after the header (IEEE 802.3: reflected, polynomial `0xEDB88320`, initial `0xFFFFFFFF`, final xor `0xFFFFFFFF`).
Body: `n_nodes` (2), `n_wires` (2), `n_states` (1), reserved (3, zero); the node table in canonical order (each: type id (1), id string (17, NUL padded), `n_in` (1), `in_wire[3]` (1 each, `0xFF` = unwired), `params_off` (2), `params_len` (2)); the wire table in canonical order (each: from node, from port, to node, to port, 1 byte each); the state names (each 17 bytes); the document texts (`name` 33, `description` 129, `author` 33, `licence` 33, `version` 17, NUL padded); `pool_len` (2) and the parameter pool. A pool record is: parameter id (1), **(r4) length (2, little-endian)**, value bytes: int32 little-endian for numbers; 1 byte for booleans and enums; text without NUL; a colour is 4 bytes (kind: 0 none, 1 rgb; r, g, b); `rows` is a count byte then pairs (each element encoded as its type: number 4, state id 1, text length byte plus text, colour 4, bool 1; **(r4)** the key of a `map_state` row and the constant of `cmp` carry a leading **tag byte**: 0 number (4 bytes), 1 text (length byte plus text), 2 bool (1 byte); any other tag is `_COMPACT`); `stops` is a count byte then colours. The pool is at most [2048] bytes. At the limits the form is about 4.7 KB. Because the writer is deterministic, a byte golden vector exists for the 4.5 example (T11).
