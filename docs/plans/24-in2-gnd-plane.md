# 24 -- In2 as a GND plane with +5V only where it is needed, and the layer of the USB pair (design doc)

- **Status:** Draft 1 (for the owner; nothing here is approved; no generator, check, hash, requirement or ADR has changed)
- **Date:** 2026-12-11 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** hw
- **Requirements addressed:** HW-018 (item 3, "+5V vias from U7 pad 6 onto the main +5V copper"), HW-019 (quality gate); related: HW-008, HW-009,
  HW-017 (VBUS path), HW-020 (ring current bracket); none of them is amended by this draft
- **Would amend, if approved:** ADR-0028 (stackup and layer use as built: "In1 solid GND, In2 `+5V` plane plus tracks"), `hw/kicad/gen/pcb_full.py`
  (the pours), `hw/kicad/gen/pcb_power_check.py` and `hw/kicad/gen/gnd_coverage.py` (both listed in `scripts/hwq/approved-hashes.json`),
  `docs/requirements/hw.md` (HW-018 wording), `scripts/hwq/approved-hashes.json`
- **Context:** plan 22 step S5 (final route); journal `docs/journal/2026-12-11-in2-gnd-plane-experiment.md` (the measurements)
- **EGM review record:** RV-034 (to be written by the review)

## 1. Problem definition

The four-layer board has In1 = solid GND and In2 = a full-board +5V plane (ADR-0028, as built; `pcb_full.py`, `pours`). The owner asked
(2026-12-11): "Wouldn't it be better to make the 5V plane big planes GND where possible, route only the 5V where necessary and make the rest GND?"

Why it matters now:
- B.Cu is the layer next to In2. Anything routed on B.Cu (in the hand-routed experiment: the USB pair, +3V3 runs, layer hops) has +5V
  copper as its nearest plane, not GND.
- The project's own return-path check wants every point of the USB pair over GND on an adjacent layer (`gnd_coverage.py`, `usb_pair_over_gnd`;
  required by `docs/verification/plan-22-two-layer-criteria.md` criterion 5 for the two-layer trial).
- The +5V plane exists mainly so that each LED cell can put a via on it (`pcb_ring.py`, `docs/plans/08`, plan 22 S3 item 8).

This document asks: **should In2 become a GND plane with +5V copper only where it is needed, and on which layer should the USB pair run?**
It does **not** ask to change any routing rule (RQ-*), the stored board, the fabricator, or the hand-routing method.

Out of scope: plan 23 (RQ-01 and RQ-05), the routing method used for S5, the generator's USB pair step, ESD parts, the antenna strip.

## 2. Constraints and assumptions

Facts (from the repository):
- F1. ADR-0028 (Accepted 2026-12-05): "In1 solid GND, In2 `+5V` plane plus tracks, B.Cu without pour". The stackup identifier `JLC04161H-7628` is a
  recommendation of `docs/verification/reports/p1-rev8-implementation.md`: F.Cu 0.035, prepreg 0.2104, In1 0.0152, core 1.065, In2 0.0152,
  prepreg 0.2104, B.Cu 0.035 mm. Whether it is written into the board file is not checked here.
- F2. `pcb_power_check.py` rasterises copper at 0.1 mm with 0.5 mOhm/square outer and **1.13 mOhm/square inner** (15.2 micrometre copper).
  Its cases: `+5V` U7 pad 6 to U8 pad 1 at **1.0 A**; ring cases from U7 pad 6 to the VDD pad of the end LEDs and the centre LEDs at
  **1.72 A each** ("point-to-point screening bound; overstates the drop of a distributed load by about a factor of 2"). The 50 mV
  target is "the analyst's assumption, not a requirement".
- F3. `gnd_coverage.py` looks for the pair nets as `USB_DP` and `USB_DN`. On the generated board they are `/USB_DP` and `/USB_DN`.
  With the names as written it finds no pair track and returns `usb_pair_over_gnd True` (checked 2026-12-11 on a hand-routed board:
  0 pair tracks found). **The check is vacuous on such boards** (this is a finding, not a decision).
