# 12 -- Stricter hardware quality gate: schematic, routing and DRC settings (design doc)

> **Path note of 2026-12-07 (plan 18 S2):** `hw/kicad/spike-gate/` moved: the board to `hw/kicad/v0/` (`busy_light_v0.*`), the generators and drivers to `hw/kicad/gen/`, the tests to `hw/kicad/tests/`, the models to `hw/kicad/sim/`. The old paths in this plan resolve through `hw/kicad/path-map.tsv`.
> **Names (note of 2026-12-07, plan 20):** see the plan 20 rename map (`docs/plans/20-version-free-names-one-board.md`, S3 item 2) and `hw/kicad/path-map.tsv`; the profile `r58r8` and the `P1` switch are gone.

- **Status:** Draft 2 (assistant, 2026-12-02; Draft 1 of 2026-11-30 was revised after RV-023). Not approved. No human has read it.
- **Date:** 2026-11-30, revised 2026-12-02  **Owner:** Ben Spoor (author: assistant)
- **Area:** hw process and tooling (no change to `sw/`, `hw/` or `mech/` content)
- **Requirements addressed:** HW-019 (new, Draft, in `docs/requirements/hw.md`; HW-009 is not changed). Read: HW-003, HW-006 (Draft), HW-007 (Draft), HW-008, HW-009 (Draft), HW-010 (Approved), HW-011 (Draft).
- **Decisions behind it:** owner instruction of 2026-11-30 (`docs/journal/2026-11-30-owner-instruction-stricter-hw-quality.md`): update the DRC and quality rules to be much stricter after an external design review; schematic and routing are the two overarching problems; components need a stated function if a professional would add it; the reviewer and the company are not named in the repository.
- **Related:** plan 11 (P1 revision 8, Draft 4, not changed by this plan), plan 09 (TVS2 on the disc), ADR-0018 (GPIO1 freed for the sensor), ADR-0020 (four layers, Proposed), ADR-0024 (CC diodes), ADR-0029 (this choice, Proposed), ADR-0012, `docs/process/hw-generated-design-guardrails.md` (Draft), `docs/standards/hw-quality-rules.md` (Draft 2).
- **EGM review record:** RV-023 (`docs/reviews/RV-023-plan-12-quality-gate-goldfish.md`; raw reports in `RV-023-reports/`).

## 1. Problem definition
An external design review of the stored P1 board (2026-11-30; the reviewer is not named at the owner's request; the review is a
set of screenshots with remarks in Dutch, not stored in the repository) found nine things. Paraphrased:

| ID | Finding of the review | Kind | Text it touches (status) |
|----|-----------------------|------|----------------------------------------|
| F1 | A `PWR_FLAG` is not needed on the rails of the "Rails (sources are in this sheet)" block. | schematic | none |
| F2 | Separate TVS diodes for CC1 and CC2, but one array (USBLC6) for D+ and D-. Reuse the array for the CC lines, or find a part that does both. | schematic, design choice | ADR-0024 (Accepted) chose two single-channel diodes (option 3A, the dedicated CC array 3C was considered); HW-003 |
| F3 | The "supply pins with 6 V maximum" block (series resistor, 100 nF, zener) is not neat and not readable. | schematic | none |
| F4 | Is the TVS diode on the button useful? The button ends up in a housing anyway. | schematic, design choice | HW-007 (Draft, "ESD-safe path"); plan 09 line "GPIO5, R12 and TVS2 stay", ESD test TC-314 |
| F5 | Keep UART0 free for debugging; GPIO1 and GPIO4 seem unused. | schematic, design choice | HW-010 (Approved) puts the step readbacks on GPIO20 and GPIO21; ADR-0018 (Accepted) frees GPIO1 for the HW-011 orientation sensor (two I2C pins, HW-011 is Draft); SW-009 and `sw/app/src/gate.h` use the pins |
| F6 | The routing is not clean; in one place a piece of track is suddenly thinner (screenshots near a SOT-23 and the USB-C connector pads). | routing | none |
| F7 | The +5V label is missing at the capacitors C10 and C11 (the power symbol shows an arrow and no name). | schematic | none |
| F8 | Why two pull-downs on the same node (R3 10 k and R19 100 k)? | schematic | HW-010 (Approved) states R2 in parallel with R18 and R3 in parallel with R19 (owner decision of 2026-11-05) |
| F9 | Is a four-layer board really needed here? | design choice, evidence | ADR-0020 (owner chose four layers on 2026-11-17) |

Owner summary: the schematic is sloppy and the routing is sloppy. Not every component says why it is there; a professional would
put the function in the schematic.

**Why the existing gate did not catch this.** It asks whether the design is legal (strict ERC and DRC, fab minimums, power drop,
22 placement rules) and ranks tidiness only as a tie-break (`pcb_quality.py`). Five gaps: (1) no rule exists for explanation, naming
or layout of the schematic; (2) tidiness numbers exist but never fail a board; (3) the project file marks 29 DRC and 4 ERC rule
severities (33 in all) as `warning`, and states only 4 of the ERC severity keys (the strict wrapper and `ci_hw.sh` already count
warnings with `--severity-all`, so DQ-01 is a settings-hygiene check, not a new CI strictness; it closes `ignore`, absent keys and
exclusions); (4) design-rule minima are loose (silk clearance 0.0, text height 0.8, via annular ring 0.1 against a board ring of
0.15); (5) the waiver ceilings of `known-open-violations.json` are far above what the board shows (`courtyards_overlap` 14
against 4 observed; `lib_footprint_issues` 93 against 0), so a regression up to the ceiling passes without notice.

**Goal.** (1) A written standard of rules with numbers (`docs/standards/hw-quality-rules.md`). (2) Independent checks that read
the KiCad files and fail on each rule (`scripts/hwq/`). (3) Stricter DRC and project settings, linted. (4) The gate wired into
`scripts/ci_hw.sh` as a report. (5) A baseline run on the stored board that shows which findings the new gate makes. The stored board is
not changed here.

