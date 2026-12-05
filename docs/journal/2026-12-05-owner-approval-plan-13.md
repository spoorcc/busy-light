# Owner approval of plan 13 and its annex, 2026-12-05 (recorded by the assistant)

This note records the owner's approval answer (Q10 of plan 13) as the assistant received it. The journal is not a controlled document; the plan names this file as the place of the approval record. The words of the owner are quoted. Everything else is the assistant's reading and is marked as such. The owner can narrow or reverse any line in a dated note.

## What the owner said (verbatim)
- Message of 2026-12-05: "Approve all, commit and push and prepare to clear".
- Question "What does 'Approve all' cover?", answer: "Also run S0b now" (the option that includes the plan, the annex and the Q10 answers, and then ADR-0030 Accepted, HW-010 Superseded, the dated amendments of SYS-001, SYS-020, SYS-032 and SW-005 to SW-010, the ADR status-line pointers and the risk texts).
- Question on regulatory outcome (c) of plan section 7, answer: "Proceed under outcome (c) (Recommended)", with the wording offered: proceed without the texts of EN 62368-1 and the USB Type-C specification read; the product is not called compliant; HIGH stays locked until TC-213; if R1 or R2 later shows that a firmware cap is not enough, the owner returns to option F.

## What the owner had been told before answering (assistant's messages of 2026-12-05)
- The readiness passes 8 and 9 (RV-024 reports 12 and 13) both returned NO-GO. Pass 9 named the missing approval as its first reason and listed 24 text defects, which the assistant had corrected except 13-TD-8 and 13-TD-18 and in part 13-TD-2, 13-TD-5 and 13-TD-19.
- A readiness pass cannot return GO while the plan is not approved, so the Q10 gate "a second readiness pass returned GO" was not met and could not be met by editing.
- The design choices that the assistant made are marked "assistant's choice" in the text and listed in Q10 (one of them weakens an Approved text: SW-007 is verified at its status and log, not on the ring).
- The owner items 12-OB-1 to 12-OB-10 and 13-OB-1 to 13-OB-7 of RV-024 were open (bench and purchase evidence, the Type-C figure against the 100 ms reaction, the TPS2553 hash, the S1 budget approval).
- Not run: any build, twister, KiCad, the power check or a bench test. No standard was read.

## Files approved (commit `e797ae4`, branch `ccr-fff92b31-b7kqlu`)
| File | SHA-256 |
|------|---------|
| `docs/plans/13-no-hardware-current-gate.md` | `ef66ab7aa8c6aa02d6d679def5d2d28704b51effc64eb99a23f01ed776d1d9de` |
| `docs/plans/13-annex-requirement-drafts.md` | `aa39618e3f123fb3fb6a005db5bd5881b08cba267af65437535171654d6fd00a` |
| `docs/decisions/ADR-0030-no-hardware-current-gate.md` | `efd550f03de4acd5f77dbc9c38d3a8988da09f46ef18430e8e0837a7d4e6dd06` |

The hashes were taken from the committed blobs (`git show e797ae4:<path> | sha256sum`). Annex C was not regenerated after the pass 9 corrections; its command is in annex C and S4 regenerates it.

## What the assistant reads the word "Approve all" to cover
1. Plan 13 and its annex (the texts of HW-020, HW-021, SW-011, the amendments of the Approved requirements, the fate tables, the test cases and the impact list).
2. ADR-0030 (Accepted), including the owner's waiver of the trigger of ADR-0004 item 4.
3. The Q10 confirmations: the four answers taken under the owner's rule (3, 6, 7 and 9); the term Superseded for HW-010 (the owner's word of 2026-12-04 was "Withdrawn"); the reading (ii) of answer 3 ("+20 %" is the limit tolerance of HW-020, at most 1.8 A, and the 100 ms is the firmware reaction); and the design choices that the assistant marked "assistant's choice" or "assistant's definition", listed in Q10.
4. The draft wording of the acceptance of answer 1, quoted from plan section 7: "On a source that advertises 500 mA the only hardware limit on the input current is the fixed limit of U7, at most 1.72 A (3.44 times the advertised value). A firmware fault, a misclassifying CC IC or a compromised firmware image can draw that current for as long as the source supplies it. I accept this, and I waive the trigger of ADR-0004 item 4 and finding F10 of the compliance matrix. Conditions: the regulatory check R1 to R3 has run and its outcome is (a) below, or I have decided after outcome (c) in a dated note; HIGH stays locked until TC-213; if R1 or R2 finds that a firmware cap is not enough, I return to option F." The condition "decided after outcome (c) in a dated note" is met by the R1 and R2 answer above, recorded here.
5. The S0b step of the plan (section 5): the statuses and amendments of the Approved texts.

## What the approval does not do
- It does not produce evidence. These stay open and are not closed by a decision: the LED dark current of a lit ring and the channel maximum (bench, TC-219); the stock of the WS2812B V6 part and of a 16.2 kohm, 0.1 %, at most 50 ppm/K resistor; the USB Type-C sink-adjust time against the 100 ms reaction (not read); the TPS2553 evidence hash (compliance-matrix F18); the USB-IF inrush text (HW-014 criterion 4); U7 above its recommended row at 1.72 A (compliance-matrix F17: the owner accepts the paper figures until TC-219, or returns to option F).
- It does not approve the S1 budget table. SW-011 criterion (9) and `scripts/check_power_budgets.py` need a separate owner approval of `docs/verification/power-budgets.json` after S1.
- It does not make the product compliant. No compliance statement follows from it; the evidence list is in `docs/regulatory/compliance-matrix.md`.
- It does not approve plan 11, plan 14, plan 16 or S4. S4 stays one change set with plan 11 S2 and needs KiCad in Docker.
- It does not remove the open text defects 13-TD-8 and 13-TD-18, or the parts of 13-TD-2, 13-TD-5 and 13-TD-19 that RV-024 pass 9 lists as open.
- It does not make a readiness pass GO. Passes 8 and 9 stay NO-GO in the record.

## Order of work after this note
S0b in separate commits: (1) new requirements HW-020, HW-021, SW-011 and test cases TC-111 and TC-219; (2) HW-010 Superseded, the dated amendments of SYS-001, SYS-020, SYS-032 and SW-005 to SW-010 and of the HW notes; (3) ADR-0030 Accepted and the status-line pointers of ADR-0010, ADR-0016, ADR-0023 and ADR-0024; (4) risk texts and the compliance-matrix F10 closure; (5) skill text, README counts, CHANGELOG. Each commit runs `check_traceability.py` and `check_docs_style.py`. If a step cannot finish, `docs/journal/2026-12-05-handoff-s0b.md` says where it stopped.
