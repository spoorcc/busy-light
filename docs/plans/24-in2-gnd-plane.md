# 24 -- A GND reference for the USB pair, and In2 as a GND plane with +5V only where it is needed (design doc)

- **Status:** Draft 2 (for the owner; nothing here is approved; no generator, check, hash, requirement or ADR has changed). Draft 1 was reviewed by four
  stateless reviewers (record RV-034). Draft 2 **changes the recommendation**: the review showed that the owner's question has two parts and that
  the cheaper part answers the stated goal.
- **Date:** 2026-12-11 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** hw
- **Requirements addressed:** none drives this change (see 2, F6 and question 1). Related: HW-018 (item 3, the +5V vias from U7 pad 6), HW-019 (quality
  gate), HW-008, HW-009, HW-017, HW-020; none is amended by this draft
- **Would amend, if part C of section 4 is approved:** ADR-0028 (stackup and layer use as built), `hw/kicad/gen/pcb_full.py`, `pcb_rules.py`,
  `pcb_dsn.py`, `pcb_stitch.py`, `pcb_fix.py`, and the three hash-controlled files `pcb_power_check.py`, `pcb_layout_check.py`, `gnd_coverage.py`
  (`scripts/hwq/approved-hashes.json`); `docs/requirements/hw.md` (HW-018). Part B (a check fix) would amend `gnd_coverage.py` and its test only.
- **Context:** plan 22 step S5; journal `docs/journal/2026-12-11-in2-gnd-plane-experiment.md`; plans 22 and 23 (sequencing, section 7)
- **EGM review record:** RV-034 (comprehension, three antagonistic reviews, resolutions; readiness check recorded there)

## 1. Problem definition

The four-layer board has In1 = solid GND and In2 = a full-board +5V plane (ADR-0028, as built; `pcb_full.py`, the `pours` block). The owner asked
(2026-12-11): "Wouldn't it be better to make the 5V plane big planes GND where possible, route only the 5V where necessary and make the rest GND?"
The owner added that they "don't know enough to judge", so this document says plainly what is measured, what is not, and what each choice costs.

The question has **two parts that were mixed in Draft 1**:
- **Q1 -- does the USB pair have a GND reference?** The nearest planes are In1 (GND) for F.Cu and In2 (+5V) for B.Cu. A pair on F.Cu already has GND.
- **Q2 -- is In2 better as mostly GND?** It would give every B.Cu signal a GND neighbour, and it costs +5V distribution copper.

Out of scope: plan 23 (RQ-01 and RQ-05), the routing method of S5, ESD parts, the antenna strip, the stored board.

## 2. Constraints, facts and assumptions

Facts (checked in the repository; file and line are given where the review needed them):
- F1. ADR-0028 (Accepted 2026-12-05): "In1 solid GND, In2 `+5V` plane plus tracks, B.Cu without pour". The stackup `JLC04161H-7628` (F.Cu 0.035, prepreg 0.2104,
  In1 0.0152, core 1.065, In2 0.0152, prepreg 0.2104, B.Cu 0.035 mm) is a recommendation in `docs/verification/reports/p1-rev8-implementation.md` line 32; no generator
  writes a `(stackup ...)` block, so ADR-0028 step 2 has not happened and the 15.2 micrometre inner copper is not confirmed with the fabricator.
- F2. `pcb_power_check.py` rasterises copper at 0.1 mm with 0.5 mOhm/square outer and 1.13 mOhm/square inner. Cases: `+5V` U7 pad 6 to U8 pad 1 at 1.0 A; ring cases from
  U7 pad 6 to the VDD pad of the end and centre LEDs at 1.72 A each ("point-to-point screening bound; overstates the drop of a distributed load by about a factor of 2" --
  true for a distributed load, **not** for a bridge or finger that carries the whole downstream current). The 50 mV target is "the analyst's assumption, not a requirement".
  The tool does not cover temperature or copper thickness tolerance.