- F4. The antenna strip is a rule area on all four copper layers (no copper); the left gap of the ring (azimuth 155.5 to 204.5 degrees)
  is the U9 module, the right gap (-24.5 to +24.5 degrees) is J1.
- F5. HW-018 acceptance criterion 3: the copper check `vias` counts at least [2] +5V vias from U7 pad 6 onto "the main" +5V copper
  (the text is cut in the tool output; the meaning depends on what "the main +5V plane" is).

Assumptions (A) -- each is labelled so that reviewers can challenge it:
- A1. The measurements in section 4 are on **one** board: the hand-routed experiment board of 2026-12-11 (functional placement, hand-routed
  ring, nets and a coupled USB pair on B.Cu). It lives in the assistant's work folder and is **not committed**. The conclusion
  "direction is feasible, with a bridge problem" should survive other placements; the exact millivolts will not.
- A2. The power check's currents and its 50 mV target are assumptions; this draft does not claim they are requirements.
- A3. The +5V copper must reach: the 36 ring LEDs and their caps (via on a plane today), the 4 centre LEDs (inside the ring), U7 pin 6 (the
  source), U8 pin 1 (3V3 regulator input), the two do-not-fit spares C4 and C32, one test point.
- A4. No field solver was run. No fabricator rule for inner-layer zones (sliver, thermal relief, minimum zone width) was read.
- A5. The USB pair is routed on F.Cu or B.Cu by the generator or by a hand method; this draft takes no position on which method.

## 3. Alternatives considered

| # | Option | Pro | Con |
|---|--------|-----|-----|
| A0 | Do nothing: In2 = full +5V plane (today) | Works; ring cells are one via each; lowest +5V drop (12.7 mV on the 1 A case, 22 mV at the ring ends) | B.Cu has +5V as nearest plane; a B.Cu pair has no GND reference (923 of 1040 pair points not over GND) |
| A1 | In2 = GND. +5V as two bands under the arcs of LEDs, a bridge between the bands and fingers to the other loads. **USB pair on F.Cu** (In1 GND is adjacent) | GND reference under B.Cu signals; the pair does not cross the bridge; the bridge can be wide (12 mm: 28 mV, 47 mV at ring ends) | F.Cu is crowded near J1 and the U1 group; a pair router for F.Cu is not built; In2 zone shapes are a new generator function |
| A2 | As A1 but the pair stays on B.Cu with a narrow bridge | Pair stays as in the experiment | 3 mm bridge: 46.7 mV total, 78 mV ring ends (over the 50 mV assumption); a wider bridge costs return path (8 mm: 337 points, 12 mm: 435 points not over GND) |
| A3 | In2 = full GND; +5V as an outer-layer rail around the ring | Simplest planes | This is the layout that gave the RQ-01 narrowing and RQ-03 corners in S5 (journal `2026-12-09-plan-22-s5-final-route.md`); not measured in this draft |
| A4 | A1 without the bridge; the lower band fed by a wide outer-layer track from U7 | Nothing crosses the pair on In2 | A 1.7 A outer track around J1 or through the board; not measured; HW-017/RQ rules apply to it |

The measured numbers are in section 4. A3 and A4 are listed for completeness and were not built.

## 4. Technical plan (what A1 would be, and the evidence)

### 4.1 Geometry used in the experiment (not a design value yet)
- Band A: azimuth 22.5 to 157.5 degrees; band B: 202.5 to 337.5 degrees; radius 21.6 to 28.5 mm around the board centre (40, 40). The ring cell
  vias of the hand-routed experiment board lie at about radius 22.9 mm (capacitor side) to 27.6 mm (LED side); the measured positions are in the journal entry of this plan. Both bands are zones of net +5V on In2 with a higher priority than the In2
  GND zone, which covers the board outline.
