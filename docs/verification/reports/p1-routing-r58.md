# Routing and finishing result: round 58.5 mm P1 board (plan 08 section S, step S4, with the R4 checks)

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner. Nothing stored: no file of `hw/kicad/spike-gate/board-p1/` changed, no waiver added, no gate loosened, no requirement or ADR changed.
- **Asked by:** plan 08 section S, step S4 (R3 routing, R3b finishing), ADR-0027, HW-008, HW-009, HW-010, HW-016, HW-017. The R4 acceptance checks (a) to (f) were run on the result as well.
- **Tools:** `hw/kicad/spike-gate/run_in_kicad.sh`, `run_best.sh`, `run_pcb.sh`, `run_repass.sh`, `run_finish.sh`, `src/pcb_pick.py`, `pcb_fabcheck.py`, `pcb_layout_check.py`, `pcb_power_check.py`, `scripts/fab_p1.sh`. KiCad 10.0.8 image by digest, Freerouting 2.5.0 (Maven Central jar, sha256 `7f8c6247...a976`, checked by `run_pcb.sh`), Java 25, KiKit 1.8.1. Netlist `tests/data/full-r58.net` (144 parts, 78 nets, strict ERC 0).
- **Environment of every batch:** `P1_PROFILE=r58 P1=1 PLACE_RULE_PEN=3000 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5 KEYFIRST=1 PRESTITCH=1 FR_THREADS=1 SPIKE_ALLOW_KNOWN_OPEN=0`, `run_best.sh <netlist dir> <out> 4` (four runs in parallel on four cores; run i places with the seeds 16(i-1)+1 to 16i, and at penalty 3000 each of the four runs ends on a clean placement: seeds 4, 17, 39 and 50 under the final code).

## 1. Result
**The final code gives a routed and finished r58 board that passes R4 (a) to (f) and `fab_p1.sh` ("all gates passed", exit 0).** Winner of batch c4: run 3 (placement seed 39, HPWL 1167.3 mm, 0 overlap, 0 missed rules). The four batches took the plan's "at most three batches" to its limit and beyond; section 3 says why and what changed between them.

| Check (plan 08 R4) | Result on the c4 winner, finished |
|---|---|
| (a) strict `stitched-4l` DRC, no FAIL line | pass: 5 findings, all tolerated: `courtyards_overlap` 4 (U9 with D15 to D18, maximum 14) and `items_not_allowed` 1 (U9 in the hook rule area, maximum 1); 0 unconnected items |
| (b) strict ERC | 0 findings, 78 intent nets equal to the 78 drawn nets, deterministic (`run_full.sh`, `SPIKE_ALLOW_KNOWN_OPEN=0`) |
| (c) `pcb_fabcheck.py --no-via-in-pad` | PASS: 223 vias, 1746 tracks, 0 vias in an SMD pad, minimum annular ring 0.15 mm |
| (d) `pcb_layout_check.py` | exit 0: all 22 placement rules measured and met |
| (e) `pcb_power_check.py` | 12 nets, none failing: `VBUS` 11.0 mV and `VBUS_IC` 3.7 mV with the 0.6 mm main path (`nominal_width_path` true), J1 to U7 input path 14.7 mV copper (budget 100 mV), `+5V` 19.0 mV, `+3V3` 23.4 mV; the eight ring screening bounds (`+5V:D1` and others, 1.577 A point-to-point) are at most 33.8 mV |
| (f) `fab_p1.sh` | exit 0, "all gates passed": panel tabs PASS, `kikit panelize` and `kikit fab jlcpcb` made (panel Edge.Cuts 58.50 x 72.46 mm), `fab_check` PASS (134 assembled refs equal in BOM and CPL, all on top, ILIM values, 0 refs without an LCSC number, **bottom paste layer empty: 0 operations**), placement rules, power check |
| R3b `pcb_sourcing.py` | `{"changed": []}` |

Also in the strict DRC: 0 `silk_*` findings, 0 `lib_footprint_*` findings. R4 (g) to (i) read only the stored `board-p1/` and run at the store (S6a).

