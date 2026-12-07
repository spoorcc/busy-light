# 14 -- Route-lint stage: a signed routing spec, a deterministic post-route lint, and a picker and store gate (design doc)

> **Path note of 2026-12-07 (plan 18 S2):** `hw/kicad/spike-gate/` moved: the board to `hw/kicad/v0/` (`busy_light_v0.*`), the generators and drivers to `hw/kicad/gen/`, the tests to `hw/kicad/tests/`, the models to `hw/kicad/sim/`. The old paths in this plan resolve through `hw/kicad/path-map.tsv`.
> **Names (note of 2026-12-07, plan 20):** see the plan 20 rename map (`docs/plans/20-version-free-names-one-board.md`, S3 item 2) and `hw/kicad/path-map.tsv`; the profile `r58r8` and the `P1` switch are gone.

- **Status:** Draft 1 (assistant, 2026-12-04). Not approved. No goldfish review has run (`egm-review` not started). No human has read it.
- **Date:** 2026-12-04  **Owner:** Ben Spoor (author: assistant)
- **Area:** hw process and tooling. `scripts/hwq/` and docs first; two small changes under `hw/kicad/spike-gate/` (picker and store script) that need HW-023 Approved before they start (CLAUDE.md rule 1).
- **Requirements addressed:** HW-023 (new, Draft, `docs/requirements/hw.md`). Read: HW-019 (Draft), HW-010 (Approved), HW-009.
- **Decisions behind it:** owner message of 2026-12-04: a professional engineer sees sloppy routing at once, so a lint step after routing is missing; introduce deterministic, strict rules or inputs.
- **Related:** plan 12 (the gate, Draft 2), `docs/verification/reports/hw-rule-candidates-2026-12-04.md` (research note, evidence for sections 1 and 4), `docs/standards/hw-quality-rules.md`, `docs/process/hw-generated-design-guardrails.md`.
- **EGM review record:** none yet (RV-025 reserved).

## 1. Problem definition
Plan 12 wrote rules RQ-01 to RQ-07. They are not in the route loop:

| Place | What happens today (read in the repository) |
|-------|---------------------------------------------|
| `run_best.sh` and `src/pcb_pick.py` | The picker ranks runs by the strict-DRC score, layout misses, power-check FAIL, then tidiness (`pcb_quality`). It does not call `scripts/hwq`. A run with 13 width changes can win. |
| `store_p1.sh` | Checks that files exist. No lint. |
| `scripts/ci_hw.sh` | Runs the gate and `drc_strict.py` report-only; the job stays green. |
| Widths | Declared as constants in `src/pcb_rules.py` (`NET_WIDTH` +5V 0.6, VBUS 0.6, VBUS_IC 0.6, +3V3 0.3; `BRANCH_WIDTH` 0.2; `STITCH_W` GND 0.25; `TRACK` 0.15) and again as net classes in `.kicad_pro` (VBUS_IC class 0.6 while the generator routes its branches at 0.2). No signed file states which widths a net may use, and no check reads one. |

Stored P1 board, measured 2026-12-04 with a scratch script (not in the repository; section 7, risk R5):
- 78 nets with copper; 5 use more than one width, all rails: `+5V` 0.25 (128 mm), 0.45 (2 mm), 0.6 (242 mm); `GND` 0.15 and 0.25; `+3V3` 0.225 (8 mm) and 0.3; `VBUS_IC` 0.15, 0.2, 0.6; `VBUS` 0.15, 0.2, 0.45, 0.6.
- Some of that is declared: the branch width 0.2 of VBUS_IC and the GND stitch width 0.25 are generator constants. **Not declared in any table I read:** `+5V` at 0.25 (the stitcher uses 0.6 for it), the 0.45 and 0.225 pieces, and the 0.15 pieces on VBUS and VBUS_IC. I did not trace which script writes them (step S1).
- The USB pair is closer than 0.76 mm to other nets in 57 segment pairs, has 2 of 15 corners under 135 degrees, and 2 vias on D+ against 4 on D-. All 877 mm of signal track is at 0.15 mm.
- Staircases. 647 of 1746 segments are shorter than 0.2 mm, and 237 (14 %) are shorter than 4 times their width and not at a pad or via (+5V 75, GND 20, +3V3 15). A scratch detector counts 337 sidesteps (two opposite bends, middle segment 3 mm or less, heading restored) on 51 nets, and 72 runs with two or more in one run (`+5V` and the LED chain nets worst). Checked by hand on `Net-(D8-DOUT)`: one diagonal of about 2.5 mm is built from 15 segments of 0.05 to 0.15 mm that alternate 135 and 180 degrees. RQ-02, RQ-03 and RQ-04 do not flag this (all angles are on the 45 degree grid, no corner is acute, no two segments are collinear). The detector is approximate and was validated on this one net only (R5).

