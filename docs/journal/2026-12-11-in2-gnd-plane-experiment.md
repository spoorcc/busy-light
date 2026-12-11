# 2026-12-11 Experiment: In2 as a GND plane with +5V bands (owner question; plan 24)

Owner question (chat, 2026-12-11): "Wouldn't it be better to make the 5V plane big planes GND where possible, route only the 5V where necessary and
make the rest GND?" Owner answer to the offered test: "Yes". Owner request after the first result: "Review with egm first, feels like I don't know enough to judge."
This note records the experiment. It is not a design decision; the proposal is `docs/plans/24-in2-gnd-plane.md`.

## What was built (work folder, not committed)
- Board: the hand-routed experiment board of the same day (functional placement, hand-routed ring cells, hand-routed nets, a coupled USB pair on
  B.Cu), file `t18/sS.kicad_pcb` in `~/Programming/busy-light-tools/s5-2026-12-09/`.
- Script `hand/split_in2.py` (work folder): gives the In2 zone of net +5V to GND (priority 1) and adds +5V zones on In2 with higher priority:
  band A (azimuth 22.5 to 157.5 degrees) and band B (202.5 to 337.5 degrees), radius 21.6 to 28.5 mm around (40, 40); a bridge strip at x = 40 mm
  (width 3, 8 or 12 mm); fingers (2.4, 4 or 6 mm) from each +5V via that lies outside the bands and the bridge to the nearest +5V copper (nearest point of a band edge,
  the bridge or an earlier finger). Seven fingers were generated: four near U8, one near the top left, one at the top right and one from the U7 side (9.4 mm).
- Zones were filled in a separate step (filling an edited board crashed pcbnew once).

## What was measured
1. `hw/kicad/gen/pcb_power_check.py <board> out.json` on each variant (raw JSON in `docs/verification/reports/plan-24-data/`).
2. `gnd_coverage.coverage(board, pair_nets=("/USB_DP", "/USB_DN"))` on each variant (the default names find no pair track, see finding below).
3. `kicad-cli pcb drc` with the board's rule file: identical violation counts and 26 unconnected items on the baseline and the 3 mm variant (the other two variants were not
   run through DRC).

Results are in `docs/verification/reports/plan-24-in2-split-results.json` and in section 4.2 of the plan.

## Finding (not a decision): `gnd_coverage.py` is vacuous on slash-named boards
`PAIR_NETS = ("USB_DP", "USB_DN")` but the nets of the generated board are `/USB_DP` and `/USB_DN`. On the experiment board the check found 0 pair tracks and
returned `usb_pair_over_gnd True` with 0 points. With the slash names it finds 923 of 1040 pair points not over GND (In2 = +5V). The file is listed in
`scripts/hwq/approved-hashes.json`; I did not touch it. Evidence earlier in the project that used this check (plan 22 S4 trial report, criteria file) may have the
same blind spot; not checked here.

## Limits of this experiment
One board, one placement; hand-routed experiment tools, not repository code; the 50 mV target and the currents are the analyst's assumptions of the power check; no
impedance, thermal, fabricator-CAM or EMC analysis; the four centre-LED power cases had no path on all variants (experiment board defect); the pair on F.Cu was not
tried.

## Official references checked after the review (owner request: "Check official references")
Read on 2026-12-11 by a web-fetch agent and by search: Espressif hardware design guidelines for ESP32-C3 (schematic checklist, PCB layout), JLCPCB capabilities and impedance pages, search results for USB 2.0 layout guidance.
Results are in `docs/plans/24-in2-gnd-plane.md` F8 to F10 and 4.6. **Read afterwards:** the ESP32-C3 datasheet v2.5 and the ESP32-C3-MINI-1 datasheet v2.3 (the harness had saved the PDFs; `pdftotext` extracted the text): USB full speed only. **Not read:** the TRM (903 pages), the JLCPCB stack-up help article (HTTP 404),
the JLCPCB impedance calculator, the USB-IF specification (only secondary sources). The impedance numbers are the assistant's estimate with the common microstrip formula, not a field solver.