**Out of scope.** Changing the schematic, the board, the generators (`layout_full.py`, `pcb_rules.py` and others), the waiver
file, the project file or the rule file under `hw/` (that is a board revision with its own plan). Answering the design questions
F2, F4, F5, F8 and F9 (owner decisions, each an ADR or requirement amendment). Re-reading fabricator pages. Running KiCad (none is
available in this session; A1). Populating the 144 `Function` fields (needs design intent that only the owner can confirm; it
belongs to the revision).

## 2. Constraints, assumptions and measurements
- **A1.** No KiCad, no `pcbnew`, no Docker daemon in this session. All checks of this plan read the files as text. Nothing here is a
  KiCad DRC or ERC result. DQ-04 (strict DRC run) is written and unit-tested against a fake `kicad-cli` only.
- **A2.** Only the owner approves plans, requirements and rules (CLAUDE.md rule 1). No Approved requirement is a complete parent
  of this work. The change touches only `docs/`, `scripts/`, `.claude/skills/` and `CHANGELOG.md` (not `sw/`, `hw/` or `mech/`).
  The code of S1 to S5 was written before the owner approved this plan (the owner said "go"; approval is a separate step), so it
  is additive and **report-only in CI**, and it is provisional until the owner approves this plan, the standard, HW-019, the policy
  and the thresholds. If the owner rejects a rule, the rule is deleted from `thresholds.py`, the standard and the tests.
- **A3.** The guardrails say a change must not edit a generator and a checker together, and no CI check enforces that today (risk 6).
  This plan edits no generator.
- **A4.** All thresholds are project choices (labelled in the standard). None is a fabricator or standard limit. Several floors
  equal the fab limit (0 % margin) and one is below it (standard section 3); question 4.
- **A5.** The stored schematic is written by a generator in the KiCad 8 file format (`version 20231120`) and loaded by KiCad 10; the stored
  board is saved by KiCad 10 (`version 20260206`). The loaders accept exactly these two versions and refuse any other (a newer
  KiCad file needs a fixture first). The `hide` flag is read as an atom, as `(hide yes)` in `effects` and as `(hide yes)` under the
  property (the stored board uses the last form for 909 properties; whether a KiCad 10 schematic does is not verified).
- **A6.** The review screenshots are not available to the checks. Where a finding is visual (F3, F6), the rule measures a proxy
  (text overlap, hidden labels, width changes, angles). A proxy can miss the thing the reviewer saw; section 5 of the standard
  keeps the human review of rendered pictures.
- **A7.** The policy file, the thresholds and `strict.kicad_dru` were written by the assistant from the stored board. They are
  not human-signed (guardrails section 2, point c), so until the owner reads and approves them a pass of the gate is not independent
  evidence. The gate prints the policy hash and the sizes of its lists. HW-019 requires the approved versions.

**Measurements** (throw-away Python on the stored files of `hw/kicad/spike-gate/board-p1/`, 2026-11-30, repeated by the gate on
2026-12-02; the throw-away scripts are not stored; S7 stores the counts of the gate output in the baseline report and the JSON is regenerated by CI, not stored). The net model that rebuilds the nets from the
schematic text equals the KiCad netlist export `hw/kicad/spike-gate/tests/data/full-r58.net`: 78 nets with at least two nodes
(the netlist has 91 nets; 13 have one node), node sets and names equal. S1 keeps that comparison as a test.

| Area | Measured on the stored P1 files |
|------|---------------------------------|
| Schematic parts | 379 symbol instances: 144 parts (49 C, 36 LED, 30 R, 7 test points, 4 TVS, 3 zener, 13 ICs, 1 connector, 1 switch), 235 power symbols and flags. Fields present: Reference, Value, Footprint, Datasheet, MPN, Manufacturer, LCSC. **No `Function` field on any part.** |
| Power symbols | 94 `+5V`-glyph symbols carry the values `+5V`, `VBUS` and `VBUS_IC`; 80 of them hide the value. 3 of 12 `+3V3` symbols hide it. 110 of 121 `GND` symbols hide it (83 hidden on non-ground rails). |
| PWR_FLAG | 8 flags, on VBUS_IC, +5V, +3V3, GND, VBUS, VDD_U1, VDD_U14, VDD_U15. The source pins U7 pin 6 (OUT of the TPS2553 box) and U8 pin 5 (OUT of the TLV75733P) are typed `passive`; no pin on any of these nets is `power_out`. |
| Structure | 1 flat sheet (A2), 0 frames, 18 text notes, no sub-sheet. 46 of 91 netlist nets are auto-named; 3 of those have three or more nodes (`Net-(U9-EN)` with C7, R9, TP5 and U9; `Net-(J1-D--PadA7)` and `Net-(J1-D+-PadA6)`, each with J1 A and B pads and one U6 pin). |
| Legibility | First gate run: 16 findings of SQ-06 (one note at 1.0 mm; overlapping field texts of R_ILIM2, R_ILIM3, TVS2, R_SU1 and others; one note against a power value; R16 against R17). The throw-away estimate of Draft 1 ("5 overlapping text pairs") was not reproducible and is dropped. No diagonal wire, no wire crossing, everything on the 1.27 mm grid. |
| Pulls | ILIM_STEP2_EN has R2 10 k and R18 100 k to GND; ILIM_STEP3_EN has R3 10 k and R19 100 k to GND (HW-010 states both pairs). |
| ESD | TVS1 on VBUS, TVS3 on CC1, TVS4 on CC2 (single-channel `D_TVS` each), U6 USBLC6-2P6 on D+ and D-, TVS2 on BUTTON (the net has no connector pad). |
| MCU pins | GPIO20 and GPIO21 (UART0) connect to R14 and R15, which lead to ILIM_STEP2_EN and ILIM_STEP3_EN. GPIO1 and GPIO4 have no connection (no-connect flags). |
| Board routing (gate counts) | 1746 segments, 223 vias (all 0.6 / 0.3 mm, ring 0.15). RQ-01: 13 width changes inside a run (14 before the neck rule). RQ-02: 64 segments off the 45-degree grid and longer than 0.3 mm (275 off grid at 0.5 degrees; longest 1.6 mm at 22.5 degrees). RQ-03: 38 corners under 90 degrees, 37 at a pad or via node. RQ-04: 15 collinear joints of equal width without pad or via. RQ-05: 1 net. 647 segments are shorter than 0.2 mm. 0 dangling ends. Widths on VBUS: 0.15, 0.2, 0.45, 0.6. The Draft 1 figures (40 corners, 33 collinear joints) came from other definitions and are replaced by these. |
| USB pair | Per leg a chain of two nets (connector to U6, U6 to U9): D+ 47.7 mm with 3 vias, D- 43.0 mm with 5 vias; skew 4.71 mm over the whole path (3.72 mm over the U6 to U9 nets only). |
| Protection distance | Footprint origin of TVS1, TVS3, TVS4, U6 is 4.0, 5.0, 8.5 and 7.8 mm from the origin of J1 (pad A1); pad to pad the largest is 6.97 mm. |
| Silk | Ten visible F.SilkS designators (DZ15, R8, R6, C8, C26, D25, C5, U6, D1, C14) are 0.8 mm high, 0.12 mm thick: below the strict floors 1.0 and 0.15. The B.SilkS identification text is 0.8 mm high, 0.15 mm thick (only the height is below its floor). 451 silk strokes are 0.12 mm. No gate rule measures silk; DQ-04 would. |
| Hole gaps | Via to via at least 0.467 mm; the J1 through-hole pads (0.85 mm pitch, 0.4 mm drill) give 0.45 mm, no margin against the 0.45 floor. |
| Project settings | 29 of 62 DRC severities `warning`, all 4 ERC severities `warning` (33 in all). `min_silk_clearance` 0.0, `min_text_height` 0.8, `min_text_thickness` 0.08, `min_via_annular_width` 0.1, `min_via_diameter` 0.5, `min_hole_to_hole` 0.4. The board's `.kicad_dru` has annular 0.1, via 0.5 and hole-to-hole 0.4. |
| Waivers | `stitched-4l.strict_allow`: `courtyards_overlap` max 14 (observed 4), `items_not_allowed` max 1 (observed 1), `lib_footprint_issues` max 93 (observed 0), `footprint_filters_mismatch` max 16 (observed 0), `ignored_checks` max 0. Observed counts are from `board-p1/drc_pass3.json`, which has no board hash and predates a later board commit; the gate prefers the report of the same CI run. |
| Layers | 4 copper layers (owner choice of 2026-11-17, ADR-0020). The two-layer trial in `docs/verification/reports/spike-pcb-placement-routing.md` section 10 is for the earlier spike board, not for a P1 profile. |

