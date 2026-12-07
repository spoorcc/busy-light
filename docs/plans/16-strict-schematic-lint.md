# 16 -- Strict schematic lint: rendered geometry, missing-text rules, layout hygiene, ERC key lock, blocking at zero (design doc)

> **Path note of 2026-12-07 (plan 18 S2):** `hw/kicad/spike-gate/` moved: the board to `hw/kicad/v0/` (`busy_light_v0.*`), the generators and drivers to `hw/kicad/gen/`, the tests to `hw/kicad/tests/`, the models to `hw/kicad/sim/`. The old paths in this plan resolve through `hw/kicad/path-map.tsv`.
> **Names (note of 2026-12-07, plan 20):** see the plan 20 rename map (`docs/plans/20-version-free-names-one-board.md`, S3 item 2) and `hw/kicad/path-map.tsv`; the profile `r58r8` and the `P1` switch are gone.

- **Status:** Draft 1 (assistant, 2026-12-04). Not approved. No goldfish review has run (`egm-review` not started). No human has read it.
- **Date:** 2026-12-04  **Owner:** Ben Spoor (author: assistant)
- **Area:** hw process and tooling. `scripts/hwq/`, `scripts/ci_hw.sh`, `.github/workflows/ci.yml` and docs. No file under `hw/` changes (schematic fixes are plan 17, not drafted).
- **Requirements addressed:** HW-022 (new, Draft, `docs/requirements/hw.md`). Read: HW-019 (Draft), HW-009.
- **Decisions behind it:** owner messages of 2026-12-04: external review found a sloppy schematic (text overlapping, text missing); make the rules much stricter and enforce them with deterministic linting. Owner answers of 2026-12-04 (interview): geometry from the KiCad render in CI; blocking at zero now; scope = text and symbol overlap, missing text, sheet layout hygiene, ERC key lock; Value text may be hidden for listed classes.
- **Related:** plan 12 (gate, Draft 2), plan 14 (route lint, Draft 1), `docs/verification/reports/hw-rule-candidates-2026-12-04.md` (candidate E1), `docs/standards/hw-quality-rules.md`, `docs/process/hw-generated-design-guardrails.md`.
- **EGM review record:** none yet (RV-026 reserved; RV-025 is reserved for plan 14).
- **Numbering note:** plan 15 is reserved for scripted pre-routing (plan 14, option O4). ADR-0031 is reserved here; ADR-0030 stays with plan 13 and plan 14 uses ADR-0032 (owner decision 2 of 2026-12-04, risk R9).

## 1. Problem definition
An external review called the P1 schematic sloppy: texts overlap and texts are missing. The plan 12 gate already fires on the stored schematic (run 2026-12-04, `--only sch`: SQ-01 144, SQ-02 83, SQ-03 2, SQ-04 3, SQ-05 144, SQ-06 16, SQ-07 2, SQ-08 1, SQ-09 1, SQ-10 2; SQ-00 NOT RUN). It did not stop the review for three reasons:

| Reason | Evidence (read in the repository) |
|--------|-----------------------------------|
| Report-only | `scripts/ci_hw.sh` keeps the gate exit code in `hwq_total` and fails only with `HWQ_BLOCKING=1`; no workflow sets it. |
| Blind spots | SQ-06 compares estimated text boxes with each other, symbol bodies with each other, and wires with bodies. Scratch probe on the stored `busy_light_spike.kicad_sch` (2026-12-04, not stored): 5 field texts over a *foreign* body (`C5.Value` on U8, `TP6.Reference` and `TP6.Value` on R16, `TP6.Value` on R17, `U6.Value` on R26); 3 field or note texts over a wire (`C5.Reference`, `R17.Value`, the note at 305,78); 72 real parts with a hidden Value (C and D prefixes). The loader keeps pin number and name as data (`sch.Pin`) but not their position, offset or hide flags (`pin_names`, `pin_numbers`), so no text box exists for them and text on them is invisible. The probe script is not stored; S5 replaces these counts with gate output, and a test pins them. |
| Estimated boxes | `text_box()` uses 0.6 x height per character, one line height per line, and no justification for rotated text (38 visible field texts are vertical). The factor was never compared with a KiCad render (no `kicad-cli` in this session). **Unverified:** I recall the KiCad stroke font as wider than 0.6; that is a recollection, not a measurement. |
| ERC | The stored `.kicad_pro` states 4 of 59 ERC keys, all `warning`; ERC has no text-overlap check. |

