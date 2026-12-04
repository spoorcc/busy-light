# Hand-off 2026-12-04: strict schematic lint, plan 16 in Draft 1 (goldfish review under way)

Branch `ccr-fff92b31-b7kqlu`. The owner said the external review found a sloppy schematic (overlapping and missing text) and asked for much stricter rules enforced by deterministic linting. This note is **not** an approval and changes no requirement, ADR or risk.

## What exists now (all Draft, nothing Approved)
| File | Content |
|------|---------|
| `docs/plans/16-strict-schematic-lint.md` | Plan 16 Draft 1: lint of the SVG that pinned KiCad renders in CI; rules SQ-00b, SQ-11 to SQ-17 (SQ-06b split from SQ-06); blocking `sch` group at zero; steps S0a to S6; tests; risks R1 to R9; owner questions 1 to 5 |
| `docs/requirements/hw.md` | HW-022 Schematic conforms to the strict schematic lint (Draft) |
| `docs/verification/test-cases-hw-mech.md` | TC-319 Strict schematic lint (Draft, not run) |

No code, schematic, generator, policy, threshold or workflow was changed. `python3 -I scripts/check_traceability.py`: 295 items, 0 errors, 0 warnings.

## Owner decisions of 2026-12-04 (interview, recorded in plan 16 header)
- Geometry: lint the KiCad SVG rendered in CI (option D), not a calibrated estimator.
- Enforcement: **blocking at zero now**, no ratchet. Open only: merge order (plan 16 question 2; recommendation: merge the wiring together with plan 17).
- Scope: text and symbol overlap, missing text, sheet layout hygiene, ERC key lock (E1).
- Value text may be hidden for listed classes only (policy `value_hidden_classes`; proposal: 36 LED cells and their 36 capacitors, each with a note in the frame that states the value).

## Measured before drafting (scratch probe on the stored schematic, not stored)
Gate on `board-p1/busy_light_spike.kicad_sch`, `--only sch`: SQ-01 144, SQ-02 83, SQ-03 2, SQ-04 3, SQ-05 144, SQ-06 16, SQ-07 2, SQ-08 1, SQ-09 1, SQ-10 2; SQ-00 NOT RUN (no netlist). Not caught by any rule: 5 field texts over a foreign body (`C5.Value`/U8, `TP6.Reference` and `TP6.Value`/R16, `TP6.Value`/R17, `U6.Value`/R26); 3 field or note texts over a wire (`C5.Reference`, `R17.Value`, note at 305,78); 72 real parts with hidden Value (C and D prefixes). The loader keeps pin number and name but no pin-text position or hide flags. The 0.6 text-width factor was never compared with a render (unverified; no `kicad-cli` here).

## EGM review state (RV-026 reserved, record not written)
1. **Comprehension goldfish: done.** It understood the intent. Its open points are fixed in the plan (SQ-06 split into SQ-06 and SQ-06b, `RENDER_RULES` registry with a fifth argument, `value_hidden_classes` matching, policy schema stays 1, S0 split into a/b/c, fail-closed ERC keys, HW-022 wording, thresholds approved at S6 after the S5 baseline). Raw report was not saved.
2. **Antagonistic goldfish, lens testability and audit: done, 21 findings, raw report saved** in `docs/reviews/RV-026-reports/03-antagonistic-testability-and-audit.md` (2 blockers, 6 high). **Not yet resolved in the plan.**
3. **Antagonistic goldfish, lens integration and dependencies: done, 24 findings, raw report saved** in `docs/reviews/RV-026-reports/04-antagonistic-integration-and-dependencies.md` (8 high). **Not yet resolved in the plan.**
4. **Antagonistic goldfish, lens failure modes: still running when this note was written; its result is lost if the session is cleared.** Rerun it with the same lens (prompt = plan path plus lens only) and save it as `02-antagonistic-failure-modes.md`.
5. **Implementation-readiness goldfish: not started.** Run it after the plan is redrafted. Then write `docs/reviews/RV-026-...md` from `docs/templates/review-record.md`, with each finding resolved or rejected in writing, and link it from the plan.

## Elephant triage of the two saved reports (not applied to the plan yet; verify each claim before changing the plan)
Checked against the repo and **true**: `pcb_finish.py` lines 19 to 24 hold a pcbnew measurement of KiCad 10.0.8 text boxes (0.94 to 1.05 of the height per character, box height 1.70), so the plan's "unverified, 0.6 may be low" framing is outdated; `drc_severity_keys.txt` says KiCad 10.0.8, the plan's 10.0.6 came from the research note's `master` reading; plan 14 line 101 reserves SQ-11 (library pin-type lint) and the 59-key ERC extension (I2), which clash with plan 16's SQ-11 and SQ-17.

