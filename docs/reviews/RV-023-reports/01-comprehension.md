# RV-023 raw report: comprehension pass (stateless)

- **Subject:** `docs/plans/12-stricter-hw-quality-gate.md` and `docs/standards/hw-quality-rules.md` (Draft).
- **Source:** report of subagent `ab946e9c2d3bed1de`, delivered 2026-11-30T15:39:55.729Z, stored unedited below the rule. Model output of an AI reviewer; no human has read it. Not a statement of the owner.
- **Resolution:** see `docs/reviews/RV-023-plan-12-quality-gate-goldfish.md` (the table names each finding and what was done).

---

# Comprehension report: plan 12, stricter hardware quality gate

No file in the repository was edited. I did not review the plan. I also did not re-measure most of its numbers, except the cheap cross-checks listed in section 5.

## 1. Intent in my own words

- **Trigger.** An external design review of the stored P1 board (round 58.5 mm, 4 layers, `hw/kicad/spike-gate/board-p1/`) found nine things, F1 to F9. The owner summarised it as "schematic sloppy, routing sloppy".
- **Gap in the current gate.** The gate only asks whether the design is legal: strict ERC and DRC, fab minimums, power drop, 22 placement rules. It never asks whether the design is tidy and explained.
- **What the plan adds.** A written standard of numeric tidiness and explanation rules, plus independent checkers that read the KiCad files as text and fail on each rule. It also adds stricter DRC and project settings, linted, and wires everything into `scripts/ci_hw.sh`.
- **Deliverables.** The plan states five: standard, checkers, strict settings, CI wiring, and a baseline run on the stored board.
- **Expected effect.** The new gate is expected to go red on the stored P1 board. The plan treats that as the purpose, not a defect.
- **Not in scope.** Fixing the board. It also does not decide the design questions F2, F4, F5, F8 and F9; those go to the owner.

## 2. Scope

**In scope.** Only `docs/`, `scripts/` (new `scripts/hwq/`, `scripts/ci_hw.sh`, tests, `pyproject.toml` per-file ignores), `.claude/skills/` and `CHANGELOG.md`. It also covers:
- the standard `docs/standards/hw-quality-rules.md` (exists, Draft);
- draft HW-009 text;
- TC-209 procedure text;
- a `design-hw.md` section 7 edit;
- a new "section 8" in the guardrails;
- the RV-023 goldfish review record;
- a baseline report `docs/verification/reports/hw-quality-gate-baseline-2026-11-30.md`.

**Out of scope.**
- Any change to schematic, board, generators, waiver file, `.kicad_pro` or `.kicad_dru` under `hw/`.
- Populating the 144 `Function` fields.
- Running KiCad. The session has none, so S6 (a canary board proving that `strict.kicad_dru` loads) is deferred.
- Re-reading fabricator pages.

**Process status.**
- The plan is Draft 1 and not approved. Implementation of the tooling is said to start on an owner instruction of 2026-11-30 (A2).
- No new requirement ID is created. HW-009 (Draft) gets new text for the owner to approve. Plan 11 reserves HW-018.
- No ADR is written. Open question 5 asks the owner.

## 3. Architecture

### Layers and data flow

1. **Human-owned definitions.**
   - The standard (rules and numbers, the single list).
   - `scripts/hwq/thresholds.py`, a frozen dataclass with one field per number. A test checks that the standard's tables equal it.
   - `scripts/hwq/policy/busy-light-p1.json`, per-board facts: ground nets, rails, rail sources, connectors, protection refs, exposed nets with reasons, MCU debug/strap/reserved pins, differential pairs, layer evidence, waivers.
   - `scripts/hwq/rules/strict.kicad_dru`.
2. **Parsers (S1).**
   - `sexpr.py` is a hand-written s-expression reader.
   - `sch.py` loads the schematic into symbols, pins (with rotation/mirror transform), wires, labels, notes and frames. `build_nets` is a union-find net model.
   - `pcb.py` loads segments, vias, pads and footprints from the board file.
   - `netlist.py` loads a `kicad-cli` netlist export and compares node sets.
   - The schematic parser accepts the KiCad 8 format and the board parser KiCad 10 format, with version guards that give exit 2.
