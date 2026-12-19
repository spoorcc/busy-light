# lumnal.flow/1 annex (Draft, revision 2)

- **Status:** Draft, part of plan 30 (`docs/plans/30-flow-programming.md`). Not approved. Values in brackets are the Kconfig defaults; the spike of plan 30 (increment 0) may change them, never the rules.
- **Role:** normative definition of the format, node types, ports, evaluation rules, effect arithmetic and device indication frames for schema `lumnal.flow/1`. Where the plan text and this annex differ, **this annex wins**. The host build of the validator (`flow_validate.c`) is the oracle; the JSON Schema `lumnal-flow-1.schema.json` documents what a schema can express.
- **Dependencies on Draft records:** fill order and start LED of `fx.level` depend on SYS-047 (Draft); device indication frames depend on SYS-018 (Draft). Section 11 gives working definitions that the owner approves or replaces.

## 1. Document

Top-level keys, in canonical order: `schema`, `name`, `description`, `author`, `licence`, `version`, `states`, `nodes`, `wires`.
Required: `schema`, `name`, `nodes`, `wires`. All others optional. Unknown keys at any level are rejected.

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

Character rules: display text (`name`, `description`, `author`, `licence`, `version`) uses `[A-Za-z0-9 _.-]`. Node ids `[a-z][a-z0-9_]{0,15}`. Credential slot names `[a-z][a-z0-9-]{0,15}`. Other strings (URL, JSON Pointer, text constants) are ASCII 0x20 to 0x7E. Any other byte, invalid UTF-8, NUL or control character is rejected.
Numbers are JSON integers matching `-?(0|[1-9][0-9]*)` and fitting int32. Fractions, exponents and leading zeros are rejected. Booleans are `true` and `false`. Nesting depth at most [8]; the parser is not recursive; duplicate keys are rejected.

## 2. Canonical form (export)

Compact JSON, no whitespace, one `\n` at the end, ASCII only. Keys in the order of section 1; inside a node `id`, `type`, `params`; inside `params` in the order of the parameter column of section 8. Integers in decimal. Strings contain no escapes (the charset has none). Nodes are in **topological order**, ties broken by ascending id (byte order). Wires are sorted by the topological index of the target node, then by the port order of section 8, and then by the source node index. A document is canonical if re-exporting it gives the same bytes. The 4.5 example of the plan is canonical and is a golden vector.

## 3. Types, validity and conversions

Types: `event`, `bool`, `number` (int32; levels in permille 0 to 1000), `colour` (r, g, b, 8 bits), `state` (built-in or user-named), `text` (at most [32] bytes of ASCII).
Every value has a `valid` flag and a `produced_ms` (`uint32_t`). An invalid value means "no value yet" (state: `unknown`). Implicit conversions: `state -> text`, `bool -> number` (0 or 1), `number -> bool` (non-zero). `event` has no conversions. Use `edge` for `bool -> event`.
An input port takes **one wire**. An unwired input is allowed only where section 8 gives a default; otherwise the validator rejects the flow. Polymorphic nodes (`delay`, `debounce`, `stale`, `latest`, `select`) take the type of their first wired input; `latest` and `select` need `a` and `b` of the same type; `latest` does not accept `event`.

## 4. Colour table (working values, to be checked against SYS-001 at 2 m)

`red` ff0000, `green` 00ff00, `blue` 0000ff, `yellow` ffd000, `orange` ff6000, `white` ffffff, `purple` a000ff, `cyan` 00ffff, `off` 000000 (opaque black). Also `"#rrggbb"` (lower case hex). `none` (transparent) is accepted only where a parameter says so.

## 5. Zones and LED order

Logical LED order is the chain order of ADR-0027: ring `0` to `31`, centre `32` to `35`. `ring` = 0 to 31, `arc_a` = 0 to 15, `arc_b` = 16 to 31, `centre` = 32 to 35. The index map from logical to chain position is a board fact supplied by `app_config` (identity by default). Fill order of `fx.level`: from the start LED `s` increasing with wrap over the 32 ring LEDs (the order of SYS-047, Draft; until it is approved this rule stands, and `s` is 0 unless wired).

## 6. Evaluation