- F3. `hw/sim/scripts/ampacity.py` (IPC-2221, inner k = 0.024, 15.2 micrometre copper) gives a minimum width of **3.80 mm at 1.72 A and 10 K rise, 1.80 mm at 1.0 A**.
- F4. The generator's own USB pair (`pcb_usb_pair.py`, `pcb_rules.USB_TIE_LAYER`) ties D+ on F.Cu and D- on B.Cu and starts each line from the through-hole J1 pad on
  B.Cu with a via beside the part; the rest (about 56 of 59.7 mm per line, measured on a stage board of the S5 work folder, not committed) is on F.Cu. About 6 % of its
  length is on B.Cu, next to In2. RQ-06 asks for the same via count and the same layer set for both lines.
- F5. `gnd_coverage.py` line 26 has `PAIR_NETS = ("USB_DP", "USB_DN")`; the generated and the stored board have `/USB_DP` and `/USB_DN` (stored board: 14 matches of
  `"/USB_DP"`, 0 of `"USB_DP"`); `test_gnd_coverage.py` uses the names without the slash. The check therefore finds no pair track on a real board and returns
  `usb_pair_over_gnd True`. The two-layer trial report criterion 5 records that result as "True (pass)" (`two-layer-trial.md` line 51): **it proves nothing**. This is an independent
  defect, whatever is decided about the planes.
- F6. No Approved requirement asks for a GND reference of the pair on four layers. Criterion 5 of `plan-22-two-layer-criteria.md` is written for the two-layer trial, which did not pass; four layers stay.
  `docs/standards/design-hw.md` line 29 says "Solid return paths". RQ-06's text says "USB full speed does not need length matching by the USB ..." (`hw-quality-rules.md` line 80). That the
  ESP32-C3 USB is full speed only is the assistant's belief and **not read in the repository** (see question 2).
- F7. `pcb_layout_check.py` (hash-controlled) counts the U7 pad 6 vias on the **largest single filled +5V polygon on In2** (`_main_fill`, lines 194-208) for HW-018 (3);
  `pcb_power_check.plane_cuts` reads only the **first** +5V zone it finds on In2 (`next(...)`, line 331), which is why its numbers for a split plane are not meaningful
  (the stored `removed_share` of the four variants, 0.139 / 0.398 / 0.062 / 0.105, is not monotone).

Assumptions (labelled As1 to As5 so that they do not clash with the option names):
- As1. The measurements in 4.2 are from **one** board and placement, the hand-routed experiment board of 2026-12-11, which is in the assistant's work folder and **not committed**. The board is not
  complete (see 4.2), so the millivolts are a lower bound.
- As2. The currents and the 50 mV target of the power check are assumptions of the analyst.
- As3. The +5V copper must reach 32 arc LEDs and their caps, 4 centre LEDs (radius 6.4 mm, inside the ring), U7 pad 6 (source), U8 pad 1, the spares C4 and C32, one test point.
- As4. No field solver, fabricator inner-layer rule, thermal or EMC analysis was done.
- As5. The USB pair is routed by the generator or by a hand method; this draft takes no position on the method.

## 3. Alternatives considered

| # | Option | Pro | Con |
|---|--------|-----|-----|
| A0 | Do nothing | Works; one via per ring cell; lowest +5V drop (12.7 mV on the 1 A case, about 22 mV at the ring ends) | About 6 % of the generator's pair (the J1 hop) is next to +5V |
| **A5** | **A0, and make sure the pair is on F.Cu except for the short J1 hop** (what the generator already does; a hand-routed pair on B.Cu is the exception) | No stack-up change, no new zones, no hash change for planes; In1 GND is adjacent to the long run; the hop stays short | Needs the pair check of F5 fixed first, so that "over GND" can be proven; the J1 hop (3.6 mm per line) stays next to +5V unless A6 |
| A6 | A5 plus a small GND patch on In2 under the B.Cu hop near J1 | Covers the only B.Cu part of the generator's pair | One extra In2 shape; not measured; not needed if the owner accepts the hop |
| A1 | In2 = GND; +5V as two bands under the arcs, a bridge between the bands and fingers to the other loads; pair on F.Cu | GND next to every B.Cu signal (the benefit is for B.Cu signals in general, not for the pair); bridge can be wide when the pair is on F.Cu | Needs the long list in 4.4; drop 2 to 4 times today's; bridge and fingers must be at least 3.8 mm wide at 1.72 A; zone shapes depend on via positions that exist after routing; centre LEDs not shown |
| A2 | A1 with the pair on B.Cu and a narrow bridge | Pair as in the hand-routed experiment | Measured: 3 mm bridge fails both the 50 mV assumption (78 mV at ring ends) and the 3.8 mm ampacity width; wider bridge costs return path |
| A3 | In2 = full GND; +5V as an outer-layer rail around the ring | Simplest planes | Not measured. The earlier S5 findings (RQ-01 narrowing, RQ-03 corners) are from layouts with a +5V **plane** (A0), not from a rail; the closest evidence is the two-layer trial. Do not use them against A3 |
| A7 | B.Cu GND pour with stitching (coplanar reference for B.Cu) | Reference for every B.Cu signal without touching In2 | Not measured; ADR-0028 chose "B.Cu without pour" (alternative A) and this would revisit it; two-layer trial island count was 3 |
| A8 | Order 1 oz inner copper | Halves the inner sheet resistance, so the same split gives about half the drop | Not checked whether the fabricator offers it and at what cost |

