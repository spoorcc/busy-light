# Owner decisions of 2026-12-04: plan 13 questions 11 and 12 (recorded by the assistant)

Context: the owner chose "Gate-less rev 8" as the scope of the schematic and board remake. The assistant wrote ADR-0030 as `Proposed`, then asked Q11 and Q12 of plan 13 together (the suggested next step of `2026-12-04-handoff-plan-13-s0a-datasheet.md`). This note is **not** an approval of any document and changes no Approved requirement, ADR or risk. Only the owner sets `Approved` or `Accepted`.

| # | Question | Owner answer | Assistant's note |
|---|----------|--------------|------------------|
| 11 | Level display on a default source (SYS-032, Approved, Must) | **B: keep the per-frame limiter in level mode.** Lit LEDs may dim as the arc grows; SYS-032 "fully" is reworded. | The assistant had recommended A (fixed scale through the reference frame). Consequence the owner was told: B is the least code and the worst visible artefact; an Approved Must is met only by rewording it. At DEFAULT the limiter lights about 3.9 single-colour LEDs at full with no dark current. |
| 12 | U7 limit bracket in HW-020 | **W: widen to [1.45] to [1.72] A** (assistant's recommendation). | Margins for the AT or MCT class become 28 mA and 33 mA (1.9 %). The Yageo RT class (1466 to 1701 mA) and a 1 % part with 100 ppm/K (1461 to 1705 mA) now fall inside. HW-020 keeps "0.1 %, at most 50 ppm/K". The maximum is 3.44 times the 500 mA default and 14.7 % above 1.5 A. |

## What the assistant applied (docs only; no `sw/`, `hw/` or `mech/` file changed)
- **Plan 13 and its annex:** Q11 and Q12 marked answered; every `[1.47]` and `[1.70]` of the bracket became `[1.45]` and `[1.72]`; "3.4 times" became "3.44 times", "13 % above 1.5 A" (maximum) became "14.7 % above 1.5 A"; the "pending Q11" and "pending Q12" markers were resolved; annex A.2a carries option B for SYS-032.
- **ADR-0030:** the same bracket figures.
- **Not rewritten:** RV-024 and its raw reports (a review record quotes the text it read; rewriting it would falsify it). Old journal notes keep the old figures as history.
- **The design values did not change:** 16.2 kohm, 0.1 %, at most 50 ppm/K; limit 1481 to 1684 mA without drift and 1478 to 1687 mA with 0.15 % drift. "About 1.7 A" in running text is the design value and was left.

## Decided by the assistant under the owner's rule (least complex option that keeps the product correct), for the owner to reverse
- **HW-020 does not name a drift class.** With W the RT class fits, so the AT or MCT class is the design basis in the S1 analysis, not a requirement. The S1 script still reports both margins.
- **`led_out_set_reference` stays in the plan as an optional function.** Under B the level display does not call it. SYS-002 (pulse) and SYS-018 (rotation) may still use it. Dropping it is possible and removes code from the safety path; the owner has not been asked.

## Still open for plan 13 (unchanged)
Regulatory check R1 to R6 (R1 and R2 need EN 62368-1 and USB-IF texts that are not in the repository, so outcome (c) of plan section 7 is the likely result and needs the owner's dated note); TPS2553 datasheet read; stock of a 16.2 kohm 0.1 % part; second readiness pass; Q10 (approval by file and SHA-256). The owner has not read Draft 3.
