# 2026-12-25: parts, prices and compliance records

The owner asked in the chat for current prices and second sources of all parts, better sourcing information, a parts page on the
site made from the official sources, and an update of the compliance documents for the new board.

The assistant did this work as tooling and documentation below approved requirements (SYS-054, HW-008, HW-029). It wrote no separate plan.

## Not decided here

| Subject | Who decides |
|---------|-------------|
| Surface finish of the bare board (ENIG or lead-free HASL) | Owner |
| Basic parts for the 36 LED capacitors (C14663) and for C34 (C1523) | Owner (HW-028) |
| If `sourcing/alternates.yaml` answers DEV-013 and the revisit point of ADR-0037 | Owner |

## Test results

Host runs of 2026-12-25, on the working tree of this commit.

| Test | Result |
|------|--------|
| TC-374, TC-375, TC-377 and the other tests in `scripts/tests` | 1252 pass, 21 skipped. One test failed first, because it holds the number of test cases (144, now 148). It passes after the update |
| `scripts/test_*.py` | 69 pass |
| TC-376 and the other browser tests of the site | 91 pass, 2 fail. The two need the circuit simulator, and this build did not contain it |
| `check_docs_style.py`, `check_traceability.py`, `check_sourcing.py` | No findings |

Not run: a live order, a quote of the shop, the pages of Mouser and DigiKey, and the datasheets of the candidates.