## Owner decisions on plan 24 (chat, 2026-12-11; asked one by one in plain words)
| ID | Question | Owner answer | Note |
|----|----------|--------------|------|
| P24-D1 | Should a GND reference under the USB wires become a rule? | "Yes, make it a rule" | the assistant drafts the requirement (source: Espressif guideline); not yet written or approved |
| P24-D2 | Is slow (full-speed) USB all the product needs? | "I don't know" | the assistant read the datasheets: the chip is full speed only (ESP32-C3 datasheet v2.5, 4.2.1.5); no choice exists |
| P24-D3 | May the assistant fix the `gnd_coverage.py` net-name bug and correct the trial report? | "Yes, fix it" | test first; the new hash needs a separate approval with the diff and a decision row here |
| P24-D4 | Where should the USB wires run? | "Top layer plus a small ground patch under the hop" (A6) | In2 split (part C) not started |
| P24-D5 | Keep 50 mV as the voltage-loss limit? | "Keep 50 mV as the limit" | applies to any future plane change; the figure is the power check's assumption |
| D79 | Approve the new SHA-256 (plan 24 decision P24-D6): of `hw/kicad/gen/gnd_coverage.py` after the fix of plan 24 part B (diff: names with and without the sheet prefix, `pair_tracks`, fail closed when no pair track is found; 4 regression tests added)? | "Approve the new hash" | old hash `30085ee54b7a008d65c55a7025d049ed93dbb148e5fe062b03cfec890cca5f4a` (D77 of the plan 22 S3 journal); new hash `bd6290803cc79fc0851d538c6447fb8d357bb981c0dd3472f295ca2d8787bb53`; entry in `scripts/hwq/approved-hashes.json` updated in the same commit |
| D80 | Approve requirement HW-025 (ground reference under the USB pair; draft of 2026-12-11, commit c2198f3) as written, with the 2 mm return-via clause? | "Approve" | HW-025 set to Approved; TC-320 stays a stub; the stored board does not meet criterion (1) (14 points not over GND) |

## First try of the A6 patch (work folder, 2026-12-11; nothing stored)
Board: the hand-placed stage-0 board with the generator's own pair router (`pcb_usb_pair.py`, hop on B.Cu from J1 to a via west of U16, F.Cu from there on). Scripts (work folder `busy-light-tools/s5-2026-12-09/hand/`, not in the repository yet): `usb_gnd_patch.py` (a GND zone on In2 around the B.Cu pair tracks, higher priority than the +5V zone, and a GND via beside each pair via), `gc_detail.py` (lists the uncovered points of `gnd_coverage.py`).
- **A pair that goes J1, U16, U9 on F.Cu alone does not exist.** The two pins of U16 (USON-10, D+ at x 58.5, D- at x 59.0) are taps, J1 has D- north of D+, and the pins are in the opposite order, so one line must cross the other; the crossing needs a layer change. That is why the generator hops to B.Cu and why a short B.Cu part stays.
- **Strict HW-025 cannot be met literally.** Without any patch, 204 sampled points (0.1 mm steps) are not over GND. Of these, many lie within 0.35 mm of a via or pad of the pair (the clearance hole in the plane around that via or pad) and many lie in the field of through-hole pads of J1, where In2 has one large clearance hole around all the pads (see the render of In2). No copper can exist there. The F.Cu part has such points too (40 of them within 0.35 mm of a via or pad).
- **The patch helps but is not finished.** With the first patch the count falls from 204 to 168 (87 to 58 beyond the 0.35 mm ring and outside the J1 pad field). The filler splits the patch into pieces; only one GND via could be placed (the second pair via has no free place within 2 mm); pieces without a connection are removed by the filler. A clean rectangle and more stitching vias are needed.
- **Question for the owner (asked in chat):** amend HW-025 so that the clearance ring around the vias and pads of the pair and the pad field of J1 are exempt? Needs a changed `gnd_coverage.py` (new hash approval) and an amendment block on HW-025.

| ID | Question | Owner answer | Note |
|----|----------|--------------|------|
| D81 | Amend HW-025 so that the unavoidable plane holes (0.35 mm around the pair's own vias and pads, and the connector's pin field) are exempt, everything else strict? | "Yes, exempt only those holes" | the assistant drafted the amendment block on HW-025 and changed `gnd_coverage.py` (test first, 5 new tests); the amendment text and the new hash wait for the owner's approval |
| D82 | Approve (1) the amendment text on HW-025 (exempt ring and connector pad field) and (2) the new SHA-256 of `hw/kicad/gen/gnd_coverage.py`? | "Approve both" | new hash `2b76d00ff4809b3dd75833609a7a35606dc5dfd02104da93278a152ab3367f5f`; previous hash (D79) `bd6290803cc79fc0851d538c6447fb8d357bb981c0dd3472f295ca2d8787bb53`; the amendment block of HW-025 is Approved |

