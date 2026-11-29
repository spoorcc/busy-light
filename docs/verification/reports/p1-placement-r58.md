# Placement result: round 58.5 mm P1 board, R2a under `r58` (plan 08 section S, step S3)

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner. Placement only: no router, no board stored, no requirement or rule changed.
- **Asked by:** plan 08 section S, step S3 (ADR-0027, HW-003, HW-016, HW-017). Gate of the step: a placement with 0 overlap and 0 missed placement rules.
- **Tools:** `hw/kicad/spike-gate/run_in_kicad.sh`, `run_place_best.sh`, `src/pcb_full.py`, `src/place_table.py`, `src/pcb_layout_check.py`. Netlist `tests/data/full-r58.net` (144 parts, 78 nets, 69 movable parts, 22 placement rules: 16 `LAYOUT_RULES` and 6 `INPUT_PATH_RULES`). KiCad 10.0.8 image by digest (`run_in_kicad.sh`). Code state: commit `aa0fc34` (S2 and the C4/C32 fix), no code change in S3.
- **Environment of every run:** `P1_PROFILE=r58 P1=1 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5`, 16 seeds of 160 000 annealing iterations per placement, four placements in parallel on four cores (seed groups 1 to 16, 17 to 32, 33 to 48, 49 to 64).

## 1. J1-side figures (first, as plan 08 asks)
The input path is the thin part of this board. Area of legal part-centre positions of each part alone (S1, 0.1 mm cells, reproducible) against the distance in the five clean placements of section 3 (rule limit in brackets; distances from the nearest pad of J1 on the named net, `pcb_layout_check.py`):

| Part (rule) | Legal area (mm2, S1) | `pen40/place3` | `pen3000/place1` | `pen3000/place2` | `pen3000/place3` | `pen3000/place4` |
|---|---|---|---|---|---|---|
| TVS1 to `VBUS` (6.0) | 33.7 | 3.04 | 3.57 | 4.93 | 5.38 | 5.38 |
| U6 to `VBUS` (8.0) | 70.7 | 6.14 | 3.04 | 3.24 | 6.40 | 6.40 |
| R22 to `VBUS` (8.0) | 56.4 | 7.04 | 7.01 | 7.76 | 7.18 | 5.80 |
| TVS3 to `/CC1` (6.0) | 22.2 | 5.62 | 3.05 | 5.50 | 3.13 | 3.13 |
| TVS4 to `/CC2` (6.0) | **9.5** | 4.45 | 5.76 | 4.45 | 4.40 | 4.40 |

TVS4 (9.5 mm2, the thin spot named in S1) is placed 4.40 to 5.76 mm from the `/CC2` pad in all five, inside its 6.0 mm limit. The small legal area did not block the placement. The 22 rules and their limits are unchanged from the S2 code (no rule loosened).

## 2. Time of one annealing run under `r58` (measured first, as the S2 hand-off asked)
- One seed of 160 000 iterations with 69 movable parts: **34.6, 35.0, 35.2 and 34.8 s wall** (34.5 to 35.0 s CPU), four seeds in parallel on four cores, same environment as the batches.
- So one placement that runs all 16 seeds takes about 9.3 min, and a batch of four in parallel about 9.5 min (measured: 9 min 29 s at penalty 40, 9 min 11 s at 300). The placer stops at the first seed with 0 overlap and 0 misses, so the batch at penalty 3000 took 2 min 17 s.
- The S2 note "still running after 10 minutes of CPU" was a full 16-seed run, which is consistent with 16 x 35 s.
- Time plan for a full S3: three penalties x three seed groups x about 9.5 min = 85 min worst case. Only the first seed group was needed.

## 3. Result of the first seed group at the three penalties (`PLACE_RULE_PEN` 40, 300, 3000; `SEED_OFFSET` 0)
| Penalty | Placement 1 | Placement 2 | Placement 3 | Placement 4 | Batch time |
|---|---|---|---|---|---|
| 40 (shortest wire kept) | seed 4, 1 miss (R19 7.28/6.0) | seed 27, 1 miss (TVS4 6.13/6.0) | **seed 46, 0 misses** | seed 63, 2 misses (R22 11.31/6.0, R22 10.27/8.0) | 9 min 29 s |
| 300 (fewest misses kept) | seed 7, 1 miss (TVS4 7.88/6.0) | seed 23, 1 miss (TVS1 6.33/6.0) | seed 46, 1 miss (TVS3 6.17/6.0) | seed 53, 1 miss (TVS1 6.04/6.0) | 9 min 11 s |
| 3000 (fewest misses kept) | **seed 4, 0 misses** | **seed 17, 0 misses** | **seed 34, 0 misses** | **seed 50, 0 misses** | 2 min 17 s |