## 3. Alternatives considered
The decision is recorded in ADR-0029 (Proposed) with weighted criteria. Summary:

| Option | For | Against |
|--------|-----|---------|
| A. Do nothing; fix the nine findings by hand in a revision | No tooling cost | The next board repeats the class of finding. |
| B. Checklist text only | Cheap | A rule without a check is not a gate (guardrails). Kept for what no script checks (standard section 5). |
| C. Extend the generator-side checks (`pcb_quality.py`, `pcb_layout_check.py`) | Reuses code and `pcbnew` | They import the generators and need KiCad; the guardrails ask for independence from the generator. |
| **D. Independent file-based gate in `scripts/hwq/` with a standard, a policy file, a strict rule file and project lint (chosen)** | Reads KiCad's own files; runs without KiCad; no import from generators; negative tests; fits guardrails | A hand-written s-expression parser can drift from KiCad's format; thresholds are project choices; proxies. Mitigation: fail-closed loaders, netlist comparison, tests. |
| E. External tool (KiBot filters, a rule-file generator) | Existing code | Secondary sources only; not pinned; does not know the policy. |
| F. KiCad's native constraints and ERC pin types only | No parser of ours; KiCad's own reading | No schematic rule exists there; needs KiCad; custom-rule syntax not proven here. Follow-up in the S6 canary. |
| G. `kiutils` (pinned) as the parser inside D | Less code | Format coverage of the KiCad 10 board and an element-level silent skip are unchecked. Follow-up. |

## 4. Technical plan
**Inputs.** `.kicad_sch`, `.kicad_pcb`, `.kicad_pro`, `.kicad_dru`, a netlist export of `kicad-cli` (`--netlist`; without it SQ-00 is NOT RUN and the
exit is 2), the DRC report of the same run (`--drc-report`; CI passes the report of its own strict DRC, a stored `drc_pass*.json` is the fallback),
`known-open-violations.json`, the policy file, `deviations.md`.
**Outputs.** A text summary (one line per rule, then the policy hash and group list) and a JSON report: per rule status (`PASS`, `FAIL`, `NOT RUN`), count, examples, the waived findings,
`groups_run`, `policy_sha256`, the SHA-256 of every board input (`inputs`) and of the thresholds file, the strict rule file, the deviation register and the DQ-06 evidence file (`tool_files`). Exit code 0 pass, 1 at least one finding or an unused waiver, 2 not run. A finding outranks NOT RUN. A missing input is never a pass.
**Independence.** `scripts/hwq/` imports nothing from `hw/kicad/spike-gate/` (an AST test; it cannot see `importlib` or shared data, so it is a floor, not a proof). Expected values come from the policy file and the
threshold file, which are provisional until the owner approves them (A7). Each rule has a negative test: a synthetic input that must fail.
**Waivers.** A finding is waived only by an entry in the policy `waivers` list with a `DEV-nnn` that is `Approved` or `Accepted` in `deviations.md` and whose entry names the waived rule.
`where` equals `Finding.where` exactly. A waiver that matches nothing makes the exit code 1; a waiver of a rule ID that does not exist exits 2. A second waiver channel for DRC classes (`known-open-violations.json` ceilings) remains; DQ-05 only lowers it.
In the stored register DEV-002, DEV-003 and DEV-004 have no Status line, so none is usable; DEV-005, DEV-007 and DEV-008 are approved and none concerns an SQ, RQ or DQ rule. No mechanism stops an assistant from editing the policy: the control is the owner reading the diff (risk 6). This plan adds no waiver.
**Failure behaviour.** The loaders refuse (that group is NOT RUN, with the reason): a file version other than the two tested ones, an element that can join nets or is outside their lists (`sheet`, `bus`, `hierarchical_label` and others), a symbol mirrored and rotated by 90 or 270 degrees, an arc track. `--only {sch,pcb,dq}` limits the groups; CI passes none and the report records `groups_run`.