## Hand-routing flow moved into the repository (owner request of 2026-12-11)
`hw/kicad/hand/` (README there); tests `hw/kicad/tests/test_hand_flow.py`, 21 pass. Results of the first full run from the repository (`run_hand.sh`, work folder `s5-2026-12-09/t24`, not stored): the escapes of U16 pin 4 (CC1) and U1 pins 4 and 5 fail in stage 0, three connections stay open after stage B (GND at U1.4, U11.1, U7.2), all 12 test points are placed, and the USB pair passes the amended `gnd_coverage.py` (0 points not over GND, 37 pair tracks). What fixed the hop corridor problem: a reserved no-via area (x 57.2 to 62.4, y 38.9 to 41.9) before the escapes, longer escape stubs for the pins that need to leave the corridor, ground vias allowed in the area (the ground via of U16 pin 3 is the return via of both pair vias: 0.85 and 1.86 mm), and the patch built from the tracks of the generator's pair afterwards. Not yet judged: strict DRC and the gate on this board.

## Hand-routing flow: from 27 open items to 1 (2026-12-11, work folders t24 to t30, nothing stored)
Strict DRC of the finishing passes on the full-flow board (`run_hand.sh`): t24 27 unconnected items and 1 dangling track; with the new `repair.py` (islands per net, plane fan-out, dangling and T-stub removal) 4 unconnected (GND at U1.4, U7.2, U9 ground pad 49, test point TP12); after three fixes (pads with the same number, via hole-to-hole distance to the drilled holes of through-hole pads, test point courtyards and spacing 2.7 mm) and a second repair pass after the kink remover, 1 unconnected item (GND U7 pin 2, walled in by the VBUS_IC loop and the /ILIM channel). Fix tried next: fan out U7.2 and U1.4 in stage 0. The USB pair passes the amended `gnd_coverage.py` on these boards. Hand placement change: C4 0.6 mm to the left. Lesson: after `board.Remove` pcbnew returns broken objects, so the dangling scan works on a snapshot and runs in its own process.


## Hand-routing flow: strict DRC passes (2026-12-11, work folders t30 and t31, nothing stored)
- t30 (full flow with the early ground via for U7 pin 2 and U1 pin 4): the two ground pads were joined; one item stayed open, the test point TP6 (boot pin of U9). TP4 took the only spot within 2.5 mm of the boot net's via, so TP6 stayed parked off the board (x 230, y 200 mm).
- Fix: `place_tps` now tries distances up to 4 mm (was 2.5 mm); `run_hand.sh` gained `FROM=C` to restart at the test points. t31 = stage C onward on the t30 stage B board: all 12 test points placed, 0 unconnected items after the zone fill.
- Finishing passes (`fin5.sh`, pinned KiCad container): pass 1 had 19 silk overlaps (fixed by the finishing step, as before), pass 3 reports `DQ-04 PASS 5 finding(s)` (the 5 allowed findings) and no FAIL line.
- USB pair check on the finished board (`gc_detail.py` with the amended `gnd_coverage.py`): 0 points beyond the 0.35 mm ring and outside the J1 pad field.
- Not done: the hardware quality gate (ERC, power check, layout check) on this board; the board is not stored and not approved. No unit test covers the wider test point search (it needs a full Router board); the full-flow result above is the evidence.