## 4. Technical plan

### 4.1 Recommendation for the owner
- **Q1 (pair reference): A5.** Keep the pair on F.Cu, and fix the check first (part B). This answers the owner's stated goal at the lowest cost. It does not change the stack-up.
- **Q2 (In2 mostly GND): do not decide now.** The measurements show it is feasible, with a bridge problem, but six prerequisites are open (P1 to P6 below). Part C records what A1 would involve so that the owner can decide later.
- **Part B (independent of A or C):** fix `gnd_coverage.py` so that it finds the pair nets with and without the slash **and fails when it finds no pair track**; regression test first with the slash names; re-run criterion 5 on the trial board and correct the statement in the S4 report. This needs the owner's approval of a hash change.

### 4.2 Evidence for A1 and A2 (indicative, work-folder, as of 2026-12-11)
Source: `docs/verification/reports/plan-24-in2-split-results.json`, raw power-check files in `plan-24-data/`. The bands are azimuth 22.5 to 157.5 and 202.5 to 337.5 degrees, radius 21.6 to 28.5 mm
(literals from the experiment, **not design values**: the board has a notch at azimuth 90 and its edge is at 29.25 mm); a bridge strip at x = 40 mm; fingers from the other +5V vias.

| In2 variant | +5V drop, U7 pad 6 to U8 pad 1, 1.0 A | Ring-end cases D1 / D16 / D17 / D32 (1.72 A each) | Pair points not over GND (hand-routed B.Cu pair, of 1040) | 3.8 mm width at 1.72 A |
|---|---|---|---|---|
| Today: full +5V plane | 12.7 mV | 20.8 / 22.4 / 22.1 / 21.3 mV | 923 | n/a |
| Bridge 3 mm, fingers 2.4 mm | 46.7 mV | 31.3 / 48.7 / 78.3 / 78.4 mV | 109 | **below** |
| Bridge 8 mm, fingers 4 mm | 32.5 mV | 27.1 / 43.8 / 54.5 / 54.8 mV | 337 | fingers about 5 % above |
| Bridge 12 mm, fingers 6 mm | 27.9 mV | 24.4 / 40.1 / 47.1 / 47.3 mV | 435 | above |

What the numbers do and do not say:
- The KiCad DRC was run on the **baseline and the 3 mm variant only** (same violations, the same 26 unconnected items); the 8 mm and 12 mm boards were not run through DRC.
- The experiment board is **incomplete**: on all variants, today's included, the four centre-LED cases (`+5V:D33` to `D36`), VBUS and `+3V3` to U2 and U10 have no path (infinite drop). Centre-LED current is in no figure,
  although the bridge would carry it. All millivolts are lower bounds.
- "Pair points not over GND" was measured with the net names `/USB_DP` and `/USB_DN` (see F5) on a **hand-routed B.Cu pair**. The generator's own pair is mostly on F.Cu (F4), so 923 does not describe it.
- 12 mm leaves 47 of 50 mV on an assumed target, without temperature (copper at about 70 degrees C is about 20 % higher in resistance, an estimate) or tolerance. No sensitivity to the 0.1 mm raster was run.

