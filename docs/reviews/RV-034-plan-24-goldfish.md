# Review Record RV-034

- **Subject:** `docs/plans/24-in2-gnd-plane.md`, draft 1 (commit 729761c) reviewed; draft 2 is the result
- **Type:** Design (a proposal about the stack-up use of In2 and the layer of the USB pair)
- **Date:** 2026-12-11 **Reviewer(s):** four stateless subagents (comprehension; antagonistic: electrical and safety, testability and audit, integration and manufacturability; readiness: see below)
  **Independent?** no for the author (the assistant ran the experiment and wrote the plan); the reviewers had no conversation context

## Comprehension check
The reviewer's read-back matched the intent (question, option A1, the numbers, the side finding about `gnd_coverage.py`, the scope if approved, the four owner questions). It listed nine unclear points: the HW-018 text said to be "cut"
(it is complete in `hw.md`), where "+5V via inside a +5V zone" is enforced, the centre LEDs, the factor-2 caveat, the unchecked stackup, `gnd_coverage` fraction on four layers, an unresolved citation (A3), no reproducibility step, and what the net-name fix means for the frozen trial
evidence. All are answered in draft 2 (sections 2, 4.2, 4.4, 5, 7).

## Findings of the three antagonistic reviews and resolutions
Merged by theme (53 raw findings: 16 electrical, 13 testability, 20 integration, 4 overlaps). "Verified" means the assistant checked the claim in the repository after the review.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | A1's advantage for the stated goal is nil: with the pair on F.Cu, In1 (GND) is already adjacent; A1 only helps other B.Cu signals, never named or measured; cheaper A0 + pair on F.Cu is missing (all three reviewers) | Draft 2 splits the question into Q1 (pair reference) and Q2 (In2 mostly GND); adds A5 (A0 + pair on F.Cu), A6, A7, A8; the **recommendation changes to A5 for Q1 and "do not decide Q2 now"** | Fixed (recommendation reversed) |
| 2 | Critical | "Pair on F.Cu" contradicts the generator: D- is tied on B.Cu and each line starts from the through-hole pad on B.Cu with a via (`pcb_usb_pair.py` 8-11, `pcb_rules.py` 446); 923 of 1040 points are from the hand-routed B.Cu pair, not the generator's pair | F4 states the generator's pair is about 56 of 59.7 mm per line on F.Cu with a 3.6 mm B.Cu hop (about 6 %); 4.2 labels the 923 as a hand-routed B.Cu pair; A6 covers the hop (verified in a stage board) | Fixed |
| 3 | High | No requirement drives the change; criterion 5 is two-layer only and the trial did not pass; RQ-06 text says full speed needs no length matching (verified `hw-quality-rules.md` line 80) | F6 and questions 1 and 2 added; criterion 5 no longer cited as a reason for four layers | Fixed; owner questions |
| 4 | High | `gnd_coverage.py` is vacuous with slash names; stronger than draft 1 said: stored board has only slash names (14 vs 0), the unit test uses unslashed names, the S4 report records "True (pass)"; the proposed fix must fail closed (verified) | F5; part B as its own independent item (regression test first, fail closed, re-run criterion 5, correct the S4 report); question 3 | Fixed |
| 5 | High | `pcb_layout_check.py` (hash-controlled) is affected: `_main_fill` takes the largest single +5V polygon on In2 for HW-018 (3); not in the plan's file or hash list; "text is cut" was wrong (verified lines 194-208 and the hash list) | F7, header and 4.4 list it; "main +5V copper" must be defined (union of connected zones) | Fixed |
| 6 | High | `plane_cuts` reads only the first +5V zone; the stored `removed_share` values are non-monotone (0.139/0.398/0.062/0.105); draft 1 called it a harmless change of meaning (verified `pcb_power_check.py` line 331) | F7; 4.2 does not use pieces or removed share; P6 asks for per-zone reporting and In2 GND islands | Fixed |
| 7 | High | The experiment board is incomplete: VBUS, `+3V3` to U2 and U10 and the four centre LEDs have no path; draft 1 reported only the centre LEDs; millivolts are lower bounds; the interior fed by A1 is the part least shown | 4.2 states all gaps and "lower bound"; P1 asks for a complete board and per-variant measurement | Fixed |
| 8 | High | The evidence is not reproducible from the repository; plan and journal disagree on the DRC (plan said all four boards; the journal says baseline and 3 mm only) | 4.2 corrects to two of four boards; P5 (script, board path with hashes, DRC and coverage outputs, image); the figures are labelled indicative | Fixed (the script and board are still not committed: P5) |
| 9 | High | Inner-copper ampacity: `ampacity.py` exists and gives 3.80 mm at 1.72 A, 10 K (1.80 mm at 1.0 A); the 3 mm bridge and 2.4 mm fingers are below it; draft 1 said no such analysis exists (verified by running it) | F3; 4.2 adds a width column; P2 drops those variants | Fixed |
| 10 | High | Hidden dependencies: `pcb_dsn.py` (`has_in2_5v_zone`, `hide_ring_plane_pads`), `pcb_stitch.py`, `pcb_rules.py` (`layers_allowed`, `plane_net_order`, `MULTI_VIA`, `INNER_ROUTER_NETS`), `pcb_fix.py`, the image script label, about a dozen tests; In2 must be closed to tracks as In1 is | 4.4 lists them as a dependency inventory; P4 asks for a decision per item | Fixed (inventory; decisions open) |
| 11 | High | Ordering circularity: the pours are built at generation but fingers depend on via positions that exist after routing and stitching; a +5V via that lands on GND copper is an unseen open | 4.4: "where the +5V zones are created is unresolved" with two options; a generator test is required | Open (stated) |
| 12 | Medium-High | Drop margins ignore temperature and tolerance; the factor-2 "overstates" caveat does not apply to the bridge and fingers; 12 mm leaves 47 of 50 mV on an assumed target; the budget is not derived from LED or regulator limits | F2 states the limits; 4.2 and P1 ask for a hot, thin-copper case and a distributed-load model; question 5 | Fixed (analysis open) |
| 13 | Medium-High | Thermal-relief spokes (0.3 mm) at the U7 vias are a per-via bottleneck on 15 micrometre copper for HW-018 (3) | P2 asks for a solid connection or a spoke calculation | Open (stated) |
| 14 | Medium-High | The bridge cuts the In2 GND disc in two halves; no island, piece or stitching check exists for In2 GND (`gnd_coverage` islands are B.Cu only) | P6; test plan adds components of In2 GND after the fill | Open (stated) |
| 15 | Medium | The section 6 test for GND vias was unsatisfiable (GND vias lie inside the band radii) and a pure function cannot check fill clearance | Section 6 rewritten: checked on the **filled** board in KiCad (connected +5V component, no +5V via in GND copper, allowed GND components) | Fixed |
| 16 | Medium | Band geometry ignores the notch at azimuth 90 (to about r = 27.4 mm), the 2-degree margin to the end cells with caps that slide, the edge at 29.25 mm; literals came from the experiment | 4.2 marks the radii as not design values; part C computes bands from `led_cells` and real via positions with a margin and clips them by the notch and the edge | Fixed |
| 17 | Medium | Stackup and fabricator inner-layer rules are unread but relied on; ADR-0028 step 2 has not happened (no generator writes the `(stackup ...)` block) | F1 and P3; alternative A8 (1 oz inner copper) added | Fixed (read still open) |
| 18 | Medium | Missed or wrongly dismissed alternatives; A3's "Con" cited evidence from a different layout (the S5 findings are from layouts with a +5V plane) | A5 to A8 added; A3 corrected | Fixed |
| 19 | Medium | Interaction with plan 22 S5 and plan 23 (both want hash changes and owner approvals) not stated | Section 7 sequencing: part B any time; part C after S5 has a board and plan 23 is decided | Fixed |
| 20 | Low-Medium | Pair-reference metric: a raw point count grows with bridge width and is a weak criterion; layer-change vias, track edges at zone boundaries and the USB mode are not stated | Question 2 (USB mode); 4.2 does not use the count as a criterion; part B asks for fail-closed behaviour; a list of zone-edge crossings is added to the test plan | Fixed in part |
| 21 | Low | Factual slips: "36 ring LEDs" (it is 32 arc LEDs plus 4 centre = 36 in all); assumption names clash with option names (A1); the pointer "measured positions are in the journal" is empty; DRC sentence; "text is cut"; ADR-0037 vs the unwritten ADR-0036 cited by plan 22 | Corrected: 32 + 4; assumptions renamed As1 to As5; pointer removed; DRC corrected; HW-018 text read; the ADR number is left to the owner with the reason | Fixed |
| 22 | Low | Process: no `regulatory-check` run; no test cases named for new analyses; HW-018 is an Approved requirement (amendment block needed); GND-return drop not analysed | 5 lists the regulatory check, the HW-018 amendment block and the GND-return case (P6); test cases are written when part C is approved | Fixed in part |

