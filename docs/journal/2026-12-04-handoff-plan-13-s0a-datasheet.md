# Hand-off 2026-12-04 (late): plan 13 S0a, LED datasheet read done, owner questions 11 and 12 open

Branch `ccr-fff92b31-b7kqlu`. This note is **not** an approval and changes no requirement, ADR or risk. Nothing is Approved by this session. Read it first after a `/clear`, then `docs/plans/13-no-hardware-current-gate.md` (Draft 3) and its annex.

## What this session did
- Checked the state after the `/clear`: plan 13 Draft 3 had a NO-GO readiness verdict (RV-024 report 10).
- Read the WS2812B-2020-V6 datasheet (downloaded from the URL in `hw/evidence/parts/ws2812b-2020-v6.yaml`; SHA-256 equals the recorded `f40ae448...da49`). Finding, page 3, conditions 25 degC, 5 V: quiescent current at most 1 uA per LED with no data and channels off. The datasheet gives **no** current for an LED that holds a frame while powered, **no** temperature figure and **no** minimum or maximum for the channel current (12 mA is a typical value only).
- Recorded it: new unverified claim `WS2812B-2020-V6.i_quiescent`; plan 13 A7 and the "Not run" list; RV-024 "Pass 6" note. Commit `6aef484`.
- Consequence for plan 13: the datasheet neither supports nor refutes the ADR-0004 estimate of 1 mA dark current per LED for a lit ring. S1 keeps `i_dark_ua` as a parameter and reports the limiter table for 1 uA and for 1 mA; TC-219 measures it. The channel maximum stays a bench and margin matter.

## Checks run (2026-12-04, this session)
`check_traceability.py`: 295 items, 0 errors, 0 warnings. `check_docs_style.py`: no findings. `check_part_evidence.py` without the datasheets folder: 0 errors. With the LED PDF in a scratch folder, the new claim's quote is found on page 3.

## Found, not fixed
Claim `WS2812B-2020-V6.vil` fails the quote-on-page check: its quote leaves out the empty maximum cell of the table row. The check had never run for this file (no datasheets folder in CI). Fix the quote when the evidence file is next touched.

## Plan 13: what blocks the owner approval (Q10), unchanged by this session
| Item | Who | State |
|------|-----|-------|
| Q11 level display and animations on a default source (touches Approved SYS-032; recommended option A in the plan) | owner | open |
| Q12 U7 limit bracket (keep [1.47] to [1.70] A with margins 8 and 13 mA, or widen to [1.45] to [1.72] A, recommended) | owner | open |
| ADR-0030 (alternatives A to F, waiver of ADR-0004 item 4, partial-supersession lists written from the full ADR texts) | assistant draft, owner accepts | not written |
| `regulatory-check` R1 to R6, naming the texts read and their revision (R1 and R2 need EN 62368-1 and the USB Type-C and USB-IF text, which are not in the repository) | assistant | not run |
| TPS2553 datasheet read (reverse current, ILIM pin open or shorted), USB-IF inrush text, stock of a 16.2 kohm 0.1 % AT part | assistant | not done |
| Second readiness pass returning GO on the final text | goldfish | not run |
| Owner reads Draft 3; approval by file and SHA-256 in `docs/journal/<date>-owner-approval-plan-13.md` | owner | not asked (asked only after the rows above) |

Owner conditions that stay in force (answer 3.1, option B): `regulatory-check` R1 to R3 before approval; brightness stays HIGH_LOCKED until TC-213; if R1 finds a firmware cap is not enough, the way back is option F, not a waiver.

## Suggested next step
Write ADR-0030 as `Proposed` with `write-adr`, then run `regulatory-check` for R1 to R6, then ask the owner Q11 and Q12 together, then run the second readiness pass. The owner chose a rule on 2026-12-04: pick the least complex option that keeps the product correct; stop and ask only on safety, cost, Approved-text effects and every approval act. Q11 touches an Approved text, so ask it.

## Other plans (unchanged this session)
Plan 12 Draft 2, plan 14 Draft 1, plan 16 Draft 1 and plan 11 Draft 4 are all unapproved. The plan 16 goldfish reports (RV-026 reports 02 to 04) are not yet resolved in the plan; the owner decisions of the walkthrough (`2026-12-04-owner-decisions-open-decision-walkthrough.md`) say what Draft 2 of plan 16 must carry. The twister, KiCad, Docker and bench tests do not run in this environment.

## Not checked
Any KiCad run, generator run, firmware build, `west twister`, bench test, USB-IF or EN 62368-1 text, and the TPS2553 datasheet. The scratch copy of the LED datasheet is not in the repository and is not committed (datasheets stay outside the repository).
