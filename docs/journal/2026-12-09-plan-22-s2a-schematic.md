# 2026-12-09: plan 22 S2a, schematic hygiene (no change of parts or connections)

Continues `docs/journal/2026-12-09-plan-22-s1b-canary.md`. Plan: `docs/plans/22-blocking-hardware-gate.md` S2a and section 5.1.

## Test-first step
- `hw/kicad/tests/test_sq_generated.py`: the schematic that `layout_full.py` generates runs through the schematic group of
  the gate (approved policy). One test per rule; SQ-01 to SQ-05 and SQ-08 are `expectedFailure` and lose the decorator in the
  commit that fixes the rule (SQ-08 in S2b). Today: 6 xfailed, the other 6 rules pass.
- `hw/kicad/tests/test_netlist_equivalence.py`: the partition of pins into nets of the generated sheet equals the golden graph
  of the S0 board (`golden-22-s0-netgraph.json`, 87 nets); only `Net-(J1-D+-PadA6)`, `Net-(J1-D--PadA7)`, `Net-(U9-EN)` may be
  renamed (to `USB_DP_RAW`, `USB_DN_RAW`, `CHIP_EN`). It has mutation self-checks.
- **Naming deviation from plan section 5.1 item 7 (same intent, smaller change):** the plan says to refresh `board.net` and
  point the tests of the stored files at a frozen copy `board-stored.net`. Ten readers of `board.net` describe the stored
  files, which stay as they are until S5. So `board.net` stays the netlist of the stored files, and the one test that compares
  the generator output (`test_regenerated_netlist_equals_the_generated_one`) reads the new `board-generated.net`, refreshed in
  S2a, S2b and S3. At S5 both are equal again and `board-generated.net` is deleted. CI stays green at every commit.

## SQ-02, SQ-03, SQ-04 fixed (generator commit)
- SQ-03: U7 pin 6 and U8 pin 5 are `power_out` in the box symbols; the legend rows of `+5V` and `+3V3` (PWR_FLAG) are gone,
  VBUS_IC, VBUS and GND keep theirs. KiCad's netlist records pin types, so `board-generated.net` changed (3 pin types).
- SQ-04: labels `USB_DN_RAW` and `USB_DP_RAW` on the vertical wires between J1 and U6, `CHIP_EN` on a stub below the reset
  wire (clear of the U9 pin). The three nets were `Net-(J1-D+-PadA6)`, `Net-(J1-D--PadA7)`, `Net-(U9-EN)`.
- SQ-02: `pw()` honours `hide` only for GND; 83 non-ground names (72 of them at the ring) are visible. To keep SQ-06
  passing: new `left` option of `pw()` (name left of the symbol) for the LED `+5V`, U10 `+3V3` and R_SU1 `VBUS_IC`; the ring
  caption moved up (159), the GATE_OK caption up (207), the buffer caption shortened. Rendered with `kicad-cli sch export pdf`
  and looked at: USB labels and an LED cell are clear.
- Found while testing: `layout_full._build()` mutates the module-level `PLACE`, so a second build in the same process places
  parts twice (`R16, R16`). The new tests use `sheet_build.build_sheet` (own process), as the older ones do.
- Evidence: hardware suite on a snapshot of this state: 763 passed, 1 skipped, 3 xfailed (SQ-01, SQ-05, SQ-08); ERC strict
  error-free (`test_strict_erc_has_no_error`); connectivity equal to the S0 board up to the three renames.