**Goal.** (1) Measure text and symbol geometry on the picture KiCad draws, not on an estimate. (2) Add rules for text clearance, text on the sheet, missing text, block-interface labels, layout hygiene and a complete ERC key set, each with a number. (3) Run them as a pure function of files in CI, blocking, at zero findings or an approved waiver.

**Out of scope.** Changing the schematic, its generator (`layout_sch.py`, `write_sch.py`) or the project file (plan 17); the routing rules (plan 14); approval of any threshold; E2 and E3 of the research note (pin-type lint, pin-conflict matrix); the human review items of standard section 5.

## 2. Constraints and assumptions
- **A1.** The session has no `kicad-cli`. Everything that needs a render is written against a structure that **step S0 must first observe in CI**. Until S0, the SVG structure in section 4 is a hypothesis, not a fact.
- **A2.** Only the owner approves plans, requirements, thresholds and policy (CLAUDE.md rule 1). Every number below is a project choice.
- **A3.** Checker independence (guardrails section 2): the lint imports nothing from `hw/kicad/spike-gate/`, reads files KiCad wrote (the SVG and the `.kicad_sch`/`.kicad_pro`), takes its expected values from the signed policy, and has negative tests. This plan changes no generator.
- **A4.** KiCad in CI is pinned by digest (`kicad/kicad@sha256:3f4a0178...` in `ci.yml`). The SVG is a function of that image and the schematic; the lint is a function of the SVG, the schematic, the policy and the thresholds. A new KiCad image needs a new canary run before the digest changes.
- **A5.** The sheet size comes from the `(paper ...)` field of the file (A2 = 594 x 420 mm), not from the drawing sheet, so the render is exported without drawing sheet. **Assumption:** the export supports this (`--exclude-drawing-sheet` is used by `render_readme_images.sh`).
- **A6.** **Challenge this one:** blocking at zero turns the `hardware` job red the moment the wiring merges (S6), until plan 17 fixes the schematic. The owner chose this on 2026-12-04 (no ratchet, no waiting for a board revision), with the cost stated (plan 11 expected that job green). Settled: the rule is zero. Open: only the merge order (question 2). Zero needs owner *content*, not only layout: 144 `Function` texts (SQ-01), frames and block notes (SQ-05), and a decision or an Approved `DEV-nnn` waiver for each of SQ-07 (HW-010 states R2 with R18 and R3 with R19), SQ-08 (ADR-0024 chose two CC diodes), SQ-09 (TVS2 on the button), SQ-10 (GPIO1, GPIO4 reserved; UART0 pins in use) and SQ-03 (source pin types).
- **A7.** "Blocking" covers the `sch` group (SQ-01 to SQ-17), not RQ and DQ. The existing `HWQ_BLOCKING` switch keeps governing the full gate. Question 1 asks the owner to confirm this reading.

## 3. Alternatives considered
| Option | For | Against |
|--------|-----|---------|
| A. Do nothing; fix the 5 + 3 overlaps by hand | No tooling | The next schematic repeats the class; the review found it, the gate did not stop it. |
| B. Calibrate the 0.6 factor once, keep the estimator | Cheapest; runs without KiCad | Still a proxy; blind to pin text; drifts with KiCad. |
| C. Vendor KiCad stroke-font metrics and compute exact boxes from the file | No KiCad needed at lint time | A font table to maintain and license-check; library symbol graphics still need parsing; the same code path KiCad uses is re-implemented. |
| **D. Lint the SVG that pinned KiCad renders (chosen by the owner)** | Truth is what KiCad draws, including pin names, numbers, graphics; no font table | Needs KiCad (CI only) for SQ-11 to SQ-13; element attribution is a join of SVG and file (hypothesis until S0); SVG format can change with KiCad. Mitigation: S0 spike, SQ-00b render-equals-file check, canary on every digest change. |
| E. Rules from KiCad ERC only | Native | ERC has no text-overlap, no missing-text, no layout rule. |

