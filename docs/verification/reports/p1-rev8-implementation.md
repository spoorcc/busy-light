# P1 revision 8 implementation log (plan 11)

One row per step: red and green runs, commands, what was not run. Written by the assistant; not an approval record.

| Step | Date | What | Red | Green | Not run |
|---|---|---|---|---|---|
| S1 item 1 | 2026-12-05 | Profile markers `r58`, `r58r8`, two CI steps (HW-008) | 3 failures, 1 error in `ProfileSteps` | `python3 -m unittest scripts.tests.test_ci_workflow`: 14 OK (host) | CI workflows |
| S1 item 2 | 2026-12-05 | Per-profile rule lists, markers | 7 of 8 new tests failed on old `src/` | container, default `-m "not r58r8"`: 691 passed, 1 failed, 1 skipped; `P1_PROFILE=r58r8 -m "not r58"`: 678 passed, 1 failed, 1 skipped. Same failure in both: `test_kikit_reads_the_outline...`, cause not confirmed | ruff, mypy |
| S1 item 3 | 2026-12-05 | `R_1206_Kelvin`, G-K1 coupon script | 1 failure, 9 errors | `tests.test_custom_fp_kelvin` OK; coupon DRC 0 violations, 0 unconnected (host) | library parity, `footprint_filters_mismatch` (need S2 symbol); JLCPCB preview (owner) |
| S1 item 4 | 2026-12-05 | `SOURCING["B3U-1000P"]`, B3U courtyard and pads | `test_sourcing`: 1 failed, 15 passed | 16 passed (host). `test_b3u_courtyard_and_pads` not red-first (pins existing constants) | pinned container image |
| S1 item 6 | 2026-12-05 | `src/rev8_room.py`, `tests/test_rev8_room.py` (room figures and floors) | **not run red**: module and test were written together | host, `python3 -m unittest tests.test_rev8_room` with `PYTHONPATH=src`: 12 OK | container run; ruff, mypy (not installed on the host) |

## Room figures (S1, stored board geometry, r58r8 keep-outs, placer margin 0.27 mm, grid 1.0 mm, one part alone, no part in the land read)

| Part | Rule limit (mm) | Room (mm2) | Legal centres on the grid | Legal states (2 rotations) |
|---|---|---|---|---|
| U8 | 8.0 to U9 +3V3 | 13.4 | 14 | 22 |
| C6 | 6.0 | 13.3 | 15 | 23 |
| C55 (C33 extent) | 4.0 | 6.4 | 6 | 11 |
| U6 | 4.0 to J1 VBUS | 11.5 | 9 | 18 |

Joint combinations of U8, C6, C55 (one state each, no rectangle overlap): 488. The reviewer of plan 11 C2 counted 15 / 15 / 6 / 9 centres and 639 combinations; U8 (14), C6, C55, U6 agree within one centre, the joint count differs (rotation handling and region details not compared). The same figures result under `r58`. Floors hold: every part has at least 1 centre and the joint count is at least 1. Packing against the parts already in the land is not read here; S4 reports it.

## S1 item 5: evidence reads (2026-12-05)

| Read | Source (page) | Result | Second reader |
|---|---|---|---|
| B3U land vs library | Omron catalogue A162-CN1-04, page 2 (rendered) | Vendor land: outer span 4.2, gap 2.6, pad height 1.7 (all +-0.1); pad length 0.8 and centre +-1.7 are derived, not printed. Library: pad 0.9 x 1.7 at +-1.7, courtyard 4.8 x 3.3, Fab 3.0 x 2.5. Differences: pad length, span and gap exactly 0.1 mm each (library pad wider by 0.05 mm per side), height and centre 0. None above 0.1 mm, so the step does not stop; three sit at the limit | A separate agent read the same page blind and got the same numbers; it derived pad length and centre the same way. Not the owner, not a recorded HW-012 verification |
| B3U reflow | Omron English catalogue A162-E1-03 (2006 print, chipdip copy; the Omron Japan URL answered Access Denied), page 3 | Peak 260 degC max, above 220 degC 60 s max, preheat 150 to 180 degC for 60 to 120 s (graph labels; only "260 max." is text). Twice at most, 5 min apart (page 5, general safety text). Cannot be washed. Added to `sw-b3u-1000p.yaml`; `used_in` stays empty | Second agent confirmed the graph numbers on page 3; it did not check page 5 |
| TUSB321 `Rp_ODext` and sink | `tusb321.pdf` page 5, rendered | 200 kohm stands in the TYP column; the table gives no min or max and no rule. VOL 0.4 V max at IOL = -1.6 mA is the only sink figure; no continuous or absolute sink current is stated. R1 and R28 in parallel (50 kohm) pull about 0.1 mA from 5 V when OUT1 is low, 1/16 of the test current. Existing claims already match; no file change | none |
| 3V3 layout text | `tlv757p.pdf` 7.4.1; `esp32-c3-hardware-design-guidelines.pdf`; `esp32-c3-mini-1.pdf` section 11 | TLV757P: "Place input and output capacitors as close as possible to the device." Espressif guide: 0.1 uF "close to the pin(s)" and 10 uF on VDD3P3 (chip level). **No distance in mm in any of the three.** The 8.0, 6.0 and 4.0 mm limits stay judgement | none |
| Stackup | `https://jlcpcb.com/impedance` fetched with curl (HTTP 200, 335 kB), text read | The "No requirement" 4-layer 1.6 mm stackup and `JLC04161H-7628` have the same numbers: copper 0.035, prepreg 7628 0.2104, L2 0.0152, core 1.065, L3 0.0152, prepreg 0.2104, copper 0.035 mm. Many other ids exist (1080, 2116, 3313 and letter variants). Recommendation for ADR-0028: `JLC04161H-7628`; the owner or ADR decides. No file change | none |

Not done: HW-012 `verified` status for any B3U claim; the HW-018 limits stay brackets; the S2 symbol checks. `check_part_evidence.py` run with a throw-away pylib: 71 errors, the same count as before my change; all are other files whose PDFs are missing from the datasheets folder. The B3U file adds none.