Findings I would accept (fix the plan before S0a):
- **Run modes contradict HW-019 AC1** (03 #1, 04 F3): use one gate call with `--svg` and no `--only`; define a SKIPPED status or drop the SQ-06b skip; add a blocking option for the `sch` group; amend HW-019 AC1 and standard section 6 in the same change.
- **Pin text cannot be matched** (03 #2, 04 F9): the loader reads no pin hide flags, offsets or library `text` items (the 36 LED symbols carry a graphic text "RGB"); extend the loader and match by position.
- **Define the text box** in the standard; cross-check it against the `pcb_finish.py` numbers; the 5, 3 and 72 probe counts are floors (03 #3, #17, 04 F24).
- **ID clashes with plan 14**: SQ-11 and the ERC key lock; decide which plan owns E1 (03 #19, 04 F2).
- **Withdraw the Q2 recommendation** to merge the wiring together with plan 17: it breaks the guardrail that a generator and a checker do not change together (04 F6). Alternatives: flip blocking after plan 17 lands, or a ratchet (plan 14 Q6 recommends one).
- **Blocking scope** includes plan 12 rules and a policy that are still unapproved, and SQ-00 needs the netlist export that never ran live (plan 12 S6); make plan 12 approval and the S6 canary preconditions (04 F1, F4).
- **Plans 11 and 13 change the schematic** (13 removes R2, R3, R18, R19, R14, R15; 144 parts become 124) and plan 16 names neither (04 F7).
- **SQ-17 has no interface** (needs `pro`); A3's independence claim is wrong for generator-written `.kicad_pro`; the key list needs the owner's signature (03 #7, 04 F12).
- **SQ-15 and SQ-16 clauses cannot fire** in the loader's union-find net model (a touching label or wire joins the net); restate each as a predicate that can fail; power symbols vs labels in SQ-15 (03 #4, 04 F13).
- **`value_hidden_classes`** by `lib_id` plus prefix also hides 13 visible capacitors; use an explicit reference list and a token-bounded value (03 #10, 04 F14).
- **Image digest** cannot be recorded by the gate; pass it from the workflow or record `kicad-cli version` (03 #6, 04 F15).
- **S0b needs numeric go/no-go criteria**; the DTD rule must tolerate the standard external DOCTYPE; record the page transform, justification mapping, theme, pen width (03 #5, 04 F10, F11, F20, F23).
- **Existing tests that change** (`test_hwq_gate.py`, `test_hwq_rules_sch.py` `range(1, 11)`, `test_hwq_thresholds.py`, `test_ci_hw_script.py`), and which CI job runs the KiCad-dependent tests (03 #8, 04 F8); A6 and S5 must cover every rule (04 F18); records: CHANGELOG, standard section 6, guardrails section 8, a journal file for the owner interview (04 F19, 03 #20).
- Open for the owner: licence and provenance of committed KiCad renders under `scripts/**` (04 F16 d).

## Next steps in order
1. Rerun the failure-modes goldfish, redraft plan 16 against the triage above (verify claims first), run the readiness goldfish, write RV-026, set the plan status line.
2. The owner answers plan 16 section 7 questions 1 to 5 and approves HW-022 and the `value_hidden_classes` list (S0a). Only the owner sets `Approved`.
3. S0b: a CI canary step renders the synthetic fixture and the stored schematic to SVG and uploads it. **Nothing under `scripts/hwq/` is built before S0 closes** (the SVG structure in plan 16 section 4 is a hypothesis).
4. Plan 15 (scripted pre-routing) and plan 17 (schematic generator and owner content to reach zero) are not drafted.

## Found, not fixed
- ID clashes that predate this work: HW-020 and HW-021 are used by `docs/plans/13-annex-requirement-drafts.md` (current limit) and HW-020 also by `docs/requirements/hw.md` (route lint, plan 14); ADR-0030 is reserved by plans 13 and 14. Plan 16 uses HW-022, TC-319, ADR-0031 and RV-026. The owner resolves the clash.
- `hw-quality-rules.md` DQ-01 already fails on the four `warning` ERC keys of the stored `.kicad_pro`; SQ-17 would double-report them (accepted, plan 16 R8).

## Not done, not claimed
Nothing ran in KiCad (no `kicad-cli` in the container): no ERC, no SVG export, no render. No code was written. The thresholds (0.25 mm gaps, 5 mm margin, 1.27 mm grid) are proposals with no measurement behind them yet.
