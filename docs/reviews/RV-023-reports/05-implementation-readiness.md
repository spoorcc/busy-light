# RV-023 raw report: implementation readiness (Draft 2)

- **Subject:** `docs/plans/12-stricter-hw-quality-gate.md` (Draft 2), `docs/standards/hw-quality-rules.md`, HW-019, TC-218, ADR-0029, `scripts/hwq/`, `scripts/ci_hw.sh`.
- **Source:** final report of subagent `abc8dd70c8af32768`, delivered 2026-12-02, stored unedited below the rule (line breaks kept). Model output of an AI reviewer; no human has read it. Not a statement of the owner.
- **Resolution:** see `docs/reviews/RV-023-plan-12-quality-gate-goldfish.md`, section "Pass 3".

---

**Verdict: NO-GO for "the owner can review and approve this set" as it stands.** Six blocking gaps, all cheap to fix, mostly text. The measurements, rule mapping and code match the files. Four documents contradict each other or the code, the CI claim "report-only, stays green" has one hole, and the owner questions lack recommendations.

I ran these read-only: gate on board-p1 with `full-r58.net`, `pytest -k hwq`, the full `pytest scripts`, ruff, mypy (cache in scratchpad), traceability, docs-style, license-map, `reuse lint`, scratch-policy probes, and a bash simulation of the ci_hw block.

## Blocking gaps

**B1. Baseline contradicts itself on the policy hash.**
- `hw-quality-gate-baseline-2026-11-30.md:40` lists policy `431093605d90`.
- The gate prints `105ff317c9b8e2be`, and `sha256sum` agrees. Baseline line 51 gives that value too.
- The policy hash is the thing the owner approves (HW-019 AC5).
- Fix: correct line 40. Also record the sha256 of `thresholds.py` and `strict.kicad_dru`.

**B2. HW-019 AC4/AC5 and the plan's "SHA-256 of every input" cannot be met as written.**
- The gate JSON (`gate.py:248-261`) hashes 8 files.
- It does not hash `deviations.md`, which decides waiver validity. It does not hash the DQ-06 evidence file, `strict.kicad_dru` or `thresholds.py`. Only the threshold values are dumped.
- `drc_strict.py --out` (`drc_strict.py:132-133`) is the raw KiCad report with no hashes.
- TC-218 step 4 stores only step 2's JSON, which differs from AC4 ("both commands").
- AC5 says "the policy hash is recorded" but not where, or against what it is compared.
- Fix: reword AC4/AC5 to what exists, or add the hashes to the JSON. Name the record that holds the approved hash.

**B3. S0 and Q7 do not say exactly what the owner approves or where it is recorded (plan:147, :236).**
- Q7 omits `strict.kicad_dru`, although plan A7 and HW-019 AC5 include it. It also omits ADR-0029 (handled in Q5) and TC-218.
- "A journal file" has no name or format.
- Nothing is committed, so only a sha256 can identify "the approved policy".
- Fix: list the artifacts with hashes and name the journal file. State that the assistant sets the `Status:` lines on the owner's word.

**B4. Owner questions have no recommendation (plan:231-236), against CLAUDE.md rule 2.**
- Only Q1 has one.
- Q2 (F2, F4, F5, F8, F9) lists options only. Q3, Q4, Q5 and Q7 have none either. Q6 has only an implicit one.
- Q4 gives no consequence table. The standard says "fab plus 20 %" is a design target, but the plan does not show what it would do. For example, hole-to-hole 0.45 plus 20 % would fail the stored J1 gap of 0.45.
- Fix: add a recommended option with a one-line reason to each question, and a floor table (fab value, fab + 20 %, stored value, stored board pass or fail).

**B5. CI wiring can turn the job red and misreport the exit code.**
- `ci_hw.sh:59`: `kicad-cli sch export netlist` is not guarded under `set -euo pipefail` (`:7`).
  - If it fails, the script aborts and the job goes red. This is the first live run of that command, and `--format kicadsexpr` is unverified.
  - This contradicts plan §5 ("no step aborts the script") and §8 ("CI stays green").
  - `test_ci_hw_script.py` only checks that `|| hwq_rc=$?` exists.
