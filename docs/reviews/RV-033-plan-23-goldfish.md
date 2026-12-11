# Review Record RV-033

- **Subject:** `docs/plans/23-routing-rule-review-proposal.md`, draft 1 (commit 2d6c5aa) reviewed; draft 2 is the result
- **Type:** Design (a proposal to amend a controlled standard)
- **Date:** 2026-12-11 **Reviewer(s):** four stateless subagents (comprehension; antagonistic: safety and failure modes, testability and audit,
  integration and manufacturability; readiness) **Independent?** no for the author (the assistant wrote the rules, the thresholds and the proposal);
  the reviewers had no conversation context

## Comprehension check
The reviewer's read-back matched the intent (scope: A, B, C; out of scope: RQ-02 to RQ-04, RQ-06, DRC, unconnected items). It listed ten unclear
points (where A's inputs live, how condition 4 works, what "piece" means, the sensitivity table, where C's length comes from, evidence status,
fabricator limits, the tolerance in B, the hash path, source 9). All ten are answered in draft 2 (sections 4 to 8).

## Findings of the three antagonistic reviews and resolutions
Merged by theme; the reviewers' numbering is not kept. "Verified" means the assistant checked the claim in the repository.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | The claim that a narrow piece's electrical safety "has its own check" is wrong: the power check tests DC drop and path connectivity, not temperature or current density (its docstring says so) (verified) | Section 2 states what the power check covers and that no check tests the temperature of a narrow piece | Fixed |
| 2 | Critical | The 0.75 share is circular: the power check chose it to match the router, and the router narrows to 75 % (verified in `pcb_power_check.py`) | Dropped as support. A current-based minimum width (1.5 x the IPC-2221 width for the case current) replaces it | Fixed |
| 3 | Critical | VBUS and VBUS_IC: the class width has 2 % margin at 1.72 A; a 0.4874 mm piece rates 1.42 A (recomputed by two reviewers and by the assistant) | A is withdrawn for VBUS, VBUS_IC and +5V; the open question is stated in section 6 | Fixed |
| 4 | High | A and B conflict with `nominal_width_path` (counted by `pcb_pick`, absent from `ci_hw.sh`) and with HW-017 "as wide as the VBUS path before it" (verified in `pcb_pick.py:46-50` and `docs/requirements/hw.md:288`) | Item B withdrawn (a tolerance on one output changes no verdict); VBUS and VBUS_IC left out of A; the interaction is stated | Fixed |
| 5 | High | Condition 4 (power check passes) repeats condition 2 and `hwq` cannot read the power check | Condition removed; the reason for the +3V3 limit is the current margin, stated in section 5 | Fixed |
| 6 | High | "Length of the piece" is ambiguous; the check measures one segment; a chain of short segments could pass; findings are not pieces | Piece defined as the maximal chain; length summed; `neck_pieces.py` counts pieces and findings separately. The recount changed the effect of draft 1's A from 84 to 60 findings (a real correction) | Fixed |
| 7 | High | Class widths are in the generator (`pcb_rules.NET_WIDTH`); `hwq` may not import it; the stored board has different widths | All new numbers go in the policy and `thresholds.py` (hashed); a test compares the policy with `NET_WIDTH` as text; only +3V3 is in A, so the stored-board widths of VBUS do not matter | Fixed |
| 8 | High | `rules_pcb.py`, where the rule logic sits, is not hash-controlled (verified in `approved-hashes.json`), so logic can change without a hash | Section 6 states this and asks the owner whether it joins the controlled files | Open for the owner |
| 9 | High | The +5V and +3V3 currents are missing or inconsistent (1.0 A case, 1.72 A ring cases, 0.35 A against 0.5 A) | Table in section 4 gives case, current and source per rail; +5V is left out of A; the +5V question is listed as open | Fixed |
| 10 | High | The limits (5 mm, L) are fitted to the 12 boards; "not fitted" was false; the 12 boards are not independent samples | Wording corrected; the 5 mm value is checked on 29 earlier boards (26 of 27 listed-net findings cleared); the per-run table shows the spread; judgement values are labelled | Fixed |
| 11 | High | The evidence is not reproducible: counts come from uncommitted scripts on post-processed copies | `neck_pieces.py` and `detour_excess.py` with tests are committed; data files are in `docs/verification/reports/plan-23-data/`; the text says the counts are on post-processed copies | Fixed |
| 12 | High | C is too wide: the OR rule accepts a ratio of 2.7 on a 3.1 mm net; it applies to every two-pad net; diff-pair nets are not skipped by `rq05_detour`; the reason covers timing only | C limited to a closed policy list of three nets, diff pairs excluded; crosstalk, loop area and ESD are stated as not estimated | Fixed |
| 13 | High | Alternatives are incomplete (class-width change, two-tier width, routing fix) | Section 6 has five options including the source-side changes | Fixed |
| 14 | Medium | Layer assumption: ratings are for outer layers; the rule has no layer condition; the plane shunts only on 4 layers | A restricted to F.Cu and B.Cu; the effect of the plane is stated | Fixed |
| 15 | Medium | Source labels do not match their definitions; sources 3 and 5 are about necks at pads (already allowed); no source gives L; some were snippets only | Labels redefined; sources 3 and 4 separated; "the only source that supports a length rule gives no number"; unused sources dropped | Fixed |
| 16 | Medium | Tests are listed at a coarse level; no per-net, boundary, T-junction or diff-pair test; no run on the stored board | Section 7 lists boundary cases and the regression runs | Fixed (tests for the rule itself are written only after approval) |
| 17 | Medium | Process steps are missing (standard revision, journal row with the hash, CHANGELOG, traceability, ADR note) | Listed in section 7 | Fixed |
| 18 | Medium | No per-run table of what the change achieves | Table in section 5; no board passes | Fixed |
| 19 | Medium | Fabricator limits and etch tolerance for 0.225 mm pieces were not checked | Stated as not checked in section 7 | Open (stated) |
| 20 | Medium | Source 9 (Espressif) is the only primary source for the strap pins and was not read | Marked not read; question 4 asks the owner whether to read it first | Open |
| 21 | Low | The best-board line and the 1 micrometre tolerance text were inexact | Corrected; B withdrawn | Fixed |
| 22 | Low | `ampacity.py` exists and should be reused | `neck_pieces.py` cites it; the margin factor uses its width function | Fixed |

Two reviewer suggestions were not followed: (a) approve a rule change only together with a board that otherwise passes (the owner may decide
that; section 8 notes the sequence problem); (b) a hard thermal analysis for every rail before approval (the proposal now excludes the rails
where the margin is thin and leaves the +3V3 thermal estimate as an owner option, question 4).

## Implementation readiness
**NO-GO** (fresh reviewer, draft 2). Reasons and answers:
1. The plan is not approved and changes hash-controlled files (policy, standard): expected, nothing may be built before the owner decides (CLAUDE.md rule 1). Not a defect of the text.
2. Four owner decisions open (section 9): expected, they are the purpose of the document.
3. The cited record RV-033 did not exist when the reviewer looked (it was uncommitted): this record, committed with the plan.
4. Missing details: exact net strings, policy and dataclass keys, how the piece logic goes into `rq01`, the journal and ADR references. Answered in section 10 of the plan.
Verified by the reviewer: the paths and scripts exist and the new tests pass (17), the table sums, the class widths against `pcb_rules.NET_WIDTH`, the
thresholds against the standard, and the hash-control list. After section 10 the remaining gap to GO is the owner's approval of section 9. A second readiness check was not run on section 10.

## Outcome
Approved with actions. This record concerns the proposal text only. The decision on the rules is the owner's and has not been taken.