### Rules
The rules, thresholds and labels are in `docs/standards/hw-quality-rules.md` (the single list; this plan does not repeat the
numbers). IDs: SQ-00 (checker check) and SQ-01 to SQ-10 (schematic), RQ-01 to RQ-07 (routing), DQ-01 to DQ-06 (settings and DRC). Mapping of the review findings:

| Finding | Rule | Result of the gate on the stored board (2026-12-02, `docs/verification/reports/hw-quality-gate-baseline-2026-11-30.md`) |
|---------|------|------------------------------------------------------------|
| F1 | SQ-03 | FAIL (2): U7.6 and U8.5 are typed `passive`; the flags on +5V and +3V3 cover that. |
| F2 | SQ-08 | FAIL (1): TVS3 and TVS4 on CC1 and CC2 of J1 (ADR-0024 chose this; question 2). |
| F3 | SQ-05, SQ-06, SQ-01 | FAIL: no frames (144); 16 legibility findings; no `Function` (144). |
| F4 | SQ-09 | FAIL (1): TVS2 on BUTTON, no exposure recorded in the policy (plan 09 documents one; question 2). |
| F5 | SQ-10 | FAIL (2): GPIO20 and GPIO21 carry readbacks; GPIO1 and GPIO4 are listed as unconnected but reserved (ADR-0018). Approved HW-010 puts the readbacks there. |
| F6 | RQ-01 to RQ-06 | FAIL: RQ-01 13, RQ-02 64, RQ-03 38, RQ-04 15, RQ-05 1 (`Net-(U9-GPIO20_U0RXD)`, ratio 1.53), RQ-06 3 (USB pair skew 4.71 mm, vias 3 against 5, layers). RQ-07 PASS. |
| F7 | SQ-02 | FAIL (83 hidden values on non-ground rails). |
| F8 | SQ-07 | FAIL (2): R2 with R18, R3 with R19 (HW-010 states both pairs). |
| F9 | DQ-06 | FAIL (1): no two-layer trial for the P1 profile. |
| overarching | SQ-01, SQ-04, DQ-01 to DQ-05 | FAIL: 144 parts without `Function`; 3 unnamed nets with 3+ pins; 33 severities; 6 floors in the project file and 3 in the rule file; 3 waiver ceilings above the observed count. DQ-04 not run. |

Overall: 21 of 23 gate rules fail, 2 pass (SQ-00, RQ-07).

## 5. Detailed implementation plan
Steps run in order; each has tests first. They revert in reverse order only (S2 to S5 import S1).

| Step | Work | Files | Gate to the next step |
|------|------|-------|-----------------------|
| S0 | Records: standard, plan, HW-019 and TC-218 drafts, ADR-0029, guardrails sections, `design-hw.md` sections 7 and 8, `docs/standards/README.md` row, journal entry of the owner instruction, skills, CHANGELOG, RV-023. **Owner approval is the gate to S1 as accepted work** (the code exists earlier as a Draft). The owner approves, by name and SHA-256: this plan, the standard, HW-019 and TC-218, ADR-0029 (question 5), `scripts/hwq/policy/busy-light-p1.json`, `scripts/hwq/thresholds.py` and `scripts/hwq/rules/strict.kicad_dru`. The approval is recorded in `docs/journal/<date>-owner-approval-plan-12.md` (a table of file, version or commit, full SHA-256, answer). The assistant sets the `Status:` lines only on the owner's word, and the gate JSON of the revision must show the same three hashes (HW-019 criterion 5). | `docs/standards/hw-quality-rules.md`, `docs/plans/12-...`, `docs/requirements/hw.md`, `docs/verification/test-cases-hw-mech.md`, `docs/decisions/ADR-0029-...`, `docs/process/hw-generated-design-guardrails.md`, `docs/standards/design-hw.md`, `docs/standards/README.md`, `docs/journal/2026-11-30-owner-instruction-stricter-hw-quality.md`, `.claude/skills/pcb-route-and-gate/SKILL.md`, `.claude/skills/design-review/SKILL.md`, `CHANGELOG.md`, `docs/reviews/RV-023-*`, `docs/journal/<date>-owner-approval-plan-12.md` (written at approval) | `scripts/check_traceability.py` passes; goldfish passes recorded (RV-023); owner approval |
| S1 | Parser and models. | `scripts/hwq/__init__.py`, `sexpr.py`, `sch.py`, `pcb.py`, `netlist.py`; tests `test_hwq_sexpr.py`, `test_hwq_sch.py`, `test_hwq_pcb.py` | Net model equals the netlist of the stored schematic (sets and names); pad and via positions agree with track ends (0 dangling); unknown versions and elements refused |
| S2 | Schematic rules SQ-01 to SQ-10. | `rules_sch.py`, `findings.py`, `thresholds.py`, `policy.py`, `policy/busy-light-p1.json`; tests `test_hwq_rules_sch.py`, `test_hwq_thresholds.py`, `test_hwq_policy.py` | Each rule: a passing and a failing synthetic fixture; the standard's Threshold column and floors table equal `thresholds.py` (test) |
| S3 | Routing rules RQ-01 to RQ-07. | `rules_pcb.py`; test `test_hwq_rules_pcb.py` | Same, with synthetic boards written as text |
| S4 | Settings and DRC: DQ-01 to DQ-06, rule-file linter, generated strict rule file, strict DRC runner. | `rules_dq.py`, `lint_dru.py`, `make_dru.py`, `rules/strict.kicad_dru`, `rules/drc_severity_keys.txt`, `drc_strict.py`; tests `test_hwq_rules_dq.py`, `test_hwq_lint_dru.py`, `test_hwq_drc_strict.py` | Linter passes the generated file and fails a looser file; the stored file equals the generated text; runner exit codes with a fake `kicad-cli` that records its flags and the folder it ran on |
| S5 | Gate command, report, CI wiring (report-only), lint approach. | `gate.py`, `scripts/ci_hw.sh`, `test_hwq_gate.py`, `test_hwq_independence.py`, `test_ci_hw_script.py`, `pyproject.toml` | `ruff check`, `ruff format --check`, `mypy scripts`, `pytest scripts` pass; gate exit codes tested |
| S6 | **Not in this change (needs KiCad).** A canary in the KiCad image (the `hardware` and `fab-release` jobs already have `kicad-cli`, so it can run there on every run and a new image digest proves it again): a board built by a `pcbnew` script and a test with a `skipIf(pcbnew is None)` guard. Items and pass criteria: (a) a board with one known violation per floor constraint: `drc_strict.py` reports each, and the same board passes the loose project rules; (b) a case that is stricter than the netclass; (c) a rejected rule file (a bad constraint name): the run must not look clean; (d) a flipped pad net: the parity check reports it; (e) the native constraint names of RQ-01 to RQ-06 (F in ADR-0029) loaded or rejected, recorded; (f) a schematic with a mirrored symbol and a schematic saved by KiCad 10 through `kicad-cli sch export netlist` and the net model: equal sets and names, or the refusal stays; (g) `sch export netlist --format kicadsexpr` runs once for the stored schematic. Then the owner sets `LOAD_PROVEN` (a one-line change in `drc_strict.py` that the owner reviews; it stays a constant, so a later image bump needs the canary to run again and fail closed). Guardrails section 7 (does `kicad-cli` exit non-zero on a bad rule file) is updated by the result. A `pcbnew` mypy override. | `scripts/hwq/canary/` (new), `.github/workflows/ci.yml` and `fab-release.yml` (a step), `scripts/hwq/drc_strict.py` (one line), guardrails section 7, report | each item (a) to (g) has a recorded pass or fail; `strict.kicad_dru` shown loaded by a canary violation; the first live runs of `drc_strict.py` and of `sch export netlist` recorded |
| S7 | Baseline run on the stored P1 files; report with counts per rule, the differences from the throw-away numbers of Draft 1, and the list of what was not run. | `docs/verification/reports/hw-quality-gate-baseline-2026-11-30.md` | Report states every count from the command output |