1. A source posts a value; the engine copies it to the source node outputs (valid, `produced_ms` = the time it was produced) and runs every node downstream of that source **once**, in topological order. Nodes not downstream do not run. Timed nodes (`delay`, `debounce`, `stale`, `src.timer`) also run when due.
2. A node computes only when **all** its wired inputs are valid. Otherwise its outputs stay as they were (initially invalid). Exceptions: `stale` always has a valid output; `latest` computes when at least one input is valid.
3. `produced_ms` of a node output is the largest `produced_ms` of the inputs that took part, except `latest`, which takes that of the chosen input, and timed nodes, which take the time they emit.
4. Integer rules: `scale` computes `out_min + (x - in_min) * (out_max - out_min) / (in_max - in_min)` with 64-bit intermediates and truncation toward zero, then clamps to `out_min`..`out_max` (either order); `in_min` equal to `in_max` is rejected. `math` uses 64-bit intermediates and saturates to int32; division is not offered. `hyst`: output false until the input rises to `high`, then true until it falls to `low`; initial output false, valid after the first input.
5. Timing: `flow_engine_run(now_ms)` is called every [20] ms. Per call the engine first handles the queued events in arrival order, then timers due (`(uint32_t)(now_ms - due) < 0x80000000`), in topological order. Timers have the granularity of the call spacing.
6. Queue: each source has one slot that holds the **latest** pending value (a newer value replaces an unhandled older one, so a drop never leaves an old value). Event-type sources (`src.timer`, `src.manual`, `heartbeat`) share an ordered queue of [16] entries; its overflow raises the flow fault. Rate limits: [10] posts per second per source and [2] per second for `src.manual`; excess posts are coalesced as above, counted and logged, never silently lost.
7. Source failure: the glue calls `flow_engine_post_error(source_id)`. After [3] successive errors of one source the engine reports `src_error` until that source posts a valid value. `src_stale` is reported when a push-only source has no valid push or heartbeat for [5] min (SYS-033).
8. Cost: the engine reads an injected microsecond counter. One event over [2] ms or one tick over [5] ms raises the flow fault for that flow.

## 7. Port and parameter notation

`in:` input ports, `out:` output ports. Defaults in `()`. `p:` parameters in canonical order.

## 8. Nodes

| Node | Ports | Parameters |
|------|-------|------------|
| `src.push` | out: `state` (state), `level` (number), `heartbeat` (event) | none. One endpoint (SYS-040); each value goes to every enabled `src.push` node |
| `src.poll` | out: `value` (number), `text` (text), `ok` (bool), `error` (event) | p: `url` (text, <= [128]), `interval_ms` (>= [10000]), `pointer` (text, restricted JSON Pointer, ADR-0005 items 2 and 3), `credential` (slot name, optional) |
| `src.jenkins` | out: `state` (state), `error` (event) | p: `url`, `interval_ms`, `credential` |
| `src.timer` | out: `out` (event) | p: `interval_ms` (>= [1000]), `once` (bool, false) |
| `src.manual` | out: `out` (event) | none |
| `cmp` | in: `a`, `b` (number, state or text; `b` optional when `value` is set) | p: `op` (`eq`, `ne`, `lt`, `le`, `gt`, `ge`; the last four on numbers only), `value` (constant for `b`: number, or text or state name) ; out: `out` (bool). Exactly one of wired `b` and `value` |
| `in_range` | in: `in` (number) | p: `min`, `max`; out: `out` (bool) |
| `and`, `or` | in: `a`, `b` (bool) | out: `out` (bool) |
| `not` | in: `in` (bool) | out: `out` (bool) |
| `edge` | in: `in` (bool) | p: `on` (`rise`, `fall`, `both`; `rise`); out: `out` (event) |
| `map_state` | in: `in` (number, text or bool) | p: `rows` (<= [16] pairs `[value, state]`); out: `out` (state). Unmapped gives `unknown` (valid) |
| `map_colour` | in: `in` (state) | p: `rows` (<= [16] pairs `[state, colour]`); out: `out` (colour). Unmapped gives `off` |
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
| `fx.level` | in: `level` (number, permille), `start` (number, 0 to 31, optional) | p: `priority`, `expiry_ms`, `colour`, `background` (`none`) ; zone is always `ring` |
| `fx.off` | in: `trigger` (event) | p: `zone`, `priority` |

Limits: at most [16] `fx.*` nodes over all enabled flows (each owns one effect slot, so the effect table cannot overflow); at most [4] `src.poll` and `src.jenkins` nodes over all enabled flows; `priority` 0 to 5 in user flows; time parameters at most [3600000] ms.

## 9. Effect lifetime and arithmetic