**Goal.** A lint that runs after every route, inside the loop, as a pure function of the board file and one owner-signed spec. A run that fails it cannot win the pick or be stored (above a ratchet), and a new board revision must reach zero.

**Out of scope.** Schematic changes; a board revision; pre-routing of the critical nets by script (plan 15, proposed); zone and return-path rules (the loader reads no zones); approval of the thresholds of plan 12; the ERC key and pin-type rules of the research note (E1, E2; increment I2 here only drafts them).

## 2. Constraints and assumptions
- A1: No `kicad-cli` in the session. Nothing here is run in KiCad; native `track_angle` and `via_count` rules are not used (research note fact 4).
- A2: The loader reads straight tracks, vias, footprints and pads; arcs make the board NOT RUN.
- A3: Freerouting is not deterministic. The lint must be, so it takes only the board file and the spec.
- A4: **Assumption, challenge it:** every number in the spec (widths, keep-out, corner, via limit) is a project choice. The TI figures (30 mil keep-out, 135 degree corners) come from a guide for GHz interfaces; the product is USB full speed.
- A5: The spec is data signed by the owner (SHA-256 in a journal file, as for the plan 12 policy). The lint code shares no code with the generator. The generator keeps its constants; a test compares them with the spec (section 5, `test_routing_spec_matches_generator`). The generator does not read the spec, so checker and generator stay separate.
- A6: A ratchet equal to the observed counts passes the stored board by construction. It stops regressions; it does not accept the board.

## 3. Alternatives considered
| Option | For | Against |
|--------|-----|---------|
| **O1 Do nothing** (report-only CI) | No work | The loop keeps picking and storing tidy-blind boards; the review finding repeats. |
| **O2 More rules, post hoc, CI blocking** | Simple | Rejects after 12 runs and tens of minutes; with 21 of 23 rules failing the job is red forever or blocks nothing. |
| **O3 Lint in the loop with a signed spec and a ratchet (recommended)** | Fewer bad boards are produced; strict where it can be (new revision zero); every number is in one signed file | Touches the picker and the store script; the spec needs the owner's time. |
| **O4 Replace Freerouting for critical nets by scripted pre-routes** | Fixes the cause for the USB pair | Larger change to the generators; separate plan 15; not exclusive with O3. |

ADR-0032 (Proposed, written after the goldfish review if the owner chooses O3) records the choice.

## 4. Technical plan
**Rules** (statements go into `docs/standards/hw-quality-rules.md`, Draft 3; all read the board and the policy only):

| Rule | Statement | Spec field | Threshold |
|------|-----------|-----------|-----------|
| RQ-08 | Every segment width is in the allowed set of its net. A net with copper and no class in the spec is a finding. | `net_widths`: net or pattern to list of widths, each with a role (trunk, branch, stitch, fine-pitch) | tolerance 0.000001 mm |
| RQ-09 | Copper of other nets (segments, vias, pads on that layer) stays at least this far, edge to edge, from the pair; further from the nets the spec lists as periodic. | `pair_rules.keepout_mm`, `periodic_nets` | 0.76 mm; 1.27 mm [doc, TI SPRAAR7J 3.1] |
| RQ-10 | Corners of the pair are at least this angle (RQ-03 stays at 90 degrees for other nets). | `pair_rules.min_corner_deg` | 135 [doc, 3.11] |
| RQ-11 | Each leg of the pair has at most this many vias (RQ-06 keeps equality). | `pair_rules.max_vias_per_leg` | 2 [project] |
| RQ-12 | No pad of a reference in the probe list lies on a pair net. | `probe_refs` (patterns, `TP*`) | 0 [doc, 3.2] |
| RQ-13 | A segment lies on a layer the spec allows for the class of its net; a plane-only layer carries no track. | `layers`: class to allowed layers, `plane_layers` | 0 |
| RQ-14 | No segment is shorter than a multiple of its width, except at a pad or a via (the end node lies within the pad or via). | none (threshold only) | 4 times the width, 0.6 mm at 0.15 mm [project; secondary sources quote 4 times width as the minimum bend spacing] |
| RQ-15 | No sidestep: two consecutive bends of opposite sign, heading restored within 5 degrees, middle segment shorter than the limit, are a finding unless an end of the jog lies within the pad reach. A run has at most one jog in any case. | none (threshold only) | middle segment 2.0 mm; pad reach 1.0 mm [project, proposed; S4 measures the effect] |