Fallback if S0 shows the SVG carries no per-text identity (the file would then also need pin-text positions from the library symbol, a larger loader change that S0 would size): option C for text only, with D kept for graphics bounding boxes. The fork is decided in ADR-0031 (Proposed, written after S0, >= 2 alternatives: D, C, B).

## 4. Technical plan
**Pipeline (CI, `scripts/ci_hw.sh`, board-p1 only):** `kicad-cli sch export svg --exclude-drawing-sheet -o <dir> <sch>` -> `scripts/hwq/svg_geom.py` reads the SVG -> `gate.py --only sch --svg <file>` joins it with the file model and runs the rules -> exit code decides CI.

**Hypothesis to prove in S0 (not a fact):** the KiCad 10 SVG draws text as a group holding the string and stroke paths, so a text box is the bounding box of its strokes; wires, bodies and pins are paths a class or stroke attribute can tell apart. If the group has no string, SQ-00b below cannot attribute a text and the fallback applies.

**Rules** (IDs continue SQ-10; SQ-06 keeps its text-height, body-body and wire-body checks, file-based, always run; its estimated text-overlap check moves unchanged to a new rule `SQ-06b`, which `gate.py` runs only when no `--svg` is given; with `--svg` the report lists `rules_skipped: {"SQ-06b": "superseded by SQ-11, SQ-12"}`, which is not a pass and not NOT RUN). Numbers are proposals:

| ID | Rule | Number |
|----|------|--------|
| SQ-00b | Render equals file: every visible field, label and note string of the file has exactly one rendered text with the same string within 1.0 mm of its anchor; every rendered text is explained by one file element or by a library pin name or number. A rendered text with no source, or a source with no render, is a finding. Guards the join. | tolerance 1.0 mm |
| SQ-11 | No two rendered texts (fields, labels, notes, pin names, pin numbers) overlap or come closer than the gap. | gap 0.25 mm |
| SQ-12 | A rendered text box is clear of every graphic that is not its own: bodies, pin lines, wires, buses, junction dots, frame edges (a text fully inside a frame is fine). Exempt by class only: a pin name or number touches its own symbol; a net label touches the wire it names. Fields of a part keep clear of their own body. | clearance 0.25 mm |
| SQ-13 | Every rendered text and graphic lies inside the sheet from `(paper ...)` less a margin (stored schematic: `(paper "A2")`). Rendered text reads left to right or bottom to top, never upside down. | margin 5 mm |
| SQ-14 | Missing text. (a) `Reference` visible on every part except power symbols and flags. (b) `Value` visible unless the part matches an entry of the policy list `value_hidden_classes` (exact `lib_id`, optional `ref_prefix`, a `reason`); the Value string of a hidden part must occur as a substring of the text of a note inside the same frame. A part outside every frame has no frame and fails (SQ-05 also reports it). (c) No placeholder in Value or Reference: empty, `?`, `~`, `value`, `tbd`, `todo`, equal to the Reference. (d) No visible field with an empty string. | 0 |
| SQ-15 | Block interface labels. A net with pins in two or more frames has a label of that exact name on a wire or pin inside each of those frames. A label touches no wire or pin of a different net. A label that touches no wire and no pin is a finding. | 0 |
| SQ-16 | Layout hygiene on file data. Symbol origins on the 1.27 mm grid; power symbols in library orientation (rotation 0, no mirror); no two collinear wires of different nets that overlap; no 4-way junction; no wire stub under one grid step with a free end. | grid 1.27 mm |
| SQ-17 | ERC key lock. All ERC severity keys of `scripts/hwq/rules/erc_severity_keys.txt` are stated in `.kicad_pro` and equal `error`; no ERC exclusion; no `pin_map` override. Fail-closed: any key under `erc` that the rule does not know is a NOT RUN that names it (where KiCad 10 stores ERC exclusions is unverified, research note E4; S4 reads it from a canary and then adds the key). A new key list needs a canary run first (research note E1: the 59 keys are from KiCad `master`, **not** the 10.0.6 of CI). The four stated `warning` keys also fail DQ-01; both reports show it. | 0 |