## Hand-routing flow: owner review of the picture (2026-12-11, work folders t32 to t37, nothing stored)
The owner looked at the finished board and marked three things.
- **Top arc (net /CC_OK_1A5, 28 to 31 mm for 20.8 mm):** the straight way is crossed by five short tracks at U2. Cause found by probing the stage B board with the net removed: `connect()` limits the middle leg of a 3-leg path to 3 mm; with 8 mm a 26.6 mm path exists. A tiered length cap (t32) changed nothing and was reverted; the wider search (t33 on) gives 29.5 mm in the final board. The kink remover was not the cause.
- **Varying width (VBUS):** the repair step gave every VBUS and VBUS_IC island the 0.2 mm branch width. Now `repair.join_width` and a fallback (full width first, neck only where it does not fit; t35 failed with 2 unconnected items without the fallback) and the new `widen.py`.
- **"Lines could be straight":** `simplify.py` skipped chains of two segments; a V between two thermal pads of the module is now one straight piece (test fails without the fix).
- **Side effect found by the finishing step:** the wider search moved three test points into the strip where the identification text goes (`NO ROOM`); the strip is now reserved in `place_tps`.
- **Result (t37):** 0 unconnected items, `DQ-04 PASS 5 finding(s)`, USB pair 0 points not over GND, 34 tests. Not answered: the owner's yellow marks (fields that look unfilled); the left one is probably the clearance gap inside the VBUS_IC loop around ground pad U7.2. Not done: the hardware quality gate, power check and ERC on this board; nothing stored.
- **Second review of the picture (t37):** three more spots. (1) A thick short piece and a blob next to R1: `widen.py` had widened single pieces, so a 0.65 mm track ended on a 0.54 mm pad; it now widens whole chains and skips a chain that ends on a narrower pad (except where the router already ended a full-width track, e.g. TVS1). (2) VBUS near J1: thick up to the via, then a 0.8 mm neck to the pad; the via cannot sit closer (no via in a pad). (3) Two tracks out of U16 pin 4 (/CC1) 0.13 mm apart: made by two stages; new `merge_exits.py` (also fixed one case on VBUS_IC). t37: 0 unconnected, `DQ-04 PASS 5 finding(s)`, USB pair 0 points not over GND, 37 tests. Not run: quality gate, power check, ERC on this board.
- **Third review of the picture (t37 to t39):** (1) "Very tight traces, feels like a risk": measured on t37, 11 places with a gap of 0.15 to 0.17 mm and 48 more up to 0.2 mm between nets on F.Cu (pad to pad gaps at J1 are the footprint, not the routing). The kit now prefers 0.21 mm (`kit.CL_PREF`) when a path at most 10 % (plus 0.3 mm) longer has it, and the kink remover never makes a gap smaller than the path it replaces; t39 has 4 places at 0.15 to 0.17 mm and 37 up to 0.2 mm. (2) Closed loops of one net (+3V3 at C59/U10, VBUS_IC around the GND pad of U7, which is probably the "unfilled field" of the first review): new `drop_loops.py`. (3) A jog between two diamond pads 6 degrees off the grid: the kink remover now allows one straight track for links up to 3 mm and 7 degrees off the grid (12 degrees first, tightened after the owner saw a 12 degree slanted track; t40: DRC PASS, 0 unconnected, 17 tracks left off the grid, all within 5.1 degrees). t39 (stage B onward with the new rule, then kink remover onward): 0 unconnected, `DQ-04 PASS 5 finding(s)`, USB pair 0 points beyond the ring, 47 tests. Not run: quality gate, power check, ERC on this board; the stored board is unchanged.
- **Gate run on the hand board (t41 = t40 plus a wider +5V stub on U7.6 and U8.1; owner: "Run quality gate, power check and etc, if ok commit and push"):** KiCad 10.0.8 local. ERC full: 0 findings. Strict DRC stitched-4l: 5 findings, all tolerated (4 courtyard overlaps with U9, 1 hook rule area). Fab check: PASS, 0 vias in SMD pads. Power check on t40 had `full_width_path` false for +5V (the stubs on U7 pin 6 and U8 pin 1 were 0.25 mm; t37 had the same, the stored board true); `widen.py` now widens plane stubs on the pads of the power-check path (`PLANE_MAIN_PADS`, a test ties the set to `pcb_power_check.CASES`); t41: +5V 9.8 mV, +3V3 4.7, VBUS 10.3, VBUS_IC 4.9, all with a full-width path; ring cases 14.6 to 20.9 mV. Quality gate (gate.py, report-only): SQ-00 to SQ-19 pass; RQ-01 2, RQ-02 17, RQ-03 6, RQ-04 8, RQ-05 2, RQ-06 1 (pair skew 1.50 mm against at most 0.5), DQ-05 3 and DQ-06 1 fail (DQ-05 and DQ-06 fail on the stored board too); stored board for comparison: 20 rules fail (RQ-01 7, RQ-02 56, RQ-03 28, RQ-04 4, RQ-05 3, RQ-06 skew 0.67, RQ-07, DQ-01, DQ-02, DQ-03, DQ-05, DQ-06, DQ-07). Worse than the stored board: RQ-04 (8 against 4 collinear pieces) and RQ-06 (1.50 against 0.67 mm). `drc_strict.py` (strict rule file): DQ-04 PASS, 5 findings. Nothing waived, no threshold changed. The board is not stored and not approved.