**Lint approach (S5).** `gate.py`, `drc_strict.py` and `make_dru.py` insert their package root into `sys.path` and import afterwards, so the import lines carry `# noqa: E402`. The tests and `tests/hwq_fixtures.py` have per-file ignores in `pyproject.toml` (the `test_sourcing_check.py` precedent). `# noqa: PLR2004` stays at the few magic numbers of the loaders. A `pcbnew` import in S6 uses `# type: ignore[import-not-found]` and `# noqa: PLC0415` as `panel_tabs.py` does.

### Module contracts (S1 to S5)
All modules: Python 3.11, `from __future__ import annotations`, full type hints (`mypy --strict`), no import from `hw/`. These contracts describe the code as reviewed on 2026-12-02.

`hwq/sexpr.py`: `parse(text)` (first top-level list; `#` comment lines; `\"` and `\\` escapes; `SexprError` for unbalanced input), `head`, `children`, `child`, `as_str`, `as_float`, `has_flag(node, name)` (bare atom or `(name yes)`), `Str` (quoted string), `UnsupportedConstructError(ValueError)` (the loaders raise it instead of skipping an element).

`hwq/sch.py`: frozen dataclasses `Pin`, `Field(name, value, x, y, size, hidden, justify, angle)`, `Symbol`, `Wire`, `Label(text, x, y, size, kind, rot)`, `Note(text, x, y, size, rot)`, `Box`, `Schematic(path, version, symbols, wires, labels, notes, frames, junctions)`. `load(path)` raises `UnsupportedVersionError` unless the version is in `TESTED_VERSIONS` (20231120) and `UnsupportedConstructError` for a top-level element outside `MODELLED_TOP` (so `sheet`, `bus`, `bus_entry`, `hierarchical_label`, `netclass_flag`, `directive_label` are refused) and for a mirrored symbol rotated by 90 or 270 degrees. Pin position: library `(px, py)` (y up); `mirror x` negates `py`, `mirror y` negates `px`; rotate counter-clockwise; world `(X + rx, Y - ry)`. A field is hidden for `hide` in its `effects` or directly under the property. `Nets(schematic)`: union-find over wire ends, pins, labels, junctions; all labels of one text are one net; power symbols of one value are one net; `net_of`, `name_of`, `members`, `nets`, `node_sets`, `net_at`.

`hwq/netlist.py`: `load_netlist(path)` and `compare(nets, netlist)`: one line per node set on one side only, and one per net whose name differs (the leading `/` is dropped; an auto-name `Net-(...)` equals "no name" in the model); nets of one node are ignored.

`hwq/pcb.py`: `Segment`, `Via`, `Pad(ref, num, net, x, y, w, h, layers, through)`, `Footprint`, `Board`. `load(path)` raises `UnsupportedVersionError` unless the version is in `TESTED_VERSIONS` (20260206) and `UnsupportedConstructError` for an arc track. Pad position: footprint `(x, y)` plus `(px cos t + py sin t, -px sin t + py cos t)`. The pad layers `*.Cu` and `F&B.Cu` expand to the copper layers of the board. Net names lose a leading `/`.

`hwq/findings.py`: `Finding(rule, where, message)`, `Waiver(rule, where, dev, reason)`, `RuleResult`, `apply_waivers(findings, waivers, known)` (`known` is a set of DEV ids or a dict from id to entry text; with a dict the entry must name the rule).

`hwq/thresholds.py`: frozen `Thresholds` with one field per number of the standard (`function_min_len`, `function_max_len`, `min_font_mm`, `max_parts_per_block`, `title_band_mm`, `text_overlap_shrink_mm`, `body_overlap_shrink_mm`, `wire_body_shrink_mm`, `char_width_factor`, `neck_max_mm`, `angle_tol_deg`, `jog_max_mm`, `acute_min_deg`, `collinear_min_deg`, `detour_ratio`, `detour_min_dist_mm`, `skew_max_mm`, `protection_max_mm`, `node_tol_mm`, `floors`). The test compares the standard's "Threshold" column, the tolerance paragraph and the floors table with these fields both ways.