**Flow.**
```
route (run_best.sh)  ->  for each run: route_lint.py  ->  pcb_pick.py ranks: unconnected, strict FAIL, hard, power FAIL, LINT COUNT, layout misses, tidiness
store_p1.sh <work dir>  ->  route_lint.py on the board; refuse if any rule count is above the ratchet file
scripts/ci_hw.sh  ->  route_lint.py on board-p1, blocking against the ratchet (the plan 12 gate stays report-only until the owner answers plan 12 question 1)
```
The position of the lint in the rank (after power, before tidiness) is open question Q4.

**Further conventions (increment I3, proposed).** Each needs the owner's choice and a test before it becomes a rule. Measured on the stored board with scratch scripts (approximate). The LED ring is placed on a circle, so grid and rotation rules need a `polar_refs` list in the spec.

| ID | Convention | Measured on the stored board | Checkable now |
|----|------------|------------------------------|---------------|
| RQ-16 | A track leaves an SMD pad at its centre and runs straight at least 0.25 mm (10 mil) before the first bend or via | 300 of 604 first segments at pad centres are under 0.3 mm; 869 of 1473 track ends inside SMD pads are not at the pad centre | yes (tracks, pads) |
| RQ-17 | One dominant orthogonal direction per layer, adjacent signal layers at 90 degrees to each other, diagonals for short joins only (TI SPRAAR7J Table 3-1 footnote 1 gives the 90 degree offset for adjacent signal layers) | F.Cu 33 % horizontal, 24 % vertical, 35 % diagonal, 8 % other; In2.Cu 57 % horizontal, 37 % diagonal; B.Cu 48 % vertical, 43 % diagonal | yes (length share per layer) |
| PL-01 | Parts on a 0.5 mm placement grid, rotations in steps of 90 degrees, ring parts excepted | 79 of 150 origins off the 0.5 mm grid; 72 of 150 rotations are not multiples of 90 degrees (ring parts not separated out) | yes, with `polar_refs` |
| RQ-18 | Vias on a grid and aligned in rows | 223 of 223 off a 0.5 mm grid; 201 of 223 off a 0.05 mm grid | yes; low value, owner choice |
| RQ-19 | Teardrops at neck-down and via junctions | not measured | no: the loader reads no teardrop zones |
| SL-01 | Silkscreen designators at 0 or 90 degrees, one reading direction, none over pads, next to their part | not measured | no: the loader reads no text (DRC covers overlap with copper) |
| Review | Symmetric and aligned bundles, via fences at a regular pitch, plane slots from overlapping antipads, copper balance and islands | not measured | no: needs zones or a human |

Sources are secondary search summaries: exit the pad at its centre and run straight at least 10 mil, and keep a neck-down at least 10 mil from the pad (one unnamed page); teardrops as a late step. Found no source for a grid or rotation convention, a via grid, or antipad overlap. Sources disagree on acid traps (Altium says alkaline etching removed the problem; Cadence still advises avoiding them), so none of this is a fabricator limit.

**Failure behaviour.** Missing spec, unreadable board, unsupported file version: exit 2 (NOT RUN). A finding: exit 1. All rules pass or are at or under the ratchet: exit 0, with a line that says "at the ratchet, not at zero" for each rule above 0. A missing input is never a pass.

**NFRs.** Testability: pure function, synthetic boards, no KiCad needed. Auditability: JSON with the SHA-256 of board, spec, thresholds and ratchet; `run_meta.json` of a stored board records the spec hash. Safety and security: none (design tooling). Resources: RQ-09 filters by bounding box and only reads the pair, so it is linear in the board size. Regulatory: no CRA or RED obligation changes; a lint pass is not evidence of EMC compliance (`regulatory-check` skill to be run at step S0, not yet run).