- `ci_hw.sh:71-73`: `hwq_rc` is overwritten by `drc_rc` before the message prints.
  - My simulation with gate exit 1 and `drc_strict.py` exit 2 printed "gate.py 2 or drc_strict.py 2" and set `hwq_total=2`.
  - On the stored board a clean-but-unproven strict DRC exits 2, so the log would claim gate exit 2 although the gate exits 1. This breaks "a finding outranks NOT RUN" (standard §6).
- Fix: guard the export, and keep separate gate and strict-DRC codes.

**B6. RV-023:12 claims something the standard does not say.**
- It says "the shrink value is stated as per side in the standard". It is not (standard lines 31 and 137-138).
- The code shrinks each box on every side (`sch.py:56-65`).
- Fix: state that in the standard, or drop the claim.
- RV-023 Pass 3 is still "Pending". This report goes in as `05-implementation-readiness.md`, and the Pass 3 section needs updating.

## Non-blocking gaps

1. **Stale policy names pass silently at run time.**
   - A policy with a nonexistent diff-pair net gives RQ-06 PASS.
   - RQ-07 passes when `connectors` match nothing or `protection_refs` is empty (`rules_pcb.py:197-245`).
   - I confirmed both with scratch policies.
   - `test_stored_policy_names_things_that_exist_in_the_stored_schematic` catches this for the stored P1 files only.
   - Fix: add a NOT RUN for unmatched names, or name the gap in plan risk 6/7.
2. **HW-019 wording.**
   - "Released" does not say from which revision it applies (plan Q3).
   - Parents SYS-020 (USB power, Approved) and SYS-022 (Draft) are weak.
   - AC bundles one-off tool qualification (the canary) with per-revision evidence.
   - HW-018 is skipped with no note, although plan 11 reserves it. Plan 12 notes ADR-0028 but not HW-018.
3. **S6 is an outline.**
   - It has no pass criterion per canary item. The workflow edit and the canary test location are not in the files list.
   - `LOAD_PROVEN` is a static constant (`drc_strict.py:40`). A later KiCad image bump cannot flip it back.
   - Nothing says who approves the flip.
   - It does not say whether S6 lifts the mirrored-symbol refusal in `sch.py`, or adds a KiCad-10-saved schematic fixture.
   - Guardrails §7 still lists "does `kicad-cli` exit non-zero on a bad rule file" as unverified.
4. **Over-statements.**
   - "Five findings touch Approved or Accepted text" (baseline §4.5, journal, CHANGELOG) is inaccurate. HW-007 is Draft, and ADR-0020 is Proposed with an owner answer recorded as "not an acceptance".
   - Plan:91 and standard:133 give the B.SilkS identification text as 0.12 mm thick. I measured 0.8 mm high and 0.15 mm thick. Height fails the floor and thickness passes.
5. **Stale comments in code.**
   - `policy.py:5` says "human-owned (protected path)", which contradicts plan A7, risk 6 and guardrails §8.
   - `gate.py:13` and `test_ci_hw_script.py:84` say HW-009 where HW-019 is meant.
6. **Evidence claims.**
   - Baseline §3 cites a mutation run with no stored evidence (rule 11).
   - Plan:74 says "S7 stores the gate output", but the baseline stores only a table and says the JSON is not stored.
7. **Undocumented behaviour.**
   - Hard-coded values are in neither `thresholds.py` nor the standard:
     - `PIN_TOUCH_MM`, `SAMPLE_STEP_MM`, `ON_WIRE_TOL`, `KEY_SCALE` and `WIDTH_EPS`;
     - the name regexes for protection parts (`rules_sch.py:19-20`);
     - the `TP*`, `SW*` and `R*` prefix heuristics.
   - A part such as an SRV05-4 would not be recognised as ESD.
   - DQ-03 also fails unknown constraints, unnamed rules and missing units, which the standard does not state.
   - DQ-06 requires evidence only when there are more than 2 layers.
   - `--root` defaults to the current directory, so DQ-06 misreports when run from elsewhere.
8. **Small mismatches.**
   - The plan §5 contract says `Label(..., angle)`, but the field is `rot`.
   - `design-hw.md` now allows hierarchical sheets, but the gate refuses any schematic with a `sheet`, so every SQ rule goes NOT RUN.
   - Q1 says "blocking in one line", but `test_ci_hw_script.py:94-96` forbids the switch in workflows. The "ratchet" option is undesigned.
   - `regulatory-check` was not run (plan:242). No DEV records "code written before approval", although DEV-008 is a precedent.
   - `full-r58.net` is an Eeschema 10.0.8 export of a temporary generator schematic (2026-11-29). It matches the stored P1 schematic 78 of 78, but it is not a live export of the stored file. The baseline says this.