- Bridge: a strip at x = 40 mm from the inner edge of band A to the inner edge of band B (43 mm long).
- Fingers: strips from each remaining +5V via (U7 pad 6 side, U8 side, one test point side) to the nearest +5V copper, 2.4 to 6 mm wide.

### 4.2 Measured results (same board, same placement; `docs/verification/reports/plan-24-in2-split-results.json`, raw files in `plan-24-data/`)

| In2 variant | +5V drop, U7 pin 6 to U8 pin 1, 1.0 A | Ring-end cases D1 / D16 / D17 / D32 (1.72 A each) | Pair points not over GND (of 1040) |
|---|---|---|---|
| Today: full +5V plane | 12.7 mV | 20.8 / 22.4 / 22.1 / 21.3 mV | 923 |
| GND In2, bridge 3 mm, fingers 2.4 mm | 46.7 mV | 31.3 / 48.7 / 78.3 / 78.4 mV | 109 |
| GND In2, bridge 8 mm, fingers 4 mm | 32.5 mV | 27.1 / 43.8 / 54.5 / 54.8 mV | 337 |
| GND In2, bridge 12 mm, fingers 6 mm | 27.9 mV | 24.4 / 40.1 / 47.1 / 47.3 mV | 435 |

Other results: the KiCad DRC (`hw/kicad/gen/run_in_kicad.sh` rule file, all severities) gives the same violations and the same 26 unconnected items on
all four boards; the four centre-LED cases (`+5V:D33` to `D36`) have no path (infinite drop) on all four, today's included (a defect of the
experiment board, not of the variant). "Pair points not over GND" was measured by calling `gnd_coverage.coverage` with the net names
`/USB_DP`, `/USB_DN` (see F3).

### 4.3 Reading the numbers
- The split plane removes most of the "pair over +5V" problem: 923 to 109 points with a 3 mm bridge. The remaining points are where the B.Cu pair
  crosses the bridge strip; the wider the bridge, the more points.
- The voltage drop rises because the bridge and fingers are long, narrow strips of 15 micrometre copper (1.13 mOhm/square). Widening them lowers the
  drop and raises the number of pair points over +5V when the pair is on B.Cu. With the pair on F.Cu (A1) the pair never meets In2 as its
  nearest plane, so the bridge can be wide.

### 4.4 What A1 changes in the rest of the design
- HW-018 item 3 (vias from U7 pad 6): "main +5V copper" must be defined for a split plane (which zone counts).
- `pcb_power_check.py` reports `plane_cuts` for In2 as one +5V fill (pieces, removed share). With several +5V zones the piece count changes by design;
  the report and any limit on it need a new meaning (owner approval: hash-controlled file).
- `gnd_coverage.py` needs the net-name fix (F3) to be a real check (owner approval: hash-controlled file).
- ADR-0028 says "In2 `+5V` plane plus tracks": amend.
- Ring cells keep one +5V via and one GND via each (no change to `pcb_ring.py`); the +5V via must land inside a +5V zone: a generator test.

## 5. Detailed implementation plan (only if the owner approves A1; nothing below is started)

Files to create or change:
- `hw/kicad/gen/pcb_planes.py` (new, pure geometry, no pcbnew): `bands(profile) -> list[Polygon]`, `bridge(profile) -> Polygon`,
  `fingers(vias_mm, covered) -> list[Polygon]`, with the radii taken from `mech_outline` (not literals), band azimuths from `led_cells` (arcs) and the
  antenna strip cut out.
- `hw/kicad/gen/pcb_full.py`: the `pours` block builds, for four layers, an In2 zone of net GND (priority 1) and the +5V zones of `pcb_planes` (higher
  priority); two layers unchanged.
- `hw/kicad/gen/pcb_rules.py`: the constants (band radii margins, bridge x and width, finger width) with their basis.
- `hw/kicad/tests/test_pcb_planes.py` (new) and additions to `test_pcb_board.py` (see section 6).
- `hw/kicad/gen/pcb_power_check.py`: In2 report keyed by zone; `hw/kicad/gen/gnd_coverage.py`: pair names with and without the leading `/`
  (both files only after the owner approves the diff and the new hashes, with a journal decision row).