## 5. Detailed implementation plan
Order of work. Nothing starts before S0.

| Step | Work | Files |
|------|------|-------|
| S0 | Owner decides Q1 to Q6 and approves HW-023 and the spec table in writing (journal file with the SHA-256 of the policy). Run `regulatory-check`. | `docs/journal/YYYY-MM-DD-owner-decisions-route-lint.md` |
| S1 | Trace the unexplained widths (+5V 0.25, 0.45, 0.225, the 0.15 pieces) to the script that writes them; record in the baseline report. No fix in this plan. | `docs/verification/reports/route-lint-baseline-<date>.md` |
| S2 | Tests first: synthetic boards for RQ-08 to RQ-15 and the failing cases below; then the code. | `scripts/tests/test_hwq_rules_pcb.py`, `test_hwq_route_lint.py`, `test_hwq_policy.py` |
| S3 | Code: `scripts/hwq/pcb.py` (segment-to-segment distance helper), `rules_pcb.py` (`rq08_width_conformance` to `rq15_sidesteps`, added to `RULES`), `policy.py` (schema 2: `net_widths`, `layers`, `plane_layers`, `pair_rules`, `periodic_nets`, `probe_refs`, validated on load), `thresholds.py` (`pair_keepout_mm`, `periodic_keepout_mm`, `pair_min_corner_deg`, `pair_max_vias_per_leg`, `min_segment_width_factor`, `sidestep_mid_mm`, `sidestep_pad_reach_mm`), `route_lint.py` (new CLI: `--pcb`, `--policy`, `--ratchet`, `--out`; runs RQ-01 to RQ-15 only). | `scripts/hwq/*` |
| S4 | Baseline run on the stored P1 board; write the ratchet from the observed counts; store the output. | `scripts/hwq/policy/route-lint-ratchet.json`, baseline report |
| S5 | Picker: `pcb_pick.pick(..., lint=None)` adds the lint count to the sort key; `main` calls `route_lint.py` per run. Store script: runs the lint, refuses above the ratchet unless `STORE_LINT_ALLOW=1` (prints the counts). CI: one step in the `board-p1` branch. | `hw/kicad/spike-gate/src/pcb_pick.py`, `store_p1.sh`, `scripts/ci_hw.sh` |
| S6 | Standard, skill step "5b route-lint" in `pcb-route-and-gate`, guardrails section 8, CHANGELOG `[Unreleased]`, `check_traceability.py`. | docs |
| I2 (later, own steps) | ERC: extend DQ-01 to the 59 ERC keys (the KiCad `master` list in the research note, checked against 10.0.6 on the first `kicad-cli` run); SQ-11 library lint (no `passive` or `unspecified` pin on an IC power or output pin). | `scripts/hwq/rules_dq.py`, `rules_sch.py` |

Spec values proposed for the owner (from the generator constants and the research note; the owner confirms or changes each):

| Net or class | Allowed widths (mm) | Allowed layers |
|--------------|--------------------|----------------|
| signals (default) | 0.15 | F.Cu, B.Cu, In2.Cu (Q5) |
| `+5V`, `VBUS`, `VBUS_IC` | 0.6 trunk; 0.2 branch (VBUS_IC only, `BRANCH_WIDTH`) | per Q5 |
| `+3V3` | 0.3 | per Q5 |
| `GND` | 0.25 stitch; 0.15 fine-pitch pad stub (`TRACK`, U1 pads) | per Q5 |
| plane-only layer | no track | In1.Cu |

