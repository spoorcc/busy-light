# 2026-12-24 Owner approval of the flash limit and of the settings requirement

Recorded by the assistant from the working session. Evidence of the decisions, not of any result.

The assistant asked three questions. The owner answered: "Yes go".

| Question | Treated as decided |
|---|---|
| 1 Flash limit, proposals P1 to P6 of `docs/verification/reports/analysis-flash-limit.md` | Accepted, all six: at most 6 changes in one second; a change counts from a ratio of 9/8, for red too, above a floor of 0.1 % of full scale; the shortest blink and pulse period is 360 ms; no exemption for small areas; a warning in the manual about long flashing and no second limit in version 1 |
| 2 SYS-019, settings stay after a power cut | Approved. The storage gets a plan first |
| 3 Correct the requirements SYS-003, SYS-006, SYS-015, SYS-039 and SYS-040 | The correction is ordered. The new texts are **not** approved by this answer: they stay Draft until the owner reads them |

**Found after the answer, and part of what the owner should know:** a meter that needs a larger step than the stage can see seven changes in one second (three flashes and a half), because it dates a change that goes in two steps later. Eight changes, a fourth flash, did not occur (`docs/verification/reports/analysis-flash-limit.md`, section 6).
**Not covered:** the residual risk of RISK-062, which the owner assesses; the lamp standards; a measurement on hardware.
**If the owner meant less than this**, the statuses are changed back in the next change.