Reviewer suggestions not followed as written: (a) run the registered DFM minimum-width rule now (no such rule exists in the repository; P3 asks for the fabricator's rules); (b) commit the experiment board in the repository (it is a work-folder
artefact; P5 asks for a documented path with hashes, which is the smaller step).

## Implementation readiness
**NO-GO** (fresh reviewer, draft 2). Reasons and answers:
1. The plan is not approved and no Approved requirement drives it (CLAUDE.md rule 1): expected, nothing may be built before the owner decides; not a defect of the text.
2. Five owner questions are open (section 7): expected, they are the purpose of the document.
3. Part C is a sketch (no signatures for `pcb_planes.py`, band values are experiment literals, prerequisites P1 to P6 open, the zone-creation stage unresolved): intended; draft 2 says part C is not recommended now and lists what must close first.
4. Hash changes (`gnd_coverage.py`, `pcb_power_check.py`, `pcb_layout_check.py`) need the owner's approval and a journal decision row: stated in the plan.
5. This readiness entry was missing when the reviewer looked: written here.
6. The records the plan names (ADR, HW-018 amendment block, regulatory check, part C test cases) do not exist yet: they are listed as steps after approval.
The reviewer verified (file and line): the `gnd_coverage.py` net-name defect and its unit test, the "True (pass)" line of the two-layer trial report, the existence of `ampacity.py`, the results file, the data folder, the journal entry and the criteria file, and that no ADR-0036 or ADR-0037 exists. It did not re-verify F7, `pcb_dsn.py` and `pcb_stitch.py`, which the integration reviewer had cited.
**Part B alone is implementable as written** once the owner approves it (a failing regression test with the slash names, a test that no pair track found fails, the `gnd_coverage.py` fix, a re-run of criterion 5, corrections to `two-layer-trial.md`, a CHANGELOG entry, a new hash entry); the pcbnew-dependent test needs the KiCad container. A second readiness check was not run on part B alone.

## After the review
On 2026-12-11 the owner asked for official references; sections F8 to F10 and 4.6 and P3 of the plan were added (Espressif guidelines, JLCPCB pages, USB sources). No finding of this record changes and the recommendation is unchanged; the added text was not reviewed by a goldfish.

## Outcome
Approved with actions: the proposal text is revised (draft 2) and its recommendation reversed. The decisions (A5, part B, wait on part C) are the owner's and have not been taken.
