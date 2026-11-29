# Owner decisions of 2026-11-29 on the requirement texts of the round board (in the working session; recorded by the assistant)

Context: the hand-off `2026-11-29-handoff-s6-done-owner-text-list.md` lists six draft texts. The owner takes them one question at a time, each with the situation, the consequences and a recommendation. The assistant writes the text; only the owner approves a status.

| # | Question | Owner answer | Recorded in |
|---|----------|--------------|-------------|
| 1 | SYS-028 and MECH-001 give three different sizes (statement 53 mm plus or minus 5 mm, criterion 48 to 65 mm, amendments 66 mm; the housing is 65.5 mm). How is the text fixed? | **Fold the amendments into SYS-028 and MECH-001** (the recommendation): both statements read 48 mm to 66 mm, design value [65.5] mm | `docs/requirements/system.md` (SYS-028), `docs/requirements/mech.md` (MECH-001) |
| 2 | Approve SYS-028 as folded? | **Approve** (the recommendation) | `docs/requirements/system.md` (SYS-028 status) |
| 3 | NEED-014 still says the sweet spot is the average, 53 mm, while the design is 65.5 mm. Dated clarification, rewrite, or leave? | **Rewrite the statement** (not the recommendation, which was a clarification line) | `docs/requirements/needs.md` (NEED-014) |
| 4 | Is the new wording right: heading "Size between a table-tennis ball and a tennis ball", statement "The device is between the size of a table-tennis ball and a tennis ball, close to the tennis ball."? | **Wording is right** (the recommendation); NEED-014 stays Draft like every need | `docs/requirements/needs.md` |
| 5 | Approve HW-001 (LED ring layout, draft amendment 2026-11-28) as drafted? Evidence read with pcbnew on the stored board: 36 LED footprints, all on F.Cu; ring radius deviation 0.0000 mm and azimuth deviation 0.0001 degrees (limits 0.2 mm and 1 degree), centre LEDs 0.0000 mm from nominal; TC-201 not formally run | **Approve, brackets stay** (the recommendation) | `docs/requirements/hw.md` (HW-001 status) |
| 6 | HW-005 (antenna keep-out): its statement says no LED inside the keep-out area, the board has 4 ring LEDs 2.40 to 2.95 mm from the strip. Fold the amendment, approve, or keep Draft? Evidence: strip rule area 0 DRC findings, module courtyard overlaps exactly D15 to D18 (DEV-004), no range test | **Fold and approve** (the recommendation): statement now "module at the board edge, antenna end flush; 4.6 mm strip free of copper, components and wire on every layer; the only parts inside the library courtyard are [4] ring LEDs at least [2.4] mm from the strip (DEV-004)"; acceptance: strip rule area and DEV-004 findings only, and the range test of SYS-038 | `docs/requirements/hw.md` (HW-005) |
| 7 | Approve SYS-001 (status indicator ring: [32] ring LEDs in two arcs and [4] under the centre button, individually controlled) as drafted? The rationale rests on [540] mA from 15 mA per LED while the LED part and its current are open (gate (d)) | **Approve, brackets stay** (the recommendation); the LED current basis stays an open owner item | `docs/requirements/system.md` (SYS-001 status) |
| 8 | Approve SYS-032 (level display: fill through the two arcs and gaps, 32 ring LEDs, 3.1 % steps, start LED by SYS-047) as drafted? SYS-047 is still Draft; no firmware counts LEDs | **Approve** (the recommendation); SYS-047 stays Draft | `docs/requirements/system.md` (SYS-032 status) |
| 9 | Confirm the HW-010 amendments of ADR-0023, ADR-0024 and ADR-0025 (text written by the assistant)? Checks that ran: step windows and gate logic as tests on the netlist, desk calculations; not run: TC-210, any measurement; no goldfish review of the final gate text since RV-017 | **Confirm; the independent gate review stays an order condition** (the recommendation) | `docs/requirements/hw.md` (HW-010 amendments and a confirmation line), `docs/standards/deviations.md` (DEV-008 note) |

## What changed in the records
- HW-010: the three amendments are marked confirmed by the owner; a confirmation line lists the open order conditions. The status line of the requirement is unchanged (it was already Approved). DEV-008 gets a dated note and stays open.
- SYS-032: Approved by the owner (answer 8); SYS-047 stays Draft.
- SYS-001: Approved by the owner (answer 7); brackets stay, the LED current basis (gate d) is not settled.
- HW-005: statement and acceptance restated for the round board and Approved by the owner (answer 6); the old statement is kept in the amendment line; the compliance matrix row says so.
- HW-001: Approved by the owner (answer 5); the draft amendment is folded into the text; brackets stay.
- NEED-014 (Draft): heading and statement restated as "close to the tennis ball"; the calculation says the 53 mm average is no longer the target.
- SYS-028: statement, rationale and acceptance criterion restated; the two amendments are marked "folded into the text above"; a "Fold" line records the owner's choice. The status is Approved by the owner (answer 2); the values in square brackets stay open until measured.
- MECH-001 (Approved): the statement now says 66 mm (the value of the approved amendment of 2026-11-28); a "Fold of the amendments" line records that no limit changes.

## Open after this answer
- NEED-014 is restated (answers 3 and 4); its 2026-11-03 sentence is kept in the Source line. Still open in it: may a flat base or stand be larger?
- `docs/plans/05-mechanical-design.md` (lines 19 and 70) still says 48 to 65 mm; the plan 05 revision for the round board is open (the FreeCAD generators make the 53 mm housing).
- SYS-047 (start LED of SYS-032) stays Draft.
- Conditions before any order, from answer 9: goldfish review of the final gate text (HW-010 with ADR-0024 and ADR-0025), TC-210 on a bench, the Yageo RT drift deviation record for R_ILIM1 and R_ILIM2 (the owner decides), DEV-008, the antenna range test (HW-005), the LED current basis (gate d).
- HW-005 is Approved before its range test: a failed test fails the requirement, and plan 08 restarts at S1 (plan 08 risk 5). DEV-004 stays open.
