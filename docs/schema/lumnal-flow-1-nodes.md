# lumnal.flow/1 node annex (Draft)

- **Status:** Draft, part of plan 30 (`docs/plans/30-flow-programming.md`). Not approved. The bracketed numbers are placeholders until the spike of plan 30 section 5 (increment 0).
- **Role:** normative list of node types, ports, types and parameters for schema `lumnal.flow/1`. The host build of the validator (`flow_validate.c`) is the oracle; this file and the JSON Schema document it.

Rules for all nodes:
- A wire is `["node.port", "node.port"]`, from an output port to an input port of the same type (plan 30 section 4.2 lists the three implicit conversions).
- Every input port takes exactly one wire. An unwired input uses its stated default, or the flow is rejected if it has none.
- Types: `event`, `bool`, `number` (int32; levels in permille), `colour`, `state`, `text`.
- Time parameters end in `_ms`. Named colours: `red`, `green`, `blue`, `yellow`, `orange`, `white`, `purple`, `cyan`, `off`; or `"#rrggbb"`.
- `zone` is one of `ring`, `arc_a`, `arc_b`, `centre`. `priority` is an integer 0 to 5 in user flows (6 and 7 are reserved for presets). `expiry_ms` is optional.

| Node | Input ports (type) | Output ports (type) | Parameters (default) |
|------|--------------------|---------------------|----------------------|
| `src.push` | none | `state` (state), `level` (number), `heartbeat` (event) | none |
| `src.poll` | none | `value` (number), `text` (text), `ok` (bool), `error` (event) | `url` (text, <= [128] bytes), `interval_ms` (>= [10000]), `pointer` (restricted JSON Pointer), `credential` (slot name, optional) |
| `src.jenkins` | none | `state` (state), `error` (event) | `url`, `interval_ms`, `credential` |
| `src.timer` | none | `out` (event) | `interval_ms` (>= [1000]), `once` (bool, false) |
| `src.manual` | none | `out` (event) | none |
| `cmp` | `a`, `b` (number, state or text) | `out` (bool) | `op`: eq, ne, lt, le, gt, ge, in_range (`min`, `max`); lt, le, gt, ge on numbers only |
| `and`, `or` | `a`, `b` (bool) | `out` (bool) | none |
| `not` | `in` (bool) | `out` (bool) | none |
| `map_state` | `in` (number or text or bool) | `out` (state) | `rows`: up to [16] pairs `[value, state]`; unmapped gives `unknown` |
| `map_colour` | `in` (state) | `out` (colour) | `rows`: up to [16] pairs `[state, colour]`; unmapped gives `off` |
| `scale` | `in` (number) | `out` (number) | `in_min`, `in_max`, `out_min` (0), `out_max` (1000); `in_min` equal to `in_max` is rejected; output clamped |
| `math` | `a`, `b` (number) | `out` (number) | `op`: add, sub, mul, min, max; saturating int32 |
| `hyst` | `in` (number) | `out` (bool) | `high`, `low` (`low` <= `high`) |
| `latch` | `set`, `reset` (event) | `out` (bool) | none; starts reset; reset wins on the same event |
| `delay` | `in` (any) | `out` (same type) | `delay_ms`; a value arriving while one waits replaces it |
| `debounce` | `in` (any) | `out` (same type) | `stable_ms` |
| `stale` | `in` (any) | `out` (bool) | `after_ms`; starts not stale; counts from enable |
| `latest` | `a`, `b` (same type) | `out` (same type) | none; picks the input with the later produced-at time; equal times pick `a` |
| `select` | `cond` (bool), `a`, `b` (number, colour or state) | `out` (same type) | none; `cond` true gives `a` |
| `fx.solid` | `colour` (colour) | none | `zone`, `priority`, `expiry_ms` |
| `fx.fade` | `colour` (colour) | none | `zone`, `priority`, `expiry_ms`, `duration_ms`, `curve`: linear or ease (linear) |
| `fx.blink` | `colour` (colour) | none | `zone`, `priority`, `expiry_ms`, `on_ms`, `off_ms`, `count` (0 = forever) |
| `fx.pulse` | `colour` (colour) | none | `zone`, `priority`, `expiry_ms`, `period_ms`, `min_percent` (10) |
| `fx.gradient` | none | none | `zone`, `priority`, `expiry_ms`, `stops` (2 to 4 colours), `rotate_ms_per_turn` (0 = fixed) |
| `fx.rotate` | `colour` (colour) | none | `zone`, `priority`, `expiry_ms`, `ms_per_turn`, `tail` (LEDs, 1 to 8) |
| `fx.level` | `level` (number, permille), `start` (number, optional) | none | `priority`, `expiry_ms`, `colour`, `background` (`off`); zone is always `ring` |
| `fx.off` | `trigger` (event) | none | `zone`, `priority` |
