# Review Record RV-032

- **Subject:** `docs/decisions/ADR-0035-esd-array-usb-c-signal-lines.md` (Proposed) and `hw/evidence/parts/tpd4e05u06.yaml`
- **Type:** Architecture (design review, skill `design-review`; plan 22 S2b item 1)
- **Date:** 2026-12-09  **Reviewer(s):** the assistant, after writing the ADR  **Independent?** no (self-review by the author;
  no stateless reader has seen the ADR or the evidence file yet; the second-agent check of the evidence is still to do)

## Findings
| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | HW-017 (Approved) names U6 in its acceptance criterion; the ADR did not list it | Added to ADR consequences and to the journal list for G2 | Resolved in text; owner amendment open |
| 2 | Medium | Clamp comparison mixed typical TLP values (new part) with maximum 8/20 us values (old parts) and said "as low or lower" | ADR now says "comparable" and states the two methods | Resolved |
| 3 | Medium | Negative clamp (3 V below ground at 1 A) is worse than the steering diodes of U6; not mentioned | Added to the ADR trade-offs; ESP32-C3 and TUSB321 negative limits not read | Resolved in text; limits open |
| 4 | Medium | One part now carries both rules of three old parts (4 mm to VBUS, 6 mm to CC1 and CC2); feasibility unknown | Added to the ADR; S3 and S4 runs show it | Open |
| 5 | Medium | HW-003 Proposed change says "bidirectional"; the new part is unidirectional | Added to the ADR requirement list | Resolved in text |
| 6 | Medium | Leakage between 2.5 V and 5.5 V is bounded only by 10 uA (stand-off definition); the plan criterion (1 uA at 5 V) is not met on paper | Already a stated negative consequence and a bench condition | Open (bench) |
| 7 | Medium | Land pattern: the datasheet shows DQA0010A and DQA0010B; which one the orderable part follows is not stated in the text read | Pattern keeps pads 3 and 8 apart, valid for both; recorded in the journal | Open |
| 8 | Low | Option C (SRV05-4 class) is scored from distributor text only | Stated in the ADR; not a basis for the decision | Accepted |
| 9 | Low | Weights and scores are the author's judgement; the sums are arithmetic (checked by hand: 94, 76, 70, 65, 76) | Stated in the ADR | Accepted |
| 10 | Low | One part failing now removes D+, D-, CC1 and CC2 together (common cause) | In the ADR as a new risk | Accepted |
| 11 | Low | Extended-part fee: the array and U6 are both extended parts; not counted | Not verified | Open |

## Outcome
Approved with actions (this is a self-review: it does not approve the ADR; only the owner accepts it at G2). Actions: second reader for the evidence file,
bench leakage test, S3 and S4 placement result, HW-017 and HW-021 amendments by the owner.