`hwq/policy.py`: `load_policy(path)` with keys `schema`, `board`, `ground_nets`, `rails`, `rail_sources: [{net, ref, pin}]`, `connectors`, `protection_refs`, `exposed_nets: [{net, reason}]` (the reason has at least 15 characters; stored as a dict), `mcu: {ref, debug_pins, strap_pins, reserved_pins}`, `diff_pairs: [{p, n}]` (each leg a net name or a list of nets), `layers: {count, adr, board_profile, two_layer_evidence}`, `waivers`. `PolicyError` for a missing or unknown key, empty `rails`, `ground_nets` or `debug_pins`, a short reason, a malformed leg. Two "profiles" exist and are named apart: `board_profile` (outline profile, `r58`) and the DRC profile (key of `known-open-violations.json`, `stitched-4l`, option `--drc-profile`). The stored `busy-light-p1.json` is provisional (A7) and contains no waiver.

`hwq/rules_sch.py` (SQ-01 to SQ-10) and `hwq/rules_pcb.py` (RQ-01 to RQ-07): one function per rule with the signatures `(sch, nets, policy, th)` and `(board, policy, th)`; details are in the code and tests, the numbers in the standard. Facts that matter for review: SQ-01 classes protection, pull, series and do-not-populate need a visible `Function`, a protection part needs an ID of the form `HW-`, `SYS-`, `NEED-`, `SW-`, `ARCH-`, `ADR-`, `RISK-` or `DEV-` (form only); SQ-09 needs at least one non-ground net of the part to reach a listed connector pad or an exposed net; a node is a point rounded to 0.001 mm with its same-net, same-layer segment ends; RQ-01, RQ-03 and RQ-04 look at nodes with exactly two segment ends; RQ-05 at nets with exactly two pads; RQ-06 adds length, vias and layers over the chain of nets of a leg.

`hwq/rules_dq.py`: `dq01_severities(pro, required)` (every stated severity is `error`; every key of `rules/drc_severity_keys.txt`, taken from the stored project file, is stated; `drc_exclusions` is empty), `dq02_setting_floors`, `dq03_dru_floors`, `dq05_waiver_ratchet` (ceilings against a DRC report, counting `violations`, `unconnected_items` and `schematic_parity`), `dq06_layer_evidence` (layer count, the ADR file exists, the evidence file is under `docs/verification/reports/` and names the profile as a whole word).

`hwq/lint_dru.py`: `parse_dru`, `lint`, `lint_file` (a rule without a name, an unknown constraint, a value without a unit, a minimum below its floor; the constraint to floor mapping is in the standard). `hwq/make_dru.py`: generates `rules/strict.kicad_dru` from `Thresholds.floors`; a test compares the stored file with the generated text.

`hwq/drc_strict.py`: `drc_strict.py <board.kicad_pcb> [--allow known-open.json --drc-profile NAME] [--out report.json]`. Copies the whole board folder to a temporary directory (project, library tables, `*.pretty`, schematic), writes the strict rules as `<stem>.kicad_dru`, runs `kicad-cli pcb drc --format json --severity-all --exit-code-violations --schematic-parity --refill-zones`, tallies `(severity, type)` over `violations`, `unconnected_items` and `schematic_parity`, adds `ignored_checks`. An allowance (`max`, and `refs` or `refs_any` as in `kicad_strict.py`) tolerates findings. Exit 1 with findings; exit 2 when `kicad-cli` is absent, the report is unusable, or the run is clean while `LOAD_PROVEN` is False; exit 0 only for a clean run with the load proven.

`hwq/gate.py`: options `--policy` (required), `--sch`, `--pcb`, `--pro`, `--dru`, `--netlist`, `--known-open`, `--drc-profile`, `--drc-report`, `--deviations` (default `docs/standards/deviations.md`), `--root`, `--only`, `--out`. Each group refuses an unsupported file by marking its rules NOT RUN. Waivers apply as in section 4. Runs under `python3 -I` (it inserts its package root).

CI wiring in `scripts/ci_hw.sh` (board-p1 only, after the fab and power checks): `kicad-cli sch export netlist --format kicadsexpr`, then `python3 -I scripts/hwq/gate.py ... --netlist ... --drc-report <the report of this run>`, then `python3 -I scripts/hwq/drc_strict.py ...`. Each exit code is kept in `hwq_total` and no step aborts the script; the job fails after the last step only with `HWQ_BLOCKING=1`. `test_ci_hw_script.py` checks the text (no `--only`, report of this run, `kicadsexpr`, no workflow sets the switch).

## 6. Test and verification plan
| Check | Test | Level | Pass criterion |
|-------|------|-------|----------------|
| Parser | `test_hwq_sexpr.py`: quoted strings with escapes, comments, nesting, unbalanced input raises, `hide` forms | unit | all pass |
| Net model | `test_hwq_sch.py::StoredBoardTests`: the stored schematic against `full-r58.net` (sets and names); a negative test with a wrong name | integration on stored files | no difference; the count of nets is not pinned; a missing file fails (no skip) |
| Pin transform | synthetic symbol rotated 0, 90, 180, 270 and mirrored: expected pin coordinates; mirrored with 90 or 270 refused | unit | equal / refused |
| Loaders fail closed | version allow-lists, elements that can join nets, arc tracks, wildcard layers, `hide` under the property | unit | refused or read as stated |
| Board model | `test_hwq_pcb.py::test_no_dangling_track_ends` on the stored board | integration | 0 dangling |
| Each SQ rule | `test_hwq_rules_sch.py`: a synthetic schematic per rule that passes and one that fails | unit | pass / fail as stated |
| Each RQ rule | `test_hwq_rules_pcb.py`: synthetic boards per rule, boundaries inclusive, chained pair legs | unit | pass / fail as stated |
| Each DQ rule | `test_hwq_rules_dq.py`: JSON fixtures; stored-file invariants only (all required severity keys present, floor findings name floor keys, strict rule file meets its floors); live counts are in the dated baseline report | unit, integration | as stated |
| DRU lint and generator | `test_hwq_lint_dru.py`: strict file passes; a looser file fails; unknown constraint; missing unit; the stored file equals `make_dru.render(DEFAULT)` | unit | as stated |
| DRC runner | `test_hwq_drc_strict.py` with a fake `kicad-cli` on `PATH` that records its flags and the folder: exit 1 on a finding, 2 on a clean run while unproven, 0 when proven, 2 when absent, ceiling and `refs_any` allowances | unit | as stated |
| Gate | `test_hwq_gate.py`: exit 2 for a missing file, an unsupported schematic leaves SQ NOT RUN and the board rules run; 1 for a failing rule or an unused waiver; waiver rules (approved, names the rule, rule exists) | unit | as stated |
| Standard against code | `test_hwq_thresholds.py`: the "Threshold" column, the tolerance paragraph and the floors table equal `thresholds.py` | unit | equal |
| Policy | `test_hwq_policy.py`: stored policy loads; unknown or missing keys, empty lists, short reasons raise; chains read | unit | as stated |
| Independence | `test_hwq_independence.py`: no import of the generators (AST scan) | unit | none found |
| CI text | `test_ci_hw_script.py` | unit | as stated |
| Lint and types | `ruff check`, `ruff format --check`, `mypy scripts` | CI | clean |
| **Not run** | KiCad ERC and DRC; the strict rule file in KiCad (S6); `kicad-cli sch export netlist` for the live cross-check; the native constraint names; any visual review of the rendered schematic and layers; JLCPCB DFM; a policy signed by the owner | - | stated in the baseline report |