3. **Rule modules.**
   - `rules_sch.py`: one function per rule SQ-01 to SQ-10.
   - `rules_pcb.py`: RQ-01 to RQ-07.
   - `rules_dq.py`: DQ-01, 02, 03, 05, 06.
   - `lint_dru.py`: linter for `.kicad_dru` files.
   - `drc_strict.py`: DQ-04, a runner that calls `kicad-cli pcb drc` with the strict rule file on a temp copy of the board.
4. **Drivers.**
   - `findings.py`: Finding, Waiver and `apply_waivers`.
   - `gate.py`: runs the file-only rules, prints one line per rule, and writes a JSON report with SHA-256 of each input.
   - `ci_hw.sh`: for board-p1 only, runs `kicad-cli sch export netlist`, then `gate.py --netlist`, then `drc_strict.py`. Both are blocking.

### Cross-cutting design rules
- **Independence.** `scripts/hwq/` imports nothing from `hw/` or the generators. A test greps for this. This follows the guardrails: the checker must not share code or tables with the generator.
- **Exit codes.** 0 pass, 1 at least one finding, 2 not run. A missing or unreadable input is never a pass. A `NOT RUN` rule makes the exit 2 unless `--only` limits the groups.
- **Waivers.** A waiver is a policy entry `{rule, where, dev, reason}`. The `dev` must exist in `deviations.md`. Waived findings are printed and counted. This plan adds none, and only the owner may add one.
- **Net model validated against KiCad.** The Python net model reportedly matched `full-r58.net` (78 of 78 node sets). That comparison is kept as a test and is the base for the net-based checks.
- **Proxies.** Where the review was visual (F3, F6), the rules measure proxies: text overlap, hidden labels, width changes, angles. The standard keeps human review of rendered pictures as section 5.

### Rule families (IDs, with number labels and a check per rule)

| Family | Rules |
|---|---|
| Schematic (SQ) | **SQ-01** `Function` field on every part (20 to 80 chars; visible for protection, pull, series and DNP parts; protection parts cite an ID). **SQ-02** power-symbol values visible except on ground. **SQ-03** rail source pin typed `power_out`, then no `PWR_FLAG`. **SQ-04** nets with 3 or more pins are named. **SQ-05** function-block frames with a title and a `Function:` note, at most 40 parts each. **SQ-06** legibility: font at least 1.27 mm, no text/body overlaps, no wire through a foreign body. **SQ-07** one pull resistor per node per rail. **SQ-08** one multi-channel ESD array per connector's signal lines. **SQ-09** an ESD/TVS part must reach a listed connector pad or a listed exposed net. **SQ-10** debug and strap pin policy, with the message naming the unused GPIOs. |
| Routing (RQ) | **RQ-01** width continuity (neck-down at most 0.6 mm ending in a pad). **RQ-02** 45-degree grid (jog at most 0.3 mm). **RQ-03** no hairpin below 90 degrees. **RQ-04** no collinear fragmentation. **RQ-05** detour ratio at most 1.5 above 3 mm. **RQ-06** diff-pair skew at most 0.5 mm, same via count and layers. **RQ-07** protection part within 10 mm pad to pad of the connector pad. |
| Settings/DRC (DQ) | **DQ-01** all ERC/DRC severities in `.kicad_pro` are `error`. **DQ-02** `.kicad_pro` minima not below the floors. **DQ-03** `.kicad_dru` exists, parses and meets the floors. **DQ-04** strict DRC with `strict.kicad_dru`; needs `kicad-cli`; NOT RUN until the S6 canary proves the file loads. **DQ-05** waiver ceilings in `known-open-violations.json` not above the observed counts in the newest stored DRC report. **DQ-06** layer count equals the policy value, and a stored two-layer trial for the same board profile exists. |

The floors table has 11 entries, for example via diameter 0.6, annular ring 0.15, hole-to-hole 0.45, silk clearance 0.15, text height 1.0.

### Finding-to-rule mapping and expected baseline

Every finding is expected to FAIL on the stored board (rule IDs in the table below):

| Finding | Rule |
|---|---|
| F1 | SQ-03 |
| F2 | SQ-08 |
| F3 | SQ-05, SQ-06, SQ-01 |
| F4 | SQ-09 |
| F5 | SQ-10 |
| F6 | RQ-01 to RQ-04, RQ-06 |
| F7 | SQ-02 |
| F8 | SQ-07 |
| F9 | DQ-06 |
| overarching | SQ-01, SQ-04, DQ-01 to DQ-05 |

