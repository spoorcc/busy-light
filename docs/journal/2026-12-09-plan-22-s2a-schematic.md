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