Hardware analysis: none; no electrical change. HW-019 is verified by the gate output stored with the revision (TC-218, new). HW-009 and TC-209 are not changed: plan 11 step S0 can approve HW-009 as it stands. HW-019 is new, so the two plans do not edit one requirement.

**Draft text for HW-019:** see `docs/requirements/hw.md` (the only copy). It names the exact commands, the netlist and the report of the same run, the canary, the waiver rule and the approved policy.

**Non-functional checklist (process section 5).** Testability: each rule has a negative test. Auditability: the JSON report holds input hashes, the policy hash and `groups_run`. Safety: no product change; SQ-09 concerns ESD protection and a deleted part needs its own `regulatory-check`. Security: the gate can be gamed through the policy (risk 6); no secret is read or written. Power and resource margins: not applicable; the gate runs in about a second on the stored files (0.14 s to load the board; not measured in CI), the strict DRC with zone refill adds a KiCad run whose time was not measured. Manufacturability: the floors tie the project settings to the fab limits; the baseline names the J1 zero-margin hole gap.

## 7. Risks and open questions
**Risks.**
1. False positives from proxies (text width estimate, body boxes, neck rule, circle pad reach). Mitigation: tolerances in `thresholds.py`; the baseline lists counts; a false positive is fixed in the check, never waived blindly.
2. The parser drifts from KiCad's format. Mitigation: version allow-lists, fail-closed elements, the netlist comparison with names, `--netlist` in CI. A schematic re-saved by KiCad 10 is refused until a fixture exists (NOT RUN).
3. CI would turn red on the stored P1 board until a revision or a waiver. The wiring is report-only until question 1 is answered, so the job stays green and a regression is visible in the log but not blocking. Mitigation to consider: store per-rule baseline counts and fail only on an increase.
4. Thresholds are project choices and may be wrong in either direction. Several floors equal the fab limit (question 4).
5. `strict.kicad_dru` may be rejected by KiCad without notice (guardrails section 1, row 4). Mitigation: a clean `drc_strict.py` run exits 2 until S6; the linter limits the names; the canary can run in the KiCad image.
6. The gate can be gamed by editing the policy (listing a net as exposed, emptying `diff_pairs`, adding a waiver). Mitigation: validation of empty lists and reasons, the policy hash and list sizes in every run, waivers need an approved DEV that names the rule. **No mechanism protects the policy path**: there is no `CODEOWNERS` file and no CI check on protected paths (guardrails section 6, open decision 5); the control is that the owner reads the diff. A path-diff CI check is a follow-up. A stale name in the policy also passes silently at run time: a diff-pair net that no longer exists gives RQ-06 PASS, and `connectors` or `protection_refs` that match nothing give RQ-07 PASS. Only the test of the stored P1 files catches that (`test_stored_policy_names_things_that_exist_in_the_stored_schematic`). Follow-up with the plan 11 policy update: NOT RUN for a policy name that matches nothing.
7. Fixing the findings moves placement and routing; the order of plan 11 (revision 8) and the findings is open (question 3). Plan 11 S6 swaps the stored netlist, board and counts; the tests here compare the model with whatever netlist is stored and pin no count, but the policy (refs, nets, the USB chain `Net-(J1-D+-PadA6)`) must be updated in a separate, owner-read change after that swap (a generator change and a policy change in one commit is what A3 forbids).
8. Plan 11 change C1 adds R28 (100 k) parallel to R1 (100 k) as a redundant pull-up on `/CC_OUT1_N`. SQ-07 would flag the pair; HW-010 already states two such pairs. Revision 8 needs an approved `DEV-nnn` that names SQ-07, or R28 is dropped. This plan adds no waiver and does not change plan 11.
9. DQ-04 in CI: until S6, a clean run exits 2, not 0. In a report-only job that is visible, not blocking. TC-218 stays "not passed" until S6.
10. The policy, thresholds and strict rule file are assistant-written (A7). A passing gate is a tool result for the owner, not an audit.
11. Waiver ceilings are per DRC profile and `hw/kicad/spike-gate/board/` shares `stitched-4l`; ratcheting the shared ceilings to the P1 counts would break that board's strict run. DQ-05 therefore runs only for `board-p1` and the ceilings are not lowered by this plan.
12. The stored `drc_pass3.json` has no board hash and is older than the last board commit. CI uses the report of its own run; the stored one is a fallback with this weakness.

**Open questions for the owner.** Each has a recommendation; none is decided.

**Floors against the fab values** (input for question 4; fab values from guardrails section 3 as read on 2026-11-05 and 2026-11-08, "plus 20 %" computed by the assistant, the fab page not read again). "Stored" is the setting in the stored `.kicad_pro`; "board reach" is what the stored copper shows where measured.