### Build order and gates (S0 to S7)
- **S0** records: standard, plan, guardrails section 8, `design-hw.md` section 7, HW-009 text, TC-209 text, skills, CHANGELOG. Gate: `check_traceability.py` passes and RV-023 passes 1 to 3 are recorded.
- **S1** parser and models.
- **S2** schematic rules, thresholds, policy.
- **S3** routing rules.
- **S4** DQ rules, linter, strict rule file, strict DRC runner.
- **S5** gate command and CI wiring.
- **S6** canary board; not in this change.
- **S7** baseline report with counts per rule and a not-run list.

Each step is test-first and reverts alone. Rollback is deleting `scripts/hwq/` and the tests, reverting the edited docs and the `ci_hw.sh` change. No board or generator file is touched.

### Test strategy
- Per rule: one passing and one failing synthetic fixture. Parsers are unit-tested, including pin transforms and `hide` forms.
- Integration tests on the stored files: the netlist equality and 0 dangling track ends.
- A fake `kicad-cli` shell script tests the DRC runner exit codes.
- Not run, and to be stated plainly in the baseline report: real KiCad ERC and DRC, the strict rule file inside KiCad, the live `kicad-cli` netlist cross-check, visual review of rendered sheets, and JLCPCB DFM.

### Records touched
HW-009 (new Draft text), HW-006, HW-008 and HW-010 (read), ADR-0020 (read), TC-209 (procedure written), RV-023 (new). SQ, RQ and DQ are not tracked IDs.

## 4. State of the repository versus the plan
- `git status` shows only two new files: the plan and `docs/standards/hw-quality-rules.md`. Everything else is not done yet:
  - `scripts/hwq/` does not exist.
  - `docs/reviews/RV-023-...` does not exist (this pass is its pass 1).
  - TC-209 still reads "Procedure: TBD".
  - HW-009 still has its old text.
  - The guardrails file ends at section 7, so there is no section 8.
  - `design-hw.md` section 7 is unchanged.
- `docs/journal/` has no entry dated 2026-11-30.
- `pcb_quality.py`, `kicad_strict.py` and `known-open-violations.json` exist as described.

## 5. What I could not understand or reconcile

These are comprehension gaps, not review verdicts.

**Ambiguous or unspecified in the text**
1. **The owner instruction of 2026-11-30.** It is quoted ("update DRC and quality rules to be much stricter") but not stored in the journal. A2 says tooling implementation starts on it. I cannot tell whether it also covers writing the standard. I also do not see which Approved requirement the implementation traces to, since HW-009 is Draft and no ID is created.
2. **Dangling cross-reference.** Section 1 "Out of scope" says changing the waiver, project and rule files under `hw/` is "a board revision with its own plan; section 7 question 1". Question 1 is about CI being blocking or advisory. The revision questions are 2 and 3. I do not know which question is meant.
3. **Who signs the policy file.**
   - The guardrails require expected values from a human-signed source.
   - The plan says `busy-light-p1.json` is "written from the measurements of section 2 and the standard", and risk 6 only calls it a protected path.
   - I cannot tell whether the owner signs it, and when.
4. **DQ-04 baseline status.**
   - The mapping table says the overarching row covers "DQ-01 to DQ-05 FAIL".
   - The standard says DQ-04 is NOT RUN until S6, and `gate.py` does not run it (only `drc_strict.py` does).
   - I cannot tell what S7 reports for DQ-04.
   - Likewise, S5 makes `drc_strict.py` a blocking CI step with an unproven rule file. I cannot tell what CI does when DQ-04 is NOT RUN.
5. **`--only` wording.** "Makes the exit code 2 unless the caller passed `--only` for the other groups" is unclear. I read it as: a NOT RUN rule inside an excluded group is ignored. Also, SQ-05 reports NOT RUN whenever `sheets > 1`, so a hierarchical design would always exit 2 at the gate.
6. **`where` keys for waivers.** `where` is defined only for RQ-01 (`net@x,y`). For SQ-01, SQ-04, SQ-05, DQ-xx and others it is not stated, so I cannot tell how a waiver would match.
7. **Profile names.** "Profile" appears as the waiver profile (`stitched-4l`, used by `--profile` and `drc_strict.py`) and as the board profile for DQ-06 evidence (the P1 or `r58` profile). I cannot tell whether these are one string or two.
8. **ADR for DQ-06.** The policy names an ADR. ADR-0020 is Proposed and plan 11 says a new ADR (ADR-0028) supersedes it. Which ADR the policy cites is not given.
9. **DQ-05 "newest stored DRC report".** The plan does not say how newest is decided (file name `drc_pass3.json` or mtime). It also does not say how waiver entries with `refs` or `refs_any` are handled.
10. **SQ-06 geometry.**
    - "Shrunk by 0.1 mm" is unclear: per side or in total?
    - The text-width estimate (`0.6 * size * len`) does not say how rotated text, multi-line notes or mirrored text are treated.
