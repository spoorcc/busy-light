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
1. **Comprehension goldfish: done.** It understood the intent. Its open points are fixed in the plan (SQ-06 split into SQ-06 and SQ-06b, `RENDER_RULES` registry with a fifth argument, `value_hidden_classes` matching, policy schema stays 1 because plan 14 owns the bump to 2, S0 split into a/b/c, fail-closed ERC keys, HW-022 wording, thresholds approved at S6 after the S5 baseline). Raw report was not saved.
2. **Antagonistic goldfish: three started (failure modes; testability and audit; integration and dependencies), results not seen when this note was written.** If they are lost, rerun them with the lenses above, save the raw reports in `docs/reviews/RV-026-reports/` (as RV-024-reports), resolve each finding in the plan.
3. **Implementation-readiness goldfish: not started.** Then write `docs/reviews/RV-026-...md` from `docs/templates/review-record.md` and link it from the plan.

## Next steps in order
1. Finish steps 2 and 3 of the EGM review above; update plan 16 and set its status line.
2. The owner answers plan 16 section 7 questions 1 to 5 and approves HW-022 and the `value_hidden_classes` list (S0a). Only the owner sets `Approved`.
3. S0b: a CI canary step renders the synthetic fixture and the stored schematic to SVG and uploads it. **Nothing under `scripts/hwq/` is built before S0 closes** (the SVG structure in plan 16 section 4 is a hypothesis).
4. Plan 15 (scripted pre-routing) and plan 17 (schematic generator and owner content to reach zero) are not drafted.

## Found, not fixed
- ID clashes that predate this work: HW-020 and HW-021 are used by `docs/plans/13-annex-requirement-drafts.md` (current limit) and HW-020 also by `docs/requirements/hw.md` (route lint, plan 14); ADR-0030 is reserved by plans 13 and 14. Plan 16 uses HW-022, TC-319, ADR-0031 and RV-026. The owner resolves the clash.
- `hw-quality-rules.md` DQ-01 already fails on the four `warning` ERC keys of the stored `.kicad_pro`; SQ-17 would double-report them (accepted, plan 16 R8).

## Not done, not claimed
Nothing ran in KiCad (no `kicad-cli` in the container): no ERC, no SVG export, no render. No code was written. The thresholds (0.25 mm gaps, 5 mm margin, 1.27 mm grid) are proposals with no measurement behind them yet.
