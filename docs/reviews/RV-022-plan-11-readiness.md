# Review Record RV-022

- **Subject:** `docs/plans/11-p1-board-revision-8.md` (plan 08 revision 8: the board changes the order-readiness review asked for), draft 1 reviewed, draft 2 written from the findings.
- **Type:** Design (hardware plan): readiness before any netlist, code or board change.
- **Date:** 2026-11-29. **Reviewer(s):** one comprehension goldfish, two antagonistic goldfish (feasibility and safety; requirements and testability), all stateless subagents (EGM, skill `egm-review`) given the plan path and a lens only. Resolution by the assistant. **Independent?** no: AI reviewers of an AI-written plan, same model family; no human has read the plan.
- **Raw reports:** `docs/reviews/RV-022-reports/feasibility-safety.md` and `requirements-testability.md` (unedited model output). The comprehension report was returned in the session only and is summarised below by the assistant. Both antagonistic reviewers hit the account rate limit on 2026-11-29; the requirements reviewer had already written its file, the feasibility reviewer was resumed after the reset and wrote its file on the second run.
- **What the reviewers ran:** reading of the plan and the repository files it names; throw-away Python on the stored board text, `mech_outline` and `led_cells`; `curl` of three public pages. **Not run by anyone:** KiCad DRC or ERC, placement, routing, JLCPCB DFM, bench, any container suite.

## Pass 1: comprehension (draft 1)
The goldfish restated intent, architecture and scope as intended (nine changes C1 to C9, steps S0 to S6, counts 144 to 155, 78 to 80, 134 to 140, 22 to 31). It listed nine things it could not determine: K1 geometry (which dimension is cut, pad numbers), which module implements the new checks and how they report, `MULTI_VIA` semantics with reused vias, the name of `CENTRE_R` and its HW-001 wording, traceability of C8 and C9, R22 pad references in other tables, the plan 08 stop rule, bracket notation, the meaning of "named nets". It noted four mismatches with sources (R22 land at +-1.4625 mm, not 1.475; B3U courtyard 4.8 x 3.3 against plan 09's 4.0 x 3.5; B3U stock 33,790 against ADR-0026's 49,545; no TUSB321 sink claim yet). **Verified by the assistant:** all four mismatches and the R22 pad references are true. **Verdict: not ambiguous enough to stop, but draft 1 was redrafted** (K1 geometry and pad numbers, check module and reporting, `MULTI_VIA` semantics, `centre_r`, parent table, stop rule, A8 and A9).

