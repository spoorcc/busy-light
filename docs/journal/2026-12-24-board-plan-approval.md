# 2026-12-24 Owner approval of the board plan and of the open limits

Recorded by the assistant from the working session. Evidence of the decisions, not of any result.

The assistant asked six numbered questions. The owner answered: "Ja op alles, ga door met de print" (Yes to everything, go on with the board).

| No | Question | Treated as decided |
|---|---|---|
| 1 | Accept two rare cases of the settings store that have no cover? Two flash faults at the same time can lose the settings. One wrong bit exactly between a wipe and the next start can bring old settings back | Accepted (RV-044, findings 54 and 68) |
| 2 | Approve plan 34, with the new load switch, the changed requirements and the orientation marks? | Approved: plan 34 revision 3, ADR-0043 option A, and the requirement changes in section 5 of the plan |
| 3 | The LEDs of the first board can get up to 5.55 V, and their limit is 5.3 V. Accept this? | Accepted for the first board (RISK-056) |
| 4 | Four faults of resistors are not detected or are not defined (bold rows of the fault table in plan 34). Accept this? | Accepted for the first board |
| 5 | JLCPCB fits the USB connector J1. Is this still correct when it costs extra? | Yes |
| 6 | Must the plan for the light on a weak USB source wait for a measurement of loose LEDs? | Yes. Plan 35 stays a Draft until the owner has measured LEDs |

**Promise of the assistant in the same message:** the owner sees pictures of the new board before the assistant stores it (plan 34, step 10).
**Not covered:** the new hash of the policy file (HW-019) and the store of the board. Each needs its own answer.
**If the owner meant less than this**, the statuses are changed back in the next change.