Overlap is 0.0 mm2 in all twelve. Five placements meet the gate (one at 40, four at 3000, none at 300). The stop rule of S3 (no clean placement at any penalty after three seed groups) did not apply; seed groups 2 and 3 were not run because the gate was met.

On the round board the rules are not over-constrained: on the 46 mm nose board (report `p1-placement-feasibility.md`) every setting missed 4 to 12 of the 22 rules, and penalty 3000 needed 0.13 to 0.26 mm2 of overlap. Here penalty 3000 needs none. Why the round board is easier was not analysed.

## 4. Checks that do not use the placer's own numbers
For the five clean boards (`busy_light_spike.kicad_pcb` of each placement, loaded from the file):
- **`pcb_layout_check.py`: 22 rules measured, 0 missed, 0 missing**, in all five.
- **KiCad DRC (`kicad-cli pcb drc --severity-all`, placement only): the four `courtyards_overlap` findings are U9 with D15, D16, D17 and D18**, the pairs that plan 08 section S expects (library courtyard of U9, owner decision 2026-11-28; inside the existing waiver of max 14). There is no courtyard overlap between any two other footprints, so the placer's 0.0 mm2 overlap holds in KiCad's own check. `unconnected_items` is 368 in all five because nothing is routed.
- **Library classes: 0** `lib_footprint_mismatch`, `lib_footprint_issues` and `footprint_filters_mismatch` in all five (plan 08 gate (a); the C4/C32 fix of `df53940` holds on a real placement: the two spares are on the bottom with no library finding). The DRC ran without `--schematic-parity`, so `footprint_symbol_mismatch` is not evaluated here; S4 runs the strict gate with parity.
- **Reproducibility:** placement 1 of the 3000 batch was run a second time (`PLACE_SEED_START=1`, same environment): `busy_light_spike.kicad_pcb`, `.placement.json`, `.kicad_pro` and `.kicad_dru` are byte-identical to the first run (board sha256 starting `95a0d7fd493ac93b`). The other four were not re-run.
- Strict ERC of the netlist source (`run_full.sh` under `P1_PROFILE=r58`, `SPIKE_ALLOW_KNOWN_OPEN=0`): 0 findings, 78 intent nets equal to the 78 drawn nets, deterministic; the netlist equals `tests/data/full-r58.net` apart from the source path and date lines.

## 5. Which placement goes to S4 (a recommendation, not a decision)
| Candidate | Seed | HPWL (mm) | Rules with margin under 0.3 mm | Tightest rule |
|---|---|---|---|---|
| `pen40/place3` | 46 | 1191.9 | 0 | TVS3 to `/CC1` 5.62/6.0 |
| `pen3000/place1` | 4 | **1056.4** | 2 | R19 to U15 6.00/6.0 (rounded to 0.01 mm; met) |
| `pen3000/place2` | 17 | 1225.3 | 3 | C33 to U5 5.83/6.0 |
| `pen3000/place3` | 34 | 1246.9 | 1 | R19 to U15 6.00/6.0 (rounded; met) |
| `pen3000/place4` | 50 | 1162.8 | 0 | R22 to U7 5.39/6.0 |

Recommendation: route **`pen3000/place4` (seed 50)** first. All 22 rules have at least 0.3 mm of margin, and its wire length is the shorter of the two placements that have that margin (1162.8 against 1191.9 mm). `pen3000/place1` has the shortest wire (9 % less) but two rules within 0.3 mm of their limit, one of them at the limit to the rounding of 0.01 mm. HPWL is a weak proxy for routing effort; S4 may route more than one candidate. The boards are build output and are not committed; each is reproduced by the command in section 7 with the seed group of its placement.