| Floor (mm) | Fab value | Fab + 20 % | Stored setting | Board reach | Gate today |
|------------|-----------|------------|----------------|-------------|------------|
| clearance 0.15 | 0.10 | 0.12 | 0.15 | not measured here | pass |
| track width 0.15 | 0.10 | 0.12 | 0.15 | 0.15 (RQ widths) | pass |
| via diameter 0.6 | 0.25 | 0.30 | 0.5 | vias 0.6 | setting fails |
| annular ring 0.15 | 0.18 (2 layers) | 0.22 | 0.1 | 0.15 | setting fails; fab + 20 % would fail the board |
| hole to hole 0.45 | 0.45 | 0.54 | 0.4 | via to via 0.467, J1 pads 0.45 | setting fails; fab + 20 % would fail the board |
| hole clearance 0.25 | 0.28 | 0.34 | 0.25 | not measured here | passes; floor is below the fab value |
| copper to edge 0.3 | 0.2 | 0.24 | 0.3 | not measured here | pass |
| silk clearance 0.15 | 0.15 | 0.18 | 0.0 | not measured here | setting fails |
| text height 1.0 | 1.0 | 1.2 | 0.8 | silk 0.8 | setting fails |
| text thickness 0.15 | 0.15 | 0.18 | 0.08 | silk 0.12 | setting fails |
| through hole 0.3 | not in the table | - | 0.3 | - | pass |

1. **CI.** Report-only now, blocking later, or blocking now, or a per-rule ratchet (fail only when a count rises; undesigned)? Recommendation: report-only until plan 11 step S6 stores the revised board, then blocking. The flip is `HWQ_BLOCKING=1` in the `hardware` job of `ci.yml` plus the matching change of `test_ci_hw_script.py` (it forbids the switch in workflows today). Blocking now turns the job red for a board that plan 11 expects to keep green.
2. **Design findings F2, F4, F5, F8, F9.** Each touches existing text, so changing it needs evidence and an amendment. Recommendation: no design change now; approve one `DEV` per finding that names the rule, and revisit each at the revision.
   - F2 (SQ-08): keep two single-channel diodes (ADR-0024 Accepted, option 3A chosen); a CC-capable array needs a check of the CC-line voltage and capacitance and would amend HW-003.
   - F4 (SQ-09): keep TVS2 (HW-007 Draft asks for an ESD-safe path; plan 09 keeps it; TC-314) and list BUTTON in `exposed_nets` with that reason. Deleting it needs an exposure analysis and its own `regulatory-check`.
   - F5 (SQ-10): keep the readbacks on GPIO20 and GPIO21 (HW-010 Approved, SW-009) with a `DEV`; GPIO1 and GPIO4 stay reserved (ADR-0018). Moving the readbacks needs an HW-010 and SW-009 amendment and the sensor pin decision first. UART0 test pads can go in at the revision if you want serial debug.
   - F8 (SQ-07): keep R2 with R18 and R3 with R19 (HW-010 Approved, your decision of 2026-11-05) with a `DEV`; give plan 11's R28 its own `DEV` or drop it.
   - F9 (DQ-06): keep four layers (ADR-0020 is Proposed with your choice of 2026-11-17 recorded; it is not an acceptance) with a `DEV` until a two-layer trial of the P1 profile is run at a later revision.
3. **Which revision absorbs the findings.** Recommendation: plan 11 revision 8 takes the schematic-only items (F1, F3, F7, `Function` fields, blocks), since its generator and netlist change anyway, and runs the RQ rules report-only on its routed board to see what the router gives. A revision 9 plan follows only if RQ findings remain. One policy update after plan 11 step S6 (risk 7).
4. **Thresholds and floors.** Recommendation: accept the thresholds of the standard as provisional; keep the floors as listed (fab + 20 % would fail the stored board at two floors, see the table); record that hole to hole, annular ring, silk, text height and text thickness sit at the fab value, and raise the hole clearance floor to the fab value 0.28 after the stored board's gap is measured. RQ-06 skew 0.5 mm and the neck length 0.6 mm are the least certain numbers.
5. **ADR-0029.** Recommendation: accept option D (independent file checks); F (native constraints) and G (`kiutils`) are follow-ups tested in the S6 canary.
6. **`Function` field name and content.** Recommendation: the name `Function`, 20 to 80 characters, visible for the part classes of SQ-01. Alternatives: reuse `Description` (taken by the library) or put the text only in block notes (does not stay on the part).
7. **Approval.** Recommendation: approve the artifacts listed in the S0 row, by hash, in `docs/journal/<date>-owner-approval-plan-12.md`. Until then the gate result is a tool output for the assistant and the owner, not evidence. Hashes at the time of writing (gate output of 2026-12-02): policy `105ff317c9b8e2be`, thresholds file `d885fe9799936027`, strict rule file `fbf06645fd585f4f` (first 16 characters; the files change when edited, and the approval table holds the full hash).

## 8. Rollout, rollback and traceability
**IDs touched:** HW-019 (new, Draft), TC-218 (new), ADR-0029 (new, Proposed), RV-023 (new). HW-018 is reserved by plan 11 and not used here; ADR-0028 likewise. No `DEV` records that the code exists before approval (A2 states it; DEV-008 is the precedent for a recorded deviation). Read: HW-003, HW-006, HW-007, HW-008, HW-009, HW-010, HW-011, ADR-0018, ADR-0020, ADR-0024, plan 09, plan 11, SW-009. New rule codes SQ, RQ and DQ are not tracked IDs and do not match the traceability pattern, so `check_traceability.py` passing says nothing about them. No requirement is set to Approved by this plan.
**Rollout.** S0 to S5 and S7 in one change set; S6 in the next session with KiCad. Commits when the owner asks (CLAUDE.md rule 14). CI stays green (report-only).
**Rollback.** In reverse order: revert `scripts/ci_hw.sh`, `scripts/tests/test_ci_hw_script.py` and `pyproject.toml` (edited files), delete `scripts/hwq/` and the new tests (added files), delete HW-019, TC-218 and ADR-0029 if the owner rejects them. A rejected rule is deleted from the thresholds, the standard and the tests. No board, schematic or generator file is touched, so there is nothing to regenerate. Approved texts the owner decides to keep are not reverted by deleting files.
**Regulatory (rule 7).** No change to the product, the BOM or the technical file. The `regulatory-check` skill was not run for this tooling change. SQ-09 and F4 concern ESD protection (IEC 61000-4-2 evidence in the technical file): deleting a protection part is a design change with its own `regulatory-check`; this plan only requires that the reason is written down.
**Records of the change:** `CHANGELOG.md` entry under `[Unreleased]`; the baseline report of S7; RV-023.