### 4.3 Reading the numbers
The split plane removes most of the "pair over +5V" problem for a pair on B.Cu (923 to 109 points with a narrow bridge), but the narrow bridge costs voltage drop and fails the ampacity width, and a wide bridge costs return path
where it crosses a B.Cu pair. If the pair is on F.Cu (A5) the question for In2 is only about **other** B.Cu signals, which the draft has not named or measured.

### 4.4 What part C (A1) would touch -- hidden dependencies found by the review (a list, not a design)
Generator and tools that assume "In2 = +5V plane": `pcb_full.py` (pours, antenna rule area on In1/In2); `pcb_dsn.py` (`has_in2_5v_zone`, `hide_ring_plane_pads`: the ring +5V pads are hidden from the router because
"they reach +5V through the plane"; any +5V via outside a +5V zone would be an unseen open); `pcb_stitch.py` (stitches +5V pads to "the pour"); `pcb_rules.py` (`layers_allowed`, `NOT_IN1_LAYERS`,
`plane_net_order`, `PLANE_NET_ORDER`, `INNER_ROUTER_NETS`, `MULTI_VIA` for U7 pad 6); `pcb_fix.py` (`INNER_COST`); `pcb_layout_check.py` (hash-controlled; HW-018 (3) "largest polygon"); `pcb_power_check.py` and
`gnd_coverage.py` (hash-controlled); `render_board_readme_images.sh` (label "In2.Cu (+5V plane)"); docstrings in `pcb_ring.py`; the tests of all of these (`test_pcb_rules`, `test_pcb_ring`, `test_pcb_dsn`,
`test_pcb_layout_check`, `test_pcb_power_check`, `test_pcb_fix`, `test_run_pcb_script`, `scripts/tests/test_hwq_*`). The pours are built at generation, before placement and routing, but fingers depend on via positions
that exist only after routing: **where the +5V zones are created is unresolved** (options: from placement only, with the stitcher made band-aware; or a post-route step that survives `pcb_replay`, `run_repass` and the picker).
In2 would also have to be closed to routed tracks, as In1 is, or the new GND plane is cut.

### 4.5 Prerequisites for part C (P1 to P6)
- P1. A complete experiment board (every power case has a path, the four centre LEDs, VBUS and `+3V3` included), re-measured for each variant; a distributed-load model for bridge and fingers; a hot, thin-copper case.
- P2. Minimum widths of bridge and fingers from `ampacity.py` (3.8 mm at 1.72 A, 10 K); the 3 mm and 2.4 mm variants are dropped as candidates. Thermal-relief spokes (0.3 mm) at the U7 vias: solid connection or a spoke calculation.
- P3. The stackup and the fabricator's inner-layer rules read and confirmed (ADR-0028 step 2; inner copper weight and the option A8).
- P4. The dependency list of 4.4 turned into a decision for each item (router, stitcher, layers, hash files).
- P5. The evidence reproducible from the repository: the experiment script and a documented board path with hashes, DRC and `gnd_coverage` outputs for every variant, and a rendered image of the In2 zones.
- P6. The In2 GND plane itself analysed: components and islands after the fill (the bridge cuts the GND disc in two halves; the antenna strip and the J1 gap are the ties), stitching vias between In1 and In2, and a GND-return drop case beside the +5V cases.

## 5. Detailed implementation plan

**Part B (only if the owner approves; small):**
- `hw/kicad/tests/test_gnd_coverage.py`: a failing regression test with `/USB_DP`, `/USB_DN`, and a test that "no pair track found" fails; then `hw/kicad/gen/gnd_coverage.py` (names with and without the slash; fail closed);
  `scripts/hwq/approved-hashes.json` with a journal decision row (D-row) after the owner's approval; re-run criterion 5 on the stored two-layer trial board and correct `docs/verification/reports/two-layer-trial.md`;
  `CHANGELOG.md`.

