# Owner approval of the plan 13 S1 budgets and two decisions, 2026-12-05 (recorded by the assistant)

This note records the owner's answers after the S1 report. The journal is not a controlled document. The owner's words are quoted; the rest is the assistant's reading, marked as such. The owner can narrow or reverse any line in a dated note.

## What the owner said (verbatim)
- Message of 2026-12-05, after the S1 report listed four owner items: "I agree with the open points".
- The assistant asked what "agree" covers. Answers (question tool, same day):
  - Budget table (D0, D1, D2): "Approve as stored (Recommended)".
  - U7 above its 10 K shutdown rule at 70 degC, item 12-OB-4: "Accept the excursion".
  - Track width of VBUS and VBUS_IC at 1.72 A (D4): "Widen in plan 11/14 (Recommended)".

## What the owner had been told before answering
- The report `docs/verification/reports/power-budget-no-gate.md` (commit `9e47057`): analysis only, nothing measured. The table is a model with a stated 20 % spread margin, 1 mA dark current per LED (ADR-0004, not measured), a 5 degree hue limit and HIGH_LOCKED at 850 mA total (assumed until TC-213).
- With the 1 mA dark current the default-source ring is at the tripwire (amber all dark, red, green and blue at 1 of 255). The datasheet gives 1 uA for an LED with no data and nothing for a lit ring.
- U7 at the bracket maximum passes the 10 K rule only up to about 52 degC ambient; at the firmware maximum of 1.35 A up to about 80 degC. The thermal inputs (182.6 K/W, 135 degC shutdown) come from a datasheet copy whose SHA-256 differs from the evidence file (F18).
- The 0.6 mm VBUS and VBUS_IC tracks are 0.035 mm under the IPC-2221 width for 1.72 A (11.0 K against 10 K).
- Not run: `pcb_power_check.py` on the stored copper, CI, KiCad, any bench measurement.

## Files approved (commit `9e47057`, branch `ccr-fff92b31-b7kqlu`)
| File | SHA-256 |
|------|---------|
| `docs/verification/power-budgets.json` | `63f43c5d9c8ae249892d20f24890a4a1b1bb260eb9c45f8c6821e7ff852dc8c6` |
| `docs/verification/reports/power-budget-no-gate.md` | `3ebd5cbbe589c425084c189d787c1d374c6e55c6554c907f5426cc054b745aac` |

Hashes are of the committed blobs (`git show 9e47057:<path> | sha256sum`). The `status` line of the JSON and a dated note in the report changed after that commit; no number changed.

## What the assistant reads the answers to cover
1. **Table (D0 to D2).** LED budgets DEFAULT 46 400, HIGH_LOCKED 396 400 and HIGH 896 400 uA; channel current 14 400 uA and dark current 1200 uA per LED (12 mA and 1 mA with a 20 % margin); scale step 1/256; hue limit 5 degrees. These are the bracketed values of SW-011 criterion 1. Approval does not turn an assumption into evidence: HIGH_LOCKED stays "assumed until TC-213", and the dark current and the channel maximum stay open until TC-219.
2. **12-OB-4.** The owner accepts the paper figures of finding F17 (U7 above its recommended row at the limit, junction above the 10 K rule at high ambient with the limit current) for the fault case until TC-219 measures them. The owner did not choose option F. This is not a compliance statement and does not cover R_thJA or the shutdown value, which are unverified.
3. **D4.** The owner wants the VBUS and VBUS_IC tracks widened in the plan 11 or plan 14 redraft. The criterion stays at the 10 K rise of the IPC-2221 screening. The assistant reads this as an instruction for those plans (net width of at least 0.65 mm), not as an edit of a board file or of `pcb_rules.NET_WIDTH` in S1.

## Changes made after the answers (assistant)
- `power_budget.py` writes `status` "Approved (owner, ...)" with the journal link; `test_power_budget.py` checks that the status names this note and that the note exists.
- SW-011 and HW-020 get dated notes; the compliance matrix gets a dated note on F17 and on open question (3); the report gets a dated note; `CHANGELOG.md` gets an entry.
- No requirement status changed: SW-011 and HW-020 were already Approved with open brackets.

## Not done
- `pcb_power_check.py` on the stored copper at 1.72 A, and the plan 11 or 14 width change (plans 11 and 14 are not approved).
- S2 (`scripts/check_power_budgets.py` and the firmware) and S4.
- The risk texts RISK-058 and RISK-059 still name the model error and the dim default in general words; the numbers of the report are not copied into them.