## Pass 2: antagonistic (draft 1)
Resolution points are sections of draft 2.
| # | Sev. | Finding (short) | Verified | Resolution in draft 2 | Status |
|---|---|---|---|---|---|
| RT-F1 | High | S2 netlist change turns suites and CI red until S6; no mechanism | Yes (`test_board_p1`, `fab-release` read the stored board) | Profile `r58r8` on the existing guards, S1; section 4 | Resolved in the plan |
| RT-F2 | High | A-7 (JLCPCB fits J1) not reflected; J1 is through-hole and the package gates exclude it | Yes (`fab_check.exclusion_reason`, `test_excluded_refs_must_not_be_ordered`) | Out of scope (A10, section 1), count stays 140, question 6 | Resolved by scoping; owner question |
| RT-F3 / FS-F4 | High / Med | `MULTI_VIA` in `stitch_pad` would never run; stitcher visits only unconnected pads; count must be on the main fill; `pcb_fix` rip-up | Yes (`pcb_stitch.main`) | C7: unconditional job, vias on In2 fill, `pcb_fix` test, "design-rule count, not capacity" | Resolved in the plan |
| RT-F4 | High | Approved-parent gap larger than A1 says; HW-006 and HW-009 are Draft | Yes | A1, section 11 table, S0 gate | Resolved in the plan |
| RT-F5 / FS-F6 | High / Med | K1 has no early manufacturability gate; gap test two-sided; vendor land; filter class; continuity | Yes (`rlm12.yaml:86`, HW-017 text) | Gate G-K1 before S4, one-sided gap test, land comparison, filter check, continuity row, K3 trigger | Resolved in the plan; JLCPCB preview is an owner step |
| RT-F6 | Med | HW-001 and HW-017 sentences conflict and are not listed | Yes | Section 6 item 2 names the sentences | Resolved |
| RT-F7 | Med | HW-018 draft incomplete, "antenna keep-out" ambiguous | Yes | Section 6 item 1: parent, criteria, "antenna strip (4.6 mm, HW-005)", TC ids | Resolved |
| RT-F8 | Med | Provenance overstated; journal numbering differs | Yes | Section 2 rewritten with A-n and B-n; question 1; S10 partly | Resolved |
| RT-F9 / FS-F9 | Med | Strip rule checked only after routing; bottom parts and TP2; exit codes undefined | Yes (TP2 is a bottom `+3V3` point) | Placement exclusion for 3V3 pads in the band, TP2, copper-edge definition, exit 2 on missing items, own `fab_p1` label | Resolved in the plan |
| RT-F10 / FS-F5 | Med | TP9 GND exemption wrong; probe loads the node; no cleaning rule | Yes (leakage direction, RV-021 G7) | No exemption, 0.5 mm all nets, 1 Gohm probe, clean and dry, alternative of dropping TP9 | Partly: no leakage budget derived, 0.5 mm stays a working value |
| RT-F11 / FS-F12 | Med / Low | Test points have no test that can fail; labels; spacing | Yes (`pcb_finish` leaves parts without text) | C6 finished-board test, spacing, missing label fails, TC-206 procedure in S0 | Resolved; the 2 mm floor remark stays open (risk 12) |
| RT-F12 | Med | Several tests cannot fail; evidence files not listed | Yes | Connectivity test, behaviour test of `fab_p1`, evidence files in S1, "DRC finds no short" dropped | Resolved |
| RT-F13 | Med | C9 source page wrong | Yes (capabilities page has no thickness; `jlcpcb.com/impedance` has) | C9 names the page, one stackup id, block only after the ADR is Accepted | Resolved |
| RT-F14 / FS-F8 | Med | B3U comparison undefined and by one reader; reflow rating missing; coupon gate can void rev 8 | Yes | C8 vendor comparison with a second reader, reflow read, question 7 | Resolved; owner question |
| RT-F15 | Med | Limits and values have no vendor evidence | Yes | C2: limits are judgement, S1 tries the vendor text and records "unreadable" | Partly (vendor text may stay unreadable) |
| RT-F16 | Med | ADR, DEV, HW-010 texts and `regulatory-check` have no step | Yes | S0 deliverables, section 6 items 3 and 5, TC ids | Resolved |
| RT-F17 / FS-F13 | Med / Low | U6 rule does not test track length | Yes | C4 states the proxy; routed lengths reported in S5 | Accepted (report only) |
| RT-F18 to F23 | Low | Unreproducible numbers; red-run log; R28 and `MUST_PLACE`; wrong names; stale counts; DFM exposure | Yes (name fixes checked: A9 file, `ROUTE_FIRST` nets, 150 = 144 + 6 FID) | A4 labelled, log file in section 7, C1 decision, names fixed, S6 count search, risk 10 and the continuity row | Resolved |
| FS-F1 | High | `pcb_pick` ranks by `missed + missing` only | Yes (`layout_misses`) | S3 adds `copper_failed` to the key, picker test | Resolved |
| FS-F2 | High | S5 has no stop rule; per-net keep-out "not designed" | Yes (plan 08 S4: four batches, 187 minutes) | S5 stop rule, S3 lever design with three candidates, acceptance is the check | Resolved as a plan; the lever is chosen in S3 |
| FS-F3 | Med | Room figures omit the placer margin and the 1.0 mm grid | Partly verified (the margin and grid are in the code; the reviewer's counts were not re-run) | A5, C2 figures with margin and grid marked as the reviewer's, `test_rev8_room.py` | Resolved; numbers unreproduced |
| FS-F7 | Med | HW-001 sentence; pin cap poses with a golden test | Yes (reviewer ran it) | C8 golden test, section 6 item 2 | Resolved |
| FS-F10, F11, F14, F15 | Low | `+3V3` case becomes uninformative; `Rp_ODext`; thermal; regulatory step and HW-018 U8 text | Yes | C2 far-load report cases, S1 read, S4 thermal line, section 6 | Resolved |
| FS-F16 | Info | Counts, pad 3 position, strip edge, B3U footprint, R_1206 land, `"U9:+3V3"` resolves | Confirmed by the reviewer | none | none |

## Pass 3: implementation readiness (draft 2)
Raw report: `docs/reviews/RV-022-reports/readiness.md`. **Verdict of the goldfish: NO-GO**, six blocking gaps and eleven non-blocking. It confirmed that every path, count, net, dimension and code reference it checked is right. It ran no KiCad, container test, placement or routing (no daemon, no KiCad on the host). Resolution is in draft 3.
| # | Gap | Verified | Resolution in draft 3 | Status |
|---|---|---|---|---|
| B1 | `Device:R_Shunt` pin meaning contradicts the pad numbers (pins 1 and 4 are the body ends) | Reviewer read the library; the assistant did not re-read it and chose the safe path | C5: generated box symbol, pins 1 and 2 current, 3 and 4 sense, pin-to-pad agreement test | Resolved in the plan |
| B2 | `+3V3` placer exclusion: no test, wrong module (`pcb_place.Placer.legal` gets the part rectangle only) | Yes (`legal` calls `region_ok(side, rect)`) | C2: `band_pads` per part, check in `legal`, `pcb_place.py` and `test_pcb_place.py` in S3, synthetic test at 2.90 and 3.05 mm | Resolved in the plan |
| B3 | New copper checks would turn the stored board's `fab_p1.sh` run red from S3 to S6 | Yes (`fab-release` runs `fab_p1.sh` on the stored board; it calls `pcb_layout_check`) | Checks run only under `r58r8`; red evidence by a direct call in a test; test that the stored board still exits 0 | Resolved in the plan |
| B4 | Far-load "report-only" power cases would gate `fab_p1.sh` and the picker (every `nets` key is gated); no file, no test | Yes (`CASES` feeds `nets`) | `REPORT_CASES` and a separate `report` key skipped by both consumers, trunk length, test, moved to S3 | Resolved in the plan |
| B5 | Picker key position unstated; "never beats" unsatisfiable | Yes (key is lexicographic, `test_pcb_pick.py` pins it) | `copper_failed` at index 3, criterion among equal earlier elements, `main` exit rule | Resolved in the plan |
| B6 | Room test has no criterion that can fail | Yes | S1 pins values (+-1 mm2) and floors (at least 1 legal centre per part, 1 joint combination) | Resolved in the plan |
| N1 to N3 | Two markers and CI tests (`test_ci_workflow.py` forbids markers), `test_layout_full.py` and others missing from S2, per-profile function names | Yes | "Revision switch details" paragraph, S2 files | Resolved |
| N4 to N11 | `tp9` wording ("other than `/ILIM`"), definition of the main fill, S4 environment line, `sourcing.py` keyed by value (new B3U entry instead), `fab_p1.sh` has no function (new `scripts/layout_gate.py`), evidence `used_in` timing, G-K1 order (before S2), small test gaps | Yes | Each fixed in the text | Resolved |

## Pass 4: second readiness pass (draft 3)
Raw report: `docs/reviews/RV-022-reports/readiness-2.md`. **Verdict of the goldfish: NO-GO, one blocking gap**; all six blockers of pass 3 are resolved in its reading. It ran pure Python only (no KiCad on the host, no daemon); it recomputed counts, strip and pad geometry, `_centre_radius`, `cap_assignment()` and the C55 and U8 room counts (they agree with the earlier figures) and ran the evidence checker on a scratch copy.
| # | Gap | Verified | Resolution in draft 4 | Status |
|---|---|---|---|---|
| B1 | S2 adds `used_in` references for R28, C55 to C59 and TP8 to TP12 that `scripts/test_check_part_evidence.py` checks against the stored `full-r58.net` in the root pytest (red from S2 to S6; "not in CI" was wrong) | Yes (the test reads `full-r58.net`; the reviewer ran it: 1 error, exit 1) | Committed `used_in` references move to S6 with the netlist swap; S2 adds a dry-run case against `full-r58r8.net` on a temporary copy | Resolved in the plan |
| N1 to N15 | Counts test method and file; `test_ci_workflow.py` line 104; `full-r58r8.net` placeholder at S1; `SW1_COURT_MM` per profile; incomplete marker list; `layout_gate.py` contract; placer interface; trunk length; finished-board test point test not scheduled; G-K1 coupon board; pin table owner; `tp9` clarifications; per-profile consumers; second-via uuid and `missing` count; smaller items | Yes (spot-checked: `test_ci_workflow.py` line 104, the evidence test netlist; the others by the reviewer's read) | Each fixed in the text; `sw1_court` is a `Profile` field so no stored-board test flips; CHANGELOG stays at S6 (rule 13) | Resolved in the plan, not re-checked |

## Pass 5: confirmation of draft 4
Not run. The reviewer judged that a third pass is not needed if B1 and N1 to N5 are applied; they are, by the assistant, without a second reader.

## Outcome
Draft 4 resolves the findings of four passes. Still open: the TP9 leakage budget (0.5 mm is a working value, partly open), the U6 rule as a placement proxy (accepted), and the numbers marked "reviewer's, not reproduced". **Verdict: draft 2 NO-GO, draft 3 NO-GO (one gap, now fixed), draft 4 not re-checked by a goldfish and not approved.** No finding says the revision cannot work. The owner has not read this record or the plan; S0 is the owner's approval of the plan, HW-006, HW-009, HW-018 and the amendment texts.