## 6. Findings of the extra DRC that do not depend on the placement
The same findings appear in all five placements, so they come from the fixed parts and the outline, not from the movable parts. They are for S4 and the owner; nothing was changed or waived:
- `items_not_allowed` 1: U9 against the keep-out area `hook_150` (error). The stored board has one `items_not_allowed` finding on U9 too (DEV-004, Proposed); the cause on this board is not analysed.
- `silk_edge_clearance` 3 (warnings): the F.Silkscreen outline of U9 is clipped by the arc of Edge.Cuts. Not seen on the stored board. The three segments lie at the corners of the U9 body, which sits on the circle on this board (plan 08 risk 9); the cause is not analysed further. The strict gate counts every warning, so S4 needs a cause and a fix or an owner decision, not a waiver by the assistant.
- `isolated_copper` 2 (warnings, one zone fragment): zone `+5V` on `In2.Cu` near x 69.24, y 40.0 (the J1 end of the round pour). Cause not analysed; the board has no vias yet, so S4 shows whether it stays.

## 7. Reproduce (cloud session; scratch folder outside the repository)
1. Netlist: `P1_PROFILE=r58 SPIKE_ALLOW_KNOWN_OPEN=0 sh run_in_kicad.sh sh run_full.sh python3 <scratch>/full58` from `hw/kicad/spike-gate` (wrapper variables `KC_MOUNT`, `KC_PYTHONPATH` as in plan 08 R0; the router jar is not needed).
2. Batch: `PLACE_RULE_PEN=<40|300|3000> SEED_OFFSET=0 P1_PROFILE=r58 P1=1 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5 sh run_in_kicad.sh sh run_place_best.sh <scratch>/full58 <scratch>/b 4`; `place_table.py` prints the tables of section 3 (exit 0 when one placement is clean).
3. Checks of section 4: `P1_PROFILE=r58 P1=1 sh run_in_kicad.sh python3 src/pcb_layout_check.py <dir>/busy_light_spike.kicad_pcb --json <out>` and `kicad-cli pcb drc --format json --severity-all --refill-zones -o <out> <board>`.
4. Timing of one seed: a scratch script set `pcb_full.SA_SEEDS = (k,)` and timed `pcb_place.place`; it is not in the repository (the numbers of section 2 are the record).

## 7a. Addendum 2026-11-29 (S4): the placements are tied to the code state
The S4 fix of `pcb_full.mm` (rounding to the nearest nanometre instead of truncating) changes coordinates by 1 nm, and the annealer is chaotic: with the final S4 code the first seed group at penalty 3000 gives clean placements with seeds 4, 17, **39** and 50 (this report: 4, 17, 34, 50) and the wire lengths differ. The tables above are correct for the code state `aa0fc34` they were made with. The routed result is in `docs/verification/reports/p1-routing-r58.md`.

## 8. Not done, not claimed
- **The LED stand-in footprint is not compared with a vendor drawing.** No LED part is chosen (ADR-0004: "the part number is not fixed"; `hw/evidence/parts/ws2812b.yaml` holds the 5050 datasheet only), so there is no drawing of the 2020 part to compare with. The plan allows this when the +-0.1 mm perturbation test passes: `test_perturbation_of_courtyards_by_a_tenth_of_a_millimetre` passes in the container suite (r58: 647 passed). The ring placement is only as good as the stand-in.
- Seed groups 2 and 3 and any placement beyond the first group were not run (the gate was met). No claim that these five are the best placements that exist: the annealer is a heuristic and the batches are 12 placements.
- No routing, no stitch, no power check, no strict DRC with the schematic parity, no panel or JLCPCB check, no thermal or EMC statement. A placement that meets the proximity rules is not a routed board: the 72 ring-cell stubs and the 33 data links are laid by S4, and the room beside the caps is not pre-tested (plan 08 risk 8).
- The proximity limits (6.0 and 8.0 mm for the input path) are the assistant's earlier values, not Approved numbers (see `p1-placement-feasibility.md`, section 4); meeting them is a gate of this plan, not evidence that the surge or ESD protection works. No test case `TC-nnn` is run.
- Not run: `regulatory-check` (a placement result with no design or regulatory content change).