## 2. The batches
Each cell: unconnected items, strict FAIL lines, hard findings, placement-rule misses, power-check FAIL count (the key of `pcb_pick.py`; the winner has the lowest key). Wall time is for four runs in parallel.

| Batch | Code state | run 1 | run 2 | run 3 | run 4 | Winner | Wall |
|---|---|---|---|---|---|---|---|
| c1 | `f7ce62b` (before S4) | 7/2/0/0/5 | 12/2/0/0/5 | 6/2/0/0/4 | 11/2/0/0/6 | run 3 | about 54 min |
| c2 | + nm rounding, U9 silkscreen | 3/2/0/0/3 | 9/1/0/0/6 | 8/1/0/0/5 | 6/1/0/0/5 | run 1 | 61 min |
| c3 | + stitcher islands | 0/1/0/0/1 | 4/1/0/0/1 | **0/0/0/0/0** | 2/1/0/0/0 | run 3 | 38 min |
| c4 | + finisher, outline arcs (final) | 0/1/0/0/1 | 3/1/0/0/1 | **0/0/0/0/0** | 1/1/0/0/1 | **run 3** | 34 min |

Run time is far above the plan's "about 14 minutes per run": the second router pass and up to five clean-up rounds run inside each run. Freerouting is not deterministic: c3 and c4 use the same placements and reach different counts for runs 1, 2 and 4; run 3 reached 0 in both.

## 3. What failed, why, and what was changed (each fix has a test that failed first)
No fix touches a rule limit, a waiver or `known-open-violations.json`. The plan asks for one change per batch; c2 and c4 carry several changes each because the findings were independent (a silkscreen finding is not influenced by routing). That is a deviation from the plan's rule, stated here.

| # | Finding | Cause (measured) | Fix and tests |
|---|---|---|---|
| 1 | c1: 6 to 12 open `+5V` links; the same ring cells in every run | `pcbnew.FromMM` truncates: a ring via at y 16.4885 mm was stored as 16488499 nm, the Freerouting session import rounds (16488500 nm). KiCad reported `track_not_centered_on_via` for the 1 nm offset; `pcb_fix` rips up a via with all its tracks for that finding (`RIPUP_KINDS`), which removed the locked ring stub | `pcb_full.mm` rounds to the nearest nanometre. Tests: `MillimetresToNanometres` (3), `RingR58::test_every_ring_via_and_its_track_ends_sit_on_the_router_grid` |
| 2 | 3 `silk_edge_clearance` warnings in every placement | the silkscreen outline of U9 (0.15 mm outside the body) crosses the circle at the two antenna-end corners (R 29.43 against 29.25 mm) | the derived `CUSTOM` footprint of U9 is cut to the disc R_PCB - 0.3 mm under r58 (`mech_outline.clip_segment_to_disc`, `pcb_full.trim_u9_silk`). Tests: `ClipSegmentToDisc` (5), `R58Board` (2) |
| 3 | c2: 3 open `+5V` islands (LED pad 4 with its capacitor pad 1 at D1/C8, D17/C35, D23/C41) | the r58 ring joins the two pads on F.Cu without a via; the DRC names such an island by a track, and `pcb_stitch.unconnected_pads` read pads only, so the island never got a via | `pcb_stitch.vialess_island_pads` adds one pad per island with no via. Test: `RingR58::test_the_stitcher_gives_every_plane_pad_island_a_via` |
| 4 | finishing: `lib_footprint_mismatch` for U9 | `run_finish.sh` stored the footprint library of the netlist directory, which does not hold the trimmed U9 | it stores the library of the run (`<a dir>/CUSTOM.pretty`), the netlist one as fallback. Test: `test_finish_stores_the_footprint_library_the_board_was_built_with` |
| 5 | finishing: one `silk_overlap` after three passes (bottom texts R15 and R_SU15, 4 mm apart) | the text box estimate was 0.8 per character and the text height; KiCad measures 5.92 x 1.70 mm for `R_SU15` at 1.0 mm | `pcb_finish` measures each text with `PCB_TEXT.GetBoundingBox` (calibrated estimate as fallback). Tests: `test_text_box_is_not_smaller_than_the_box_that_kicad_measures`, `Measured` (2) |
| 6 | `fab_p1.sh`: `kikit panelize` failed with a TopologyException | KiKit builds an invalid polygon (self-intersection, area 2690.1 mm2, larger than the disc) from the outline arc of 354 degrees; with arcs of at most 180 degrees it is valid (2683.2 mm2) | `mech_outline.outline_segments` (r58) draws the circle as two arcs of 177 degrees and the notch: three arcs. Tests: no arc over 180 degrees, three arcs on Edge.Cuts, KiKit polygon valid |

