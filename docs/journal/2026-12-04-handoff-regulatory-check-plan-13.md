# Hand-off 2026-12-04 (night): plan 13 regulatory check R1 to R6 run, owner note needed for R1 and R2

Branch `ccr-fff92b31-b7kqlu`. This note is **not** an approval and changes no requirement, ADR or risk. Nothing is Approved or Accepted by this session. Read it first after a `/clear`, then `docs/journal/2026-12-04-handoff-adr-0030-q11-q12.md`, plan 13 and the matrix section named below.

## What this session did
- Ran `regulatory-check` for R1 to R6. Record: `docs/regulatory/compliance-matrix.md`, section "Regulatory check of plan 13 Draft 3: no hardware current gate (2026-12-04)", findings F15 to F22. Change note in `docs/regulatory/technical-file/INDEX.md` (no evidence produced, every row stays `Open`). Plan 13 status line and its "Not run" list point to it. CHANGELOG entry added. Applicability inputs are unchanged, so `applicability.md` is not edited.
- Read the TPS2553 datasheet (SLVS841G, 46 pages) from the TI URL in the evidence file.

## Result
| Item | Result |
|------|--------|
| R1 (EN 62368-1, firmware cap as safeguard) | Outcome (c): standard not in the repository, not read. Plan stops before approval until the owner writes a dated note (competent person or laboratory, or accept without an answer in the owner's words) |
| R2 (Type-C source tolerance) | Outcome (c): Type-C text not read. **Possible conflict** (from memory, unverified): sink adjustment time about 60 ms after a lowered advertisement, against the plan's 100 ms and the IC's 133 ms typical debounce |
| R3 (thermal, connector, track at up to [1.72] A) | Paper: at 1.72 A with a resistive load U7 reaches TJ about 81 to 108 degC at 35 degC ambient on the JEDEC RthJA, above the 105 degC row of its recommended 1.5 A continuous current in the worst case. Connector 5 A (drawing, unverified). Track widths are plan 14, not signed |
| TPS2553 read | The datasheet is silent on an open ILIM pin and on ILIM shorted to GND (only 15 to 232 kohm recommended, ILIM to IN = 75 mA typical). Reverse-voltage trip 95 to 190 mV, off after 3 to 7 ms, IREV at most 1 uA. **The downloaded PDF has a different SHA-256 (`b6a2d18c...`) from the evidence file (`edd76d15...`)**; same number, revision text and page count, no quote errors; the evidence file is not changed |
| Stock of a 16.2 kohm 0.1 % AT or MCT part | **Not done**: `lcsc.com` is refused by the session proxy |
| R4, R5, R6 | Gaps named (secure boot before any unit leaves the owner, EMC test level while HIGH is locked, rows to change on approval) |

## Owner questions this raises (in the matrix section)
1. R1 and R2: competent person or laboratory, or accept without an answer, in a dated note.
2. Is the Type-C sink adjustment time about 60 ms, and if so, keep 100 ms for A-5 or change it?
3. U7 above its 1.5 A recommended row at the HW-020 limit: accept the paper figures until TC-219, or option F?
4. Re-hash the TPS2553 evidence file or keep the old hash with a note?

## Checks run
`check_traceability.py`: 296 items, 0 errors, 0 warnings. `check_docs_style.py`: no findings. `check_part_evidence.py` with the TPS2553 PDF alone in a scratch folder: no quote error for `tps2553.yaml`, one SHA-256 error (above); the other part files report missing PDFs. Not run: EN 62368-1 or Type-C reading, stock check, KiCad, generator, Docker, twister, bench.

## Still blocking the owner approval of plan 13 (Q10)
Owner note for R1 and R2; answer to the Type-C timing question; stock of the 16.2 kohm part (needs a host the proxy allows, or the owner checks); second readiness goldfish pass on the final text (ADR-0030 has had no goldfish review); the owner reads Draft 3 and approves by file and SHA-256 in `docs/journal/<date>-owner-approval-plan-13.md`. Conditions in force: HIGH_LOCKED until TC-213; if R1 or R2 finds a firmware cap is not enough, the way back is option F, not a waiver.

## Suggested next step
Ask the owner the four questions above together. Meanwhile run the second readiness pass with `egm-review` on plan 13, the annex and ADR-0030, including the matrix section. Nothing under `sw/`, `hw/` or `mech/` changes before approval. No commit was made this session; commit only when the owner asks (CLAUDE.md rule 14).

## Found, not fixed (carried over)
Claim `WS2812B-2020-V6.vil` fails the quote-on-page check (its quote leaves out the empty maximum cell). Plans 11, 12, 14 and 16 are Draft; the plan 16 goldfish reports (RV-026) are not yet resolved in the plan.