Lifetime rules 1 to 6 are in the plan, 4.3. Per-LED output of an effect is an RGB value plus **opaque** or **transparent**. The compositor takes, per LED, the opaque value of the effect with the highest priority (same priority: latest start); if none, the LED is dark.
- `fx.solid`: opaque colour on the zone. `off` is opaque black.
- `fx.fade`: from the colour shown on that LED in the composed frame at the moment of the change (the value before the safety stage) to the target over `duration_ms`. Progress `t` in 0..1000 permille; `linear` e = t; `ease` e = `t*t*(3000 - 2*t) / 1000000` (integer, truncating). Value = `from + (to - from) * e / 1000` per channel, truncating toward zero. After the end the effect holds the target.
- `fx.blink`: starts in the on phase at its start time. On phase opaque colour; off phase **transparent**. After `count` cycles the effect ends (rule 4).
- `fx.pulse`: triangle wave, period `period_ms`, starts at maximum. Brightness percent b goes between 100 and `min_percent`; channel = `colour * b / 100`, truncating. Always opaque.
- `fx.gradient`: LED k of an N-LED zone takes position `p = (k * 1000 / (N - 1) + shift) mod 1000` per mille; `shift = now * 1000 / turn_ms mod 1000` (0 when fixed); stops are evenly spaced over 0..1000 and the last stop joins the first when rotating; integer linear interpolation per channel, truncating. Active only while `enable` is true. Opaque.
- `fx.rotate`: head position `h = (now * N / turn_ms) mod N`, increasing LED index; LED at distance d behind the head (0 <= d < `tail`) shows `colour * (tail - d) / tail`, truncating; others transparent.
- `fx.level`: `lit = level * 32 / 1000` full LEDs in fill order from `start`; the next LED shows `colour * ((level * 32) mod 1000) / 1000`; LEDs beyond show `background` (`none` = transparent). Level clamps to 0..1000. The limiter may dim lit LEDs (SYS-032 amendment).
- `expiry_ms`: when it has passed since start, the effect ends.

## 10. Flash safety stage (working definition, brackets pending Q-D analysis)

Called once per tick with the composed frame (before the limiter). Per region (`arc_a`, `arc_b`, `centre`, `ring`) it keeps the last [50] output samples (one per 20 ms tick, also when the frame did not change):
- Luminance sample `Y` = mean over the region's LEDs of `(2126 r + 7152 g + 722 b) / 10000` (8-bit values, no gamma), in percent of 255.
- Red sample `R` = mean over the LEDs of `r` where `4 g <= r` and `4 b <= r`, else 0, in percent of 255.
- A *change* is a move between local extrema of at least [10] percent points of `Y` (or [5] of `R`). A *flash* is two consecutive changes in opposite directions. Count flashes whose second change lies inside the last 1000 ms.
- The candidate frame is accepted only if appending its sample to the **output** history keeps every region's count at or below [3]. Otherwise the stage outputs the previous output frame ("held") and records a hold. Releasing the hold is the same test, so a release is counted like any other change.
`flow_safety_filter` returns `FLOW_SAFETY_PASS` or `FLOW_SAFETY_HELD`. A device indication frame from section 11 is passed through the same stage in tests (it must never be held).

## 11. Device indication frames (working definitions; amend SYS-018 when approved)

| Indication | Frame | Notes |
|------------|-------|-------|
| Flow fault | ring `#ff00ff` pulse, period 2000 ms, `min_percent` 20 | distinct from job colours |
| Source error (SYS-010) | ring orange pulse, period 1500 ms, 20 % | |
| Stale (SYS-033) | ring cyan pulse, period 3000 ms, 20 % | |
| Idle (no effect, no fault) | centre `white` at 5 %; ring dark | |
| Device off | all dark | |
The other device patterns (start, AP, connecting, connection lost, update, reset) stay owned by SYS-018 and are inputs of `frame_mux`. The blind test of SYS-018 includes these four.

## 12. Error codes (`enum flow_err`)

`FLOW_OK`, `FLOW_ERR_SIZE`, `_SYNTAX`, `_DEPTH`, `_DUP_KEY`, `_UNKNOWN_KEY`, `_UTF8`, `_CHARSET`, `_NUMBER`, `_SCHEMA`, `_UNKNOWN_NODE`, `_UNKNOWN_PORT`, `_PARAM_MISSING`, `_PARAM_RANGE`, `_TYPE`, `_FANIN`, `_UNWIRED`, `_CYCLE`, `_DUP_ID`, `_LIMIT_NODES`, `_LIMIT_WIRES`, `_LIMIT_FX`, `_LIMIT_POLL`, `_LIMIT_FLOWS`, `_LIMIT_STRING`, `_STATE_NAME`, `_HOST` (flow_hosts), `_SLOT` (flow_credentials).

## 13. Stored (compact) form

Little-endian, fixed sizes, no pointers. Header 16 bytes: magic `LFL1` (4), schema number (2), reserved (2), length (4), CRC-32 over everything after the header (4). Then: `n_nodes` (2), `n_wires` (2), `n_states` (1), reserved (3); the node table (each: type id (1), id string (17), `n_in` (1), `in_wire[LUMNAL_FLOW_MAX_IN]` (1 each, `0xFF` = unwired), `params_off` (2), `params_len` (2)); the wire table (each: from node, from port, to node, to port, 1 byte each); the state names (each 16 bytes); the document texts (`name` 33, `description` 129, `author` 33, `licence` 33, `version` 17); the parameter pool (`pool_len` (2) then bytes). A parameter record in the pool is: parameter id (1), length (1), value bytes (integers int32 little-endian; booleans 1 byte; text without NUL). `LUMNAL_FLOW_MAX_IN` is 3. The pool is at most [2048] bytes.