## Confirmed correct

**Plan §2 measurements** all reproduced:
- 379 symbols, of which 144 parts (49/36/30/7/4/3/13/1/1) and 235 power symbols and flags.
- Power-symbol visibility: 94 of the `+5V` glyph with 80 hidden, 3 of 12 `+3V3` hidden, 110 of 121 GND hidden, 83 hidden on non-ground rails.
- 8 flags on the listed nets, U7.6 and U8.5 typed `passive`, 0 frames, 18 notes.
- 91 netlist nets (13 single-node, 46 auto-named, 3 of those with 3 or more nodes).
- 78 model node sets equal to the netlist, with no name differences.
- 1746 segments and 223 vias (0.6/0.3).
- RQ-01 13 (14 without the neck rule), RQ-02 64 (275 at any length, longest 1.6 mm at 22.5 degrees), RQ-03 38 (37 at pad or via), RQ-04 15, RQ-05 1 (1.53), 647 segments under 0.2 mm.
- VBUS widths 0.15/0.2/0.45/0.6.
- USB pair: D+ 47.7 mm with 3 vias, D- 43.0 mm with 5, skew 4.71 mm (3.72 mm over the U6-to-U9 nets only).
- Protection distances 4.0/5.0/8.5/7.8 mm from the J1 origin, 6.97 mm pad to pad.
- Via-to-via gap 0.467 mm, J1 gap 0.45 mm.
- 10 visible F.SilkS designators at 0.8/0.12, 451 silk strokes at 0.12.
- 909 board properties hidden via the under-property form, and the schematic uses the `effects` form.
- Project settings (29 + 4 warnings, six loose minima) and waiver ceilings 14/16/93 against 4/0/0.

**Gate output and tests:**
- The gate gives 21 FAIL and 2 PASS (SQ-00, RQ-07), exit 1. Every per-rule count matches plan §4 and baseline §1.
- `pytest -k hwq` gives 239 passed, `test_ci_hw_script.py` 9 passed, full `pytest scripts` 478 passed.
- ruff check, ruff format, mypy (55 files), `check_traceability` (291 items, 0 errors), `check_docs_style`, `check_license_map` and `reuse lint` all pass.
- The gate runs in 0.94 s.

**Standard against code:**
- The 19 `Thresholds` fields plus 11 floors equal the standard in both directions, `ACUTE_TOL_DEG` included (`test_hwq_thresholds.py`).
- The rule IDs match (SQ-00 to SQ-10, RQ-01 to RQ-07, DQ-01 to DQ-06).
- The constraint-to-floor map (11 entries) matches `lint_dru.py`.
- The guardrails section 3 fab values cited by the standard match (0.45, 0.28, 0.18/0.25, 0.15, 1.0).

**Requirements and records:**
- HW-009 and TC-209 are untouched. `git diff HEAD` on `hw.md` and `test-cases-hw-mech.md` only appends HW-019 and TC-218. HW-019 and TC-218 cross-reference each other and the IDs resolve.
- The DEV register matches the plan: DEV-002/003/004 have no Status line, DEV-009 is Withdrawn, DEV-005/007/008 are approved.
- Item 6: no company or person is named as the reviewer in `docs/`, `scripts/`, `.claude/`, `CHANGELOG.md` or the RV-023 raw reports. The only disclosure is "remarks in Dutch" (plan:13, journal:3), plus the owner's name in the owner role.

**CI:**
- Apart from B5, report-only holds: the `|| rc=$?` captures and the `hwq_total` and `HWQ_BLOCKING` logic work under `set -e` in my simulation.
- No workflow sets `HWQ_BLOCKING`, and `hw-reports` uploads with `if: always()`.

**Honesty:** the A1 and baseline §5 not-run lists are accurate: no KiCad, no strict DRC, no live netlist, no render, no DFM.

## Not checked
- Anything needing KiCad (live `kicad-cli` flags, whether the strict rule file loads, `pcbnew`).
- The Dutch review itself, workflow execution on GitHub, rendered pictures.
- Whether the guardrails §1 row 7 20 % rule conflicts with the floors beyond what the standard already admits.
- The raw RV-023 reports, plan 09 and HW-011 text, and every test body.
- Anything about commits, since nothing is committed.