**Consequences to know.**
- **Placements changed.** Fix 1 changes coordinates by 1 nm and the annealer is chaotic: the S3 batch at penalty 3000 now gives clean placements with seeds 4, 17, **39** and 50 (S3: 4, 17, 34, 50). The S3 report stays correct for code state `aa0fc34`. The S4 results above are for the final code.
- **Fewer silkscreen designators.** With true text sizes the finisher places 66 designators (78 parts without room, 59 of the 137 parts show one on the top silkscreen, 24 of the 36 LEDs) and leaves 67 top parts out of the bottom map; with the old estimate the final pass placed 106 (38 without room) and left 21 out of the map, some of the texts overlapping each other. The strict gate has 0 silkscreen findings; the owner accepted the 78 parts without a designator for the prototype on 2026-11-29 (working session).
- **U9 silkscreen** now lacks the corner parts that cross the board edge.

## 4. Not done, not claimed
- **Nothing is stored or committed to the board folder.** `board-p1/` is the old 46 mm board; S6a stores the new board, flips the default profile and updates every reader. The silkscreen identification of the scratch board reads `busy-light P1 f7ce62b`, the commit before these fixes; the stored board must carry its own commit.
- One winner among four non-deterministic runs: the result is one reproducible command line, not a statement that every run closes.
- The proximity limits (6.0 and 8.0 mm of the input path) are earlier analyst values, not Approved numbers; the power check bounds of the ring (screening, point to point) are not a thermal or EMC statement; no bench test, no surge or ESD test, no housing fit, no antenna range test, no JLCPCB design check on the shop's site, no price or stock check on the order day; `regulatory-check` not run (tooling and generator fixes, no change of product behaviour).
- The owner items of plan 08 stay open (HW-001 and HW-005 amendment texts, SYS-001/028/032, LED current basis, hook and post azimuths, antenna range test, ADR-0026, plan 09, plan approval). The `items_not_allowed` finding (U9 against `hook_150`) is inside its maximum of 1 and is DEV-004's subject.
- The LED stand-in is not compared with a vendor drawing (no LED part is chosen).
- The R4 checks ran on the scratch board of this session, not on a stored board; GitHub CI is not read.

## 5. Reproduce (cloud session; scratch folder outside the repository)
1. Netlist: `P1_PROFILE=r58 SPIKE_ALLOW_KNOWN_OPEN=0 sh run_in_kicad.sh sh run_full.sh python3 <scratch>/full58` from `hw/kicad/spike-gate`.
2. Batch: the environment above, `sh run_in_kicad.sh sh run_best.sh <scratch>/full58 <scratch>/c4 4` (about 35 to 60 minutes); the winner is `<scratch>/c4/best/chosen_path.txt` (run 3, seed 39 at `PLACE_RULE_PEN=3000`).
3. Finishing: `A=$(cat <scratch>/c4/best/chosen_path.txt)/a; P1_PROFILE=r58 P1=1 SPIKE_ALLOW_KNOWN_OPEN=0 BOARD_ID="busy-light P1 <commit>" sh run_in_kicad.sh sh run_finish.sh $A <scratch>/full58 <scratch>/finished`.
4. Checks: `src/pcb_sourcing.py`, `src/pcb_fabcheck.py --no-via-in-pad`, `src/pcb_layout_check.py`, `src/pcb_power_check.py <board> <json>`, and `bash scripts/fab_p1.sh <board> <scratch>/fab` (in the container with `git config --global --add safe.directory`), as plan 08 R3b and R4.
