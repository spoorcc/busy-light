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

## CI red after the S2a pushes (found 2026-12-09)
- **192bc20** (the S2a test commit): `ci` hardware and `fab-release` failed with 2 tests (SQ-06 and SQ-07 of
  `test_sq_generated.py`). I had pushed after running only three test files, and did not check CI. Cause: the tests built
  the sheet in-process, after other tests had built it, so parts were placed twice (`layout_full.PLACE` is mutated by a
  build). dac7450 had already switched both new tests to `sheet_build.build_sheet` (own process).
- **dac7450** (SQ-02/03/04): `fab-release` failed with 1 test: `scripts/tests/test_hw_set_identity.py` demands that the
  schematic written by `hw_set_identity.py` equals the stored schematic byte for byte (plan 21's "stored equals generated").
  Plan 22 breaks that on purpose between S2a and S5 and the plan did not list the test. Fix: the test now asserts that the
  script writes the generator's schematic (its contract) and keeps "stored equals generated" as an `expectedFailure` that
  the S5 commit removes. The hardware job of `ci` was still running for dac7450 when this was written.
- Lesson, as for the mypy break: run the whole `scripts` suite and `hw/kicad/tests` before every push, and read CI after it.
  The hardware suite needs about 4 minutes; `snapsuite.sh` runs it on a snapshot of the tree in the background.

## CI green again (6b7bc3a)
- `ci` and `fab-release` passed on 6b7bc3a (the identity-test split). The earlier reds (192bc20, dac7450) are explained above.

## SQ-01: Function field of every part (generator commit)
- `hw/kicad/gen/part_functions.py`: one sentence per part (133), written by the assistant for the owner's spot check (D60).
  The 25 parts whose text SQ-01 wants drawn (protection parts, pull and series resistors, the two DNP capacitors) carry short
  texts of 20 to 33 characters; the other 108 are hidden BOM fields up to 80 characters. A protection part cites an ID.
  `tests/test_part_functions.py` (7 tests, 297 subtests; red before the module existed): every part has exactly one text,
  length and form, not equal to value or reference, IDs on protection parts, the drawn set equals the SQ-01 set.
- `layout_full.py` writes the field; `FUNCTION_TEXT` holds the position of each drawn text (dx, dy, justification, and
  "v" for upright). The positions were found by search against a map made from the real render, because the rule's text
  boxes are about 0.5 mm smaller than the glyphs KiCad draws and it does not know power-symbol graphics:
  1. first search against the rule (SQ-06) only: it passed, and the render showed texts touching labels, reference and value
     texts, a ground symbol and each other (R24, R25, U6, R21);
  2. second search against an obstacle map made from a render without the Function texts, with margins, the sheet edge,
     the part's own body and pins, and the other placed texts;
  3. check on the real render: render with and without the Function texts, select the Function pixels by their purple, count
     those within 0.4 mm of other content. First result: 3 of 23 text groups touched; after correcting the placements and the
     angle bug below: 0 of 23.
  These scratch scripts (`obs_place.py`, `fn_check.py`) are not in the repository (they need poppler, PIL, scipy and a
  KiCad render); the result above is therefore evidence from this session, not a repeatable test.
- Bug found by the check: for a symbol turned by 180 degrees (R_ILIM1) the stored field angle was 0, so KiCad drew the text
  upside down and flipped its justification (it stood on the other side of its anchor). The generator now stores
  `(effective angle - symbol turn) mod 360` for every turn. `test_sq_generated.py` has two new tests (angle of every drawn text;
  only the 25 parts draw one); the angle test fails on R_ILIM1 with the old logic (shown) and passes now.
- Remaining rough spots (seen in the render, not failures): `TVS3` and `TVS4` texts stand 8 to 16 mm from their parts and
  `R26` 16 mm to the left; both diodes are replaced in S2b. The two purple lines under U6 (U6 and R26) stand close together.
- Evidence: gate on the generated sheet: SQ-01 PASS (133 texts), SQ-06 PASS; only SQ-05 and SQ-08 fail. `scripts` 799 passed,
  1 xfailed; ERC strict clean. Hardware suite: see the next entry.
- Hardware suite on a snapshot of this state: 773 passed, 1 skipped (Freerouting jar), 2 xfailed (SQ-05, SQ-08), 324 subtests.

## CI green on the SQ-01 commit
- `ci` and `fab-release` passed on 8138a4e.

## SQ-05: five block frames (generator commit)
- **Five frames, not the ten blocks of the plan text.** Blocks that interleave on the sheet cannot be separated by
  rectangles without moving parts (U6 of the USB input stands between R26, R27, C34 of the supervisor; the supervisor
  caption sits between the CC block and the supervisor). So blocks that form one function share a frame:
  1. power input chain: USB-C input, CC detection, supply supervision (21 parts);
  2. power rails: current limit, test points, 3.3 V regulator, Kelvin shunt, supply-pin protection (20);
  3. processor with button, gate readback and LED data buffer (18);
  4. and 5. the LED ring in two halves, chain positions 1 to 18 (36 parts) and 19 to 36 plus the two spare capacitors (38).
  All 133 parts are inside exactly one frame, none has more than 40. The test states the expected content of each frame
  independently of the generator, and that the frames do not overlap and stay inside the sheet border.
- Layout changes this needed (all in the generator, no part or connection changed): the LED ring moved 34 mm right
  (`LED_X0` 252) so that the power-input frame and the ring frames cannot touch; a 12 mm gap between ring rows 2 and 3
  (the boundary of the two ring frames; `test_the_led_block_is_four_rows_of_nine_in_chain_order` states 33, 45, 33 mm); the
  spare capacitors C4, C32 follow; the sheet captions that stood in the border strip (y 8 to 12) moved to y 14 or below;
  the CC caption lost its details (they are in the Function texts) so that it ends inside the frame; the note on R28 and C55,
  C56, C59 is gone (the Function texts say it); the current-limit caption is shorter ("Current limit (ADR-0030)").
- Titles are sheet captions where one existed (USB-C power input, ESP32-C3-MINI-1 module, the LED chain) and new texts where
  not; every frame has a short "Function:" note.
- **Defects found only by looking at the render** (the rule passed in each case):
  1. `R_ILIM1`'s Function text was upside down. Cause: my own "fix" of the previous commit. KiCad does not add a 180 degree
     symbol turn to a field angle; it keeps the stored angle and flips left and right justification instead, and turns the
     orientation only for 90 and 270 degrees. The rule's text model (`hwq.rules_sch.text_box`) does not know the flip and
     does not model justification of vertical text (its docstring says so), so its boxes for 180 degree parts and vertical
     texts can be on the wrong side. Now: stored angle 0 for 0 and 180, the negative turn for 90 and 270, and a centred text for
     the 180 degree part (nothing to flip). `test_sq_generated.py` states these invariants (the earlier test encoded my wrong
     assumption and was corrected).
  2. the caption "Current limit (ADR-0030)" touched C2's value text.
- **Pixel check on the real render** (scratch script, not in the repository: needs poppler, PIL, scipy and a KiCad render):
  Function texts: 0 of 23 groups touch other content; free texts (captions, titles, notes): 0 of 25 texts. I first wrote a
  version of the free-text check that could not fail; the final one renders without the free texts and was shown to detect
  the C2 collision (26 pixels) when the caption is put back.
- Evidence: gate on the generated sheet: **only SQ-08 fails** (S2b). ERC strict clean; connectivity equal to the S0 board up
  to the three SQ-04 renames; `scripts` 799 passed, 1 xfailed.
- Hardware suite on a snapshot of this state: 776 passed, 1 skipped (Freerouting jar), 1 xfailed (SQ-08, S2b), 324 subtests.