SQ-01 to SQ-10 keep their text. SQ-14 does not replace SQ-02 (power symbol Value visible).

**Failure behaviour.** Missing `--svg`, an SVG the parser cannot read, or an unknown element makes SQ-00b to SQ-13 NOT RUN (exit 2), as a missing netlist does today. In blocking mode, exit 1 and 2 both fail CI. A waiver needs an Approved `DEV-nnn` naming the rule, as in plan 12.

**NFRs.** *Testability:* each rule has a failing and a passing fixture; the render path has a CI canary. *Auditability:* the JSON report gets the SHA-256 of the SVG in `inputs`, and the KiCad image digest in `tool_files`. *Determinism:* two renders of one schematic must give identical bytes (checked in S0; if not, SQ-00b strips the varying attribute and the parser test pins it). *Resources:* the SVG of the stored sheet is expected in the low megabytes; parsing uses the standard library only (`xml.etree`, `-I` safe). *Security:* the SVG comes from our own CI step; the parser refuses DTDs and external entities. *Safety, regulatory:* none; process tooling, no product behaviour; `regulatory-check` not needed beyond this line.

## 5. Detailed implementation plan
**Files to create**
- `scripts/hwq/svg_geom.py`: `load(path) -> Rendered` (`Rendered.texts: list[RText]`, `Rendered.graphics: list[RGraphic]`, `Rendered.sha256`); `RText(string, box, kind)`; `RGraphic(kind, box)`; raises `SvgUnsupportedError`. Reuses `sch.Box`. At most five parameters per function (ruff PLR0913).
- `scripts/hwq/rules_sch_render.py`: `sq00b_render_equals_file`, `sq11_text_clearance`, `sq12_text_vs_graphics`, `sq13_sheet_bounds`; each `(sch, nets, policy, th, rendered) -> list[Finding]`.
- `scripts/hwq/rules/erc_severity_keys.txt` (list from S4 canary).
- `scripts/tests/test_hwq_svg_geom.py`, `test_hwq_rules_render.py`, `test_hwq_rules_sch_text.py`, `test_hwq_erc_lock.py`, `scripts/tests/data/sch-render-canary.svg` (from CI, S0), `scripts/tests/data/sch-render-canary.kicad_sch`.
- `docs/verification/reports/schematic-lint-baseline-<date>.md` (S5), `docs/journal/<date>-plan-16-approval.md` (S0, owner approval hashes).