- `docs/decisions/ADR-0037-in2-gnd-plane.md` (amends ADR-0028), `docs/requirements/hw.md` (HW-018 wording), `CHANGELOG.md`, journal entry.
- The USB pair on F.Cu is a **separate** change (a pair router for F.Cu); this plan only requires that the pair is not on B.Cu where it would cross a bridge.

Order of work: S0 owner decision on direction (section 7); S1 geometry module and its tests; S2 generator pours and board test; S3 power check and
`gnd_coverage` diffs for the owner; S4 ADR and requirement text; S5 rerun the route with the new pours and report the numbers.

## 6. Test and verification plan

For `pcb_planes.py` (pure functions, pytest, no KiCad): every polygon is simple and inside the board outline; no polygon overlaps the antenna strip; the bands
contain every ring-cell +5V via position of `led_cells`; no band covers a GND via position of the ring cells' **inner** side that must stay on GND (they connect
to In1 anyway: check there is no short, i.e. different-net vias keep the clearance to the zone edge by the fill); fingers connect every given via to a +5V zone
(connectivity of the polygon union, tested as a graph); the result is deterministic (same inputs, same output).

For the board (existing runners): strict DRC of `hw/kicad/gen` run with the plane variant gives no violation that the current board does not have;
`pcb_power_check.py` cases (`+5V`, ring cases, `+3V3`, VBUS) are reported for the new board and compared to today's figures in a table in the review record;
`gnd_coverage.py` with the name fix reports 0 pair points not over GND for a pair on F.Cu and the real number for a pair on B.Cu; HW-018 item 3 is rerun;
ERC unchanged.

Analyses to add (none exists today): an inner-layer current-density check of the narrowest finger (IPC-2221 inner: k = 0.024) at the ring current; a statement of
the return-path situation at every place where a signal crosses the edge of a +5V zone on the layer next to it (list, not simulation).

Not run in this draft: field-solver impedance, fabricator zone rules, thermal simulation, EMC measurement.

## 7. Risks and open questions

Risks:
- R1. The 50 mV figure is an assumption; with a narrow bridge two ring-end cases exceed it (78 mV). If the owner accepts a larger drop, A2 is cheaper than A1.
- R2. The numbers come from one board and one placement (A1). A different placement changes the finger lengths.
- R3. The centre-LED power cases have no path on the experiment board (all variants); the experiment does not show the drop there.
- R4. Zone fill on an inner layer with two nets may leave slivers or islands that DRC does not flag but the fabricator's CAM might (A4).
- R5. Changing hash-controlled files (F3) needs owner approval and a journal row; the net-name fix may change the verdict of the two-layer criteria
  evidence that already exists (they used the vacuous check).
- R6. The pair on F.Cu has not been built or measured; its route near J1 and the U1 group may cost corners or detours.
- R7. Fingers and bridges carry up to 1.72 A in 15 micrometre inner copper; no thermal analysis exists (section 6 adds a screening only).

Open questions for the owner:
1. Direction: A0, A1, A2, A3 or A4? (Recommendation: A1.)
2. Is 50 mV a requirement for the ring or only an analyst's screening? Which drop at the ring ends is acceptable?
3. May the assistant fix the net-name lookup in `gnd_coverage.py` (hash-controlled) and re-hash it?
4. Should the USB pair move to F.Cu in the final route (A1), or stay on B.Cu (A2)?

## 8. Rollout / rollback and traceability

Nothing is rolled out by this draft. If approved and implemented: IDs created or changed are ADR-0037 (new), HW-018 (wording), the two hash entries. Rollback: restore
the `pours` block of `pcb_full.py` and the two files from git; ADR-0037 set to Superseded. The stored board is untouched until plan 22 S5 stores a new one.