## 6. Test and verification plan (TC-318 in `docs/verification/test-cases-hw-mech.md`)
| Item | Test | Level | Pass criterion |
|------|------|-------|----------------|
| RQ-08 | A `+5V` segment at 0.6 passes; at 0.25 fails; a net with no class fails; a width in the allowed set of another net fails | unit | as stated |
| RQ-09 | A foreign track 0.76 mm from the pair passes (boundary inclusive); 0.75 fails; a foreign via and a foreign pad inside the keep-out fail; a periodic net at 1.00 mm fails | unit | as stated |
| RQ-10, RQ-11 | Corner of 135 degrees passes, 134 fails; 2 vias on a leg pass, 3 fail | unit | as stated |
| RQ-12, RQ-13 | A `TP*` pad on a pair net fails; a track on `In1.Cu` fails; a signal on a layer the class does not list fails | unit | as stated |
| RQ-14, RQ-15 | A segment of 0.6 mm at 0.15 mm width passes (boundary inclusive), 0.59 fails; the same short segment at a pad passes; one S-jog with a 1.9 mm middle segment fails, 2.0 mm passes; a jog next to a pad passes; two jogs in one run fail; the 15-segment diagonal of `Net-(D8-DOUT)` (copied as a test fixture) fails both | unit | as stated |
| Spec loader | Missing key, empty width list, negative width, unknown layer: error; spec missing: exit 2 | unit | as stated |
| Generator match | `test_routing_spec_matches_generator`: every width the spec lists for a net that `pcb_rules.py` also names equals the constant | unit | as stated |
| Mutation (guardrails process rule 3) | Copy of the stored board with one `+5V` width changed: the lint count rises by one | integration | as stated |
| Baseline | Stored P1 board: counts equal the ratchet file | integration | equal |
| Picker | Two fake runs, equal gate score and power score, fewer lint findings ranks first; a run with `lint=None` ranks as before | unit (`hw/kicad/spike-gate/tests/test_pcb_pick.py`) | as stated |
| Store script | Over the ratchet: exit 1 and no file replaced; `STORE_LINT_ALLOW=1`: stored, counts printed | unit (`scripts/tests/test_p1_finish_scripts.py`) | as stated |
| CI | `ci_hw.sh` calls the lint on `board-p1` and fails on a count above the ratchet | unit (`test_ci_hw_script.py`) | as stated |

**Not run and not claimed:** nothing in KiCad (ERC, DRC, the strict rule file, native constraints); no new Freerouting batch; no visual review of the layers; no fabricator check. A pass of the lint is not evidence that the routing is good, only that these named rules hold.

## 7. Risks and open questions
- R1: The spec values are the assistant's. Mitigation: the owner signs the table (S0); the lint prints the spec hash.
- R2: The ratchet equals the observed counts (A6). Mitigation: the lint prints "at the ratchet, not at zero"; plan 11 revision 8 must reach zero or carry an Approved DEV per finding.
- R3: TI keep-out and corner numbers are for GHz interfaces. They are conservative for 12 Mbit/s; the owner chooses them (Q3).
- R4: The loader reads no zones and no arcs; return-path and rail-by-pour rules are not covered. The lint says so in its output.
- R5: The measurements of section 1 come from a scratch script. S4 replaces them with a stored, tested baseline.
- R6: S5 changes files under `hw/`. They start only after HW-023 is Approved.
- R7: RQ-13 can conflict with ADR-0020 (Proposed; "signals stay off the ground plane"); the stored board has signal track on In2.Cu (USB D+ 34 mm, D- 27 mm, GPIO20 and GPIO21 lines).
- R8: Generator constants and the spec can drift; the consistency test fails when a constant changes, which makes the owner review the spec again.

**Questions for the owner** (recommendation first):
1. Approve HW-023 (Draft in `hw.md`)? Recommended: yes, after reading it.
2. Approve the width table of section 5? It makes the branch width 0.2 of VBUS_IC and the GND stitch 0.25 official.
3. USB full speed only, so that 0.76 mm and 135 degrees are conservative but kept? Recommended: keep.
4. Rank position of the lint: after power-check FAIL, before tidiness (recommended: function first), or before power?
5. May signals use In2.Cu? The stored board does. Recommended: allow it now, decide with ADR-0020.
6. Ratchet now and zero at revision 8 (recommended), or zero now and no new board is stored until it passes?
7. Which conventions of increment I3 become rules? Recommended: RQ-16 and RQ-17 now (tracks and pads only), PL-01 once the ring parts are listed, the rest stay review items.

## 8. Rollout, rollback and traceability
IDs: HW-023 and TC-318 (new, Draft); rules RQ-08 to RQ-13; ADR-0032 (reserved, after review); RV-025 (reserved). Rollback: remove the lint step from `pcb_pick.py`, `store_p1.sh` and `ci_hw.sh`; the files under `scripts/hwq/` are additive and unused when no caller exists. No board, schematic or generator content changes.