**Files to change**
- `scripts/hwq/rules_sch.py`: split `sq06_legibility` into `sq06_legibility` and `sq06b_estimated_text_overlap`; add `sq14_missing_text`, `sq15_block_labels`, `sq16_layout_hygiene`, `sq17_erc_lock`; register in `RULES`. `Policy` gets the optional key `value_hidden_classes` (`scripts/hwq/policy.py`; absent reads as an empty list; the schema number stays 1: plan 14 step S3 owns the bump to schema 2, and both plans only add keys, so they do not conflict; a test covers the absent key).
- `scripts/hwq/sch.py`: read `(paper ...)`; power-symbol rotation and mirror and label position are already read; no new top-level element. Pin-text position is not read: SQ-00b matches pin text by string and library pin count only (the position tolerance applies to fields, labels and notes); an attribution that S0 finds too weak is risk R2.
- `scripts/hwq/thresholds.py`: `text_gap_mm` 0.25, `text_graphic_clearance_mm` 0.25, `sheet_margin_mm` 5.0, `render_match_tol_mm` 1.0, `grid_mm` 1.27; the standard table and `test_hwq_thresholds.py` compare both ways (exists today).
- `scripts/hwq/gate.py`: option `--svg FILE`; hash into `inputs`; a second registry `rules_sch_render.RENDER_RULES` called as `fn(sch, nets, policy, th, rendered)` (the existing `RULES` keep `fn(sch, nets, policy, th)`); SQ-00b to SQ-13 NOT RUN without `--svg`; SQ-06b runs only without `--svg`; `KNOWN_RULES` extended.
- `scripts/hwq/policy/busy-light-p1.json`: `value_hidden_classes` (LED cells and their capacitors, each with a reason and the note that states the value). Owner signs the hash (S0). The assistant does not edit it to get a pass.
- `scripts/ci_hw.sh`: after the netlist export, `kicad-cli sch export svg`; second call `python3 -I scripts/hwq/gate.py --only sch --svg ... --pro ... --netlist ...` with its own `sch_rc`; any non-zero fails the job after all steps ran (`exit "$sch_rc"`); the full-gate call stays report-only under `HWQ_BLOCKING`. `scripts/tests/test_ci_hw_script.py` pins both calls.
- `docs/standards/hw-quality-rules.md`: rows SQ-00b, SQ-11 to SQ-17, tolerances, section 5 loses nothing. `docs/requirements/hw.md` (HW-022), `docs/verification/test-cases-hw-mech.md` (TC-319), `docs/decisions/ADR-0031-...` (after S0).

**Order of work**
- **S0a (owner).** The owner reads this plan, answers section 7 and approves HW-022 and the `value_hidden_classes` list. Thresholds are *not* approved here (R4).
- **S0b (canary).** The only code before S1: a CI step in `ci.yml` and the fixtures; it renders the synthetic fixture and the stored schematic and uploads the SVG; no lint code. Read: text identity, classes, coordinate unit and decimal precision, determinism, runtime. Tolerances in tests are at least twice the observed precision; the 0.24/0.26 mm gap tests hold only if the precision is 0.01 mm or finer, otherwise the numbers are rescaled here.
- **S0c.** Record the result in section 4, choose D or the fallback, write ADR-0031 (Proposed).
- **S1.** `svg_geom.py`, SQ-00b, fixtures, parser tests.
- **S2.** SQ-11, SQ-12, SQ-13.
- **S3.** SQ-06 split (SQ-06b), SQ-14, SQ-15, SQ-16 (file-based, no render).
- **S4.** SQ-17 and the key list (canary run in the CI image against KiCad 10.0.6).
- **S5.** Baseline on the stored schematic: count per rule and per threshold, listed in the report; says plainly what fails.
- **S6.** The owner approves the thresholds with the S5 counts in hand; then the standard rows and the CI wiring (blocking `sch` group) merge, so the job never blocks on an unapproved number.
- **Then plan 17** (not drafted): schematic generator and owner content to reach zero.

## 6. Test and verification plan (TC-319)
| Item | Test | Pass criterion |
|------|------|----------------|
| `svg_geom` | Unit tests on the committed canary SVG and on synthetic SVG strings in the structure S0 observed; DTD and entity refusal; unknown element | Boxes equal hand-computed values within 0.01 mm; refusals raise `SvgUnsupportedError` |
| SQ-00b | One schematic whose text is edited after render (string and position) | Finding for each; a clean pair passes |
| SQ-11 to SQ-13 | For each rule a failing and a passing synthetic schematic written by `hwq_fixtures.SchBuilder` and rendered by KiCad in the CI canary step; unit tests on synthetic SVG for the geometry | Failing case yields exactly the named finding; passing case 0; a text at gap 0.24 fails, at 0.26 passes |
| SQ-14 to SQ-16 | One passing and one failing synthetic schematic per rule and per clause (a to d, grid, power rotation, 4-way junction), same pattern as `test_hwq_rules_sch.py` | As stated in the rule |
| SQ-17 | Fixture `.kicad_pro` with a key absent, a key at `warning`, an exclusion, a `pin_map` | One finding each; the stored file fails on 4 keys |
| Stored files | Run the full `sch` group on the stored schematic and compare with the 5 + 3 + 72 probe counts | Every probe case is a finding; any difference is explained in the baseline report |
| Determinism | Render twice, compare SHA-256; lint twice, compare JSON | Equal |
| Negative control | Move one field of a synthetic part onto a foreign body in the fixture; the lint count rises by one | Rises by exactly 1 |
| CI script | `test_ci_hw_script.py`: the SVG export precedes the second gate call; the call has `--only sch` and `--svg`; the job fails on `sch_rc` 1 and 2 | Text pinned |