11. **RQ-07 pairing.** When one footprint has several pads on connector nets (the USBLC6 array on D+ and D-), the rule does not say whether every pair must meet 10 mm or only one. The measured 4.0, 5.0, 8.5 and 7.8 mm distances are centre to centre, while the rule is pad to pad. The mapping table gives no expected result for RQ-05 or RQ-07.
12. **SQ-03 baseline.** The expected result cites only U7.6 and U8.5 typed `passive`. The stored schematic has 8 `PWR_FLAG`s, which I confirmed. I cannot tell which of the other flags (VBUS_IC, VBUS, GND, VDD_U1, U14, U15) the new rule would also flag.
13. **Plan 11 versus SQ-07.**
    - Plan 11 C1 deliberately adds R28 (100 k) in parallel with the R1 100 k pull-up.
    - SQ-07 flags two resistors from one net to the same rail.
    - Plan 12 does not mention this, and risk 7 says only that the order of plan 11 and the findings is open.
    - I cannot tell whether a waiver (`DEV-nnn`) is intended.
14. **Test inventory placement.** Section 6 lists `test_hwq_gate.py`, `test_hwq_thresholds.py` and `test_hwq_independence.py`. No S-step file column names them. S2 mentions the standard-versus-thresholds test only in the gate column.

**Numbers I could not reproduce** (cheap checks only, on the stored files)
15. **Severity count.**
    - The plan says 30 DRC severities `warning` plus 4 ERC, so 34. DQ test text says "assert the 34 severities".
    - In `busy_light_spike.kicad_pro` I count 29 DRC `warning` entries (62 total, 33 `error`) plus 4 ERC `warning`, so 33. `"warning"` occurs 33 times in the file.
16. **Part count.** The listed classes (49 C, 36 LED, 30 R, 7 test points, 4 TVS, 3 zener, 14 ICs, 1 connector, 1 switch) sum to 145, not the stated 144. Maybe one class overlaps, but the text does not say.

**Matched my checks**
- The six `.kicad_pro` minima below the floors: via diameter, annular ring, hole-to-hole, silk clearance, text height and text thickness.
- The `.kicad_dru` values and `drc_pass3.json` counts (`courtyards_overlap` 4, `items_not_allowed` 1).
- The waiver ceilings of 14, 1, 93, 16 and 0.
- 8 `PWR_FLAG`s, 0 top-level rectangles (the 22 found are inside `lib_symbols`), 18 text notes, no `Function` field, 0 hierarchical sheets.
- File versions 20231120 and 20260206.
- Via ring (0.6 - 0.3) / 2 = 0.15.
- `full-r58.net` exists.

## 6. Files read
- `docs/plans/12-stricter-hw-quality-gate.md`, `docs/standards/hw-quality-rules.md`, `docs/process/hw-generated-design-guardrails.md`.
- `docs/standards/design-hw.md`, `docs/standards/deviations.md` (head), `docs/process/planning-egm.md`, `docs/process/README.md` (head).
- `docs/requirements/hw.md` (HW-006 to HW-010), `docs/verification/test-cases-hw-mech.md` (TC-209), `docs/decisions/ADR-0020-pcb-fab-rules-and-inner-layer-use.md`, ADR-0012 (outline), plan 11 (head and tables).
- `scripts/ci_hw.sh`, `scripts/tests/test_ci_hw_script.py` (head), `pyproject.toml` (head).
- `hw/kicad/spike-gate/known-open-violations.json`, `hw/kicad/spike-gate/src/pcb_quality.py` and `kicad_strict.py` (heads).
- `hw/kicad/spike-gate/board-p1/` (`.kicad_pro`, `.kicad_dru`, `drc_pass3.json`, headers of `.kicad_sch` and `.kicad_pcb`).
- `.claude/skills/pcb-route-and-gate/SKILL.md` (head), and the section outline of `docs/verification/reports/spike-pcb-placement-routing.md`.