**Part C (A1; **not started and not recommended now**; the order below is a sketch):** S0 owner decision; S1 P1 to P6 closed; S2 `hw/kicad/gen/pcb_planes.py` (pure geometry: bands from `led_cells` arcs and the real via positions plus a margin, clipped by the
notch and the board edge; bridge; fingers with the width of P2) with `hw/kicad/tests/test_pcb_planes.py`; S3 generator and tool changes of 4.4 with their tests; S4 power check, layout check and `gnd_coverage` diffs for the owner with hashes;
S5 ADR (the next free number is 0036, which plan 22 and its criteria file cite as "not written": the owner chooses the number) and HW-018 wording as an amendment block for the owner; `CHANGELOG.md`; a `regulatory-check` run
(a plane change near a radio module and a pulsed LED ring; no market-access consequence is claimed in this draft).

## 6. Test and verification plan

Part B: the two tests above; `scripts` and `hw/kicad/tests` suites; the S4 trial board re-measured and the result recorded.

Part C (if ever): for `pcb_planes.py` (pure functions, pytest): polygons simple and inside the board outline; clear of the antenna strip and the notch; every ring-cell +5V via position inside a +5V polygon and every GND via position on In1 only
(a GND via inside a band makes a clearance hole in the +5V copper: that is checked on the **filled** board in KiCad: after `ZONE_FILLER`, one connected +5V component contains every +5V via, no +5V via lies in GND copper, the GND polygons of In2
form the allowed number of components); deterministic output. On the board: strict DRC compared with the baseline by rule, net and position (the waiver file `known-open-violations.json` is not changed); `pcb_power_check.py` cases for all rails
with the hot/thin case of P1; `pcb_layout_check.py` HW-018 (3) with a stated definition of "main +5V copper" (the union of connected +5V zones); `gnd_coverage.py` after part B; ERC unchanged; an inner-layer current-density analysis in `hw/sim/` (input 1.72 A, 10 K, pass value =
the width of F3; the narrowest section reported) and a list (with acceptance rule) of every place where a signal crosses the edge of a +5V zone on its neighbouring layer.

Not run in this draft: field solver, fabricator zone rules, thermal simulation, EMC, a distributed-load model.

## 7. Risks, sequencing and open questions

Risks:
- R1. The measured drops are a lower bound and sit near an assumed target; the current ring figure is a screening bound.
- R2. One board, one placement (As1); the centre LEDs, VBUS and `+3V3` are not covered.
- R3. Zone fill on an inner layer with two nets may leave slivers or islands that DRC does not flag but CAM might (P3, P6).
- R4. Part B changes the verdict of existing evidence (criterion 5 of the S4 trial, the criteria file's reasoning): that is a consequence to accept, not a reason to leave the check vacuous.
- R5. Part C touches three hash-controlled files and about a dozen generator files; plans 22 (S5) and 23 also want hash changes and owner decisions.

Sequencing: the S5 batches so far ran with the +5V plane. Part B can happen at any time. Part C should wait until S5 has a board and plan 23 is decided, otherwise two plan families change the same hash-controlled tools; if the owner decides otherwise, S5 batches on the old
planes become reference data only.

Open questions for the owner:
1. Is a GND reference for the USB pair a **requirement** (and which one), or a design preference? Nothing Approved asks for it on four layers (F6).
2. Which USB mode does the product use? The assistant believes full speed only (ESP32-C3 datasheet not read); at full speed the signal-integrity gain of the whole topic is small and the argument is return-path hygiene and EMC.
3. May the assistant fix `gnd_coverage.py` (part B) and re-run criterion 5, accepting that the earlier "pass" was vacuous?
4. Q1: A5 (recommended), A6, or something else? Q2: wait (recommended), or start part C with P1 to P6 first?
5. Is 50 mV at the ring ends an acceptable limit, or what drop is acceptable? (Needed before any A1 number means anything.)

## 8. Rollout / rollback and traceability

Nothing changes by this draft. Part B, if approved: one test and one tool file, one hash entry (rollback: git revert). Part C, if approved and ever built: ADR (number chosen by the owner), HW-018 amendment, the three hash entries and the files of 4.4
(rollback: restore the `pours` block and the listed files from git, ADR set to Superseded); the stored board is untouched until S5 stores a new one.