**Not run in this session:** KiCad (ERC, SVG export, DRC); the CI image; any render. Nothing here is evidence of the finished lint until S0 to S6 run.

## 7. Risks and open questions
- **R1.** The SVG has no per-text identity, or classes differ from the hypothesis (A1). *Mitigation:* S0 first; fallback option C; no code before S0.
- **R2.** SQ-00b attribution (join by string and position) mismatches repeated strings (many `GND`, `100n`). *Mitigation:* nearest anchor, one-to-one match, negative tests with duplicate strings.
- **R3.** Blocking at zero is red from S6 until plan 17 (A6). The stored P1 schematic cannot reach zero by layout alone. *Mitigation:* the baseline report lists what needs owner content; merge order is the owner's.
- **R4.** The thresholds (0.25 mm gaps, 1.27 mm grid) are guesses until S5 shows how many findings each produces; a number that flags a deliberate dense area makes a waiver factory. *Mitigation:* S6 reports counts per threshold; the owner approves numbers after seeing them.
- **R5.** `value_hidden_classes` can become a loophole. *Mitigation:* each entry needs a reason and a note in the same frame that states the value; the list size is printed in the gate summary line.
- **R6.** KiCad image bumps change the SVG. *Mitigation:* digest pinned; canary re-run on every change.
- **R7.** The ERC key list is from KiCad `master`. *Mitigation:* S4 checks it against 10.0.6 in CI; the list is not used before.
- **R8.** SQ-17 and DQ-01 double-report the four `warning` keys. Accepted; stated in the standard.
- **R9.** ID clash, resolved by the owner on 2026-12-04 (`docs/journal/2026-12-04-owner-decisions-open-decision-walkthrough.md`, decision 2): plan 13 keeps HW-020, HW-021 and ADR-0030; plan 14 uses HW-023 and ADR-0032. This plan uses HW-022, TC-319, ADR-0031 and RV-026 and is not affected.

**Questions for the owner**
1. Does "blocking at zero now" cover the `sch` group only (A7), with RQ and DQ staying report-only under `HWQ_BLOCKING`?
2. Merge order only (the blocking rule is settled, A6): the wiring turns the `hardware` job red when it merges at S6 until plan 17 lands. Merge it first and accept a red job on main (the literal reading of "now"), or merge it together with plan 17 so main is never red? Recommendation: together, because a red job hides new failures behind the known ones.
3. Which classes may hide Value? Proposal: the LED chain cells (36 LEDs) and their 36 capacitors, each with a note in the frame that states the part and the value.
4. May the render run in CI only (SQ-00b to SQ-13 are NOT RUN on a machine without KiCad), or must a developer run them locally without KiCad (that forces option C)?
5. Approve the thresholds of section 4 at S6, after S5 has shown their counts (HW-022 is approved earlier, at S0a)?

## 8. Rollout / rollback and traceability
IDs created: HW-022 and TC-319 (Draft), ADR-0031 and RV-026 (reserved), rules SQ-00b, SQ-11 to SQ-17. Changed on approval: HW-019 text unchanged; standard and thresholds extended. Rollback: remove the second gate call in `ci_hw.sh` (one commit, S5); rules stay in the gate as report-only. Every new rule can be deleted from `thresholds.py`, the standard and the tests if the owner rejects it. Traces: HW-019, HW-022, ADR-0029, ADR-0031 (reserved), plan 12, plan 14.
