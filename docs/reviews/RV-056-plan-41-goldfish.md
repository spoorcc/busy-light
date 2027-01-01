# Review Record RV-056

- **Subject:** `docs/plans/41-esp32c6-and-orientation-sensor.md` and its annex, revision 1 at commit 0d7eb860
- **Type:** Design
- **Date:** 2027-01-01  **Reviewer(s):** four stateless reviewers (goldfish protocol): comprehension; safety and power; tests and requirements; hardware and manufacturing  **Independent?** yes, assistant subagents without the conversation; no person
- **Limits:** reading only. Nothing was built and no board was used for the review.

## Findings
The comprehension pass matched the intended design. Findings that several reviewers gave are one row. "Checked" means that the author read the source again before the change.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | The Wi-Fi driver starts the radio before `main`, and again in each scan, join and access point, so "between init and start" does not exist | Checked. Stop, limit, start, read back, before the first scan (4.3, F9); trial on the C3 kit before the code (step 1) | Changed |
| 2 | Critical | An update holds the cap and loses the reading of the source: the upload would be cut | Checked in `power_cap.c` and `update_job.c`. The source is read in each pass, also with the cap held (4.3); U6 | Changed |
| 3 | Critical | No budget for a strong source with the cap at DEFAULT (update, lock, back-off) | Checked. Complete table. Lock and back-off give the limited mode (4.3); U1, U2 | Changed |
| 4 | Critical | The transmit limit works only after the start, so the first frames can have full power | Checked. Our start comes before the driver's scan, join or access point, with a read-back after each (4.3); T2 | Changed |
| 5 | High | The first scan can come from the main thread, which did not wait for the source | Checked. The mode is chosen before the areas are loaded (4.3); U8 | Changed |
| 6 | High | A change of the mode while Wi-Fi runs breaks the setup network, a scan or a join | Checked. The mode changes only with a restart (D144); alternative c rejected | Changed |
| 7 | High | 200 ms is not possible in the Wi-Fi thread, and shared data has no design | Checked. No change of the mode in that thread; one atomic flag (4.4) | Changed |
| 8 | High | Failures have no end state, and a restart can loop | Retry after 30 s, budget 0, and at most one restart for each power-up (4.3); U4, U5 | Changed |
| 9 | High | The load can be 547 mA on a source of 500 mA, against SYS-020 | Exception with a time limit in the annex. The owner decides | Changed |
| 10 | High | Requirement list not complete: SYS-020, HW-005, SW-007, SW-040 | Checked. In the list and in the annex. HW-007 names no pin and stays | Changed |
| 11 | High | The C6 image needs its own hardware number | Checked. Number 3; U9 | Changed |
| 12 | High | The riskiest calls run for the first time on our own board | Step 1 on the C3 kit, with a stop rule (6.3) | Changed |
| 13 | High | Radio calls cannot be tested on a PC | `radio_limit` with function pointers (4.4); U5 | Changed |
| 14 | High | The old sensor place is in front of the new USB pads | Checked. Corridor first, then the sensor (4.5) | Changed |
| 15 | High | Part records in step 0 fail the sourcing check SC-03; HW-011 asks a record for the alternate | Checked. Records in step 7, alternate in `alternates.yaml`, HW-011 changed in the annex | Changed |
| 16 | High | GPIO7 (fault input) must never be an output | Annex, SW-009 | Changed |
| 17 | High | GPIO3 floats when the sensor is not fitted; the UART pins are not in the text | Annex, SW-009 | Changed |
| 18 | High | "Same 53 pads" compared our footprint with its own source | Checked against both datasheets. F1 and the trial report corrected; H9 | Changed |
| 19 | High | Heat case "firmware download" left out | Checked. All four cases, with a limit (H6) | Changed |
| 20 | High | First boards: no watchdogs, stack guard or retained words; no pass values | 6.5 | Changed |
| 21 | Medium | 12 conflict files, not 8; the last commit of the branch was only local | Checked with git. List in step 6; commit 8572eb81 pushed | Changed |
| 22 | Medium | Other files have fixed C3 names, pads and R16 | List in step 7 | Changed |
| 23 | Medium | Open points of the journal of 2026-12-22 not taken over | 4.5 and step 8 | Changed |
| 24 | Medium | No net table of the sensor; gates of plan 30 not clear | 4.2 | Changed |
| 25 | Medium | Board checks without numbers | 6.4 | Changed |
| 26 | Medium | Pin states at reset and USB Type-C limits not read | Step 0, before the requirements are changed | Changed |
| 27 | Medium | Start-up pins 4, 5 and 15 are open | Checked in the datasheet. Accepted without eFuses (4.1) | Accepted |
| 28 | Medium | N4 or H4 module | H4 is the main part (4.6) | Changed |
| 29 | Medium | Budgets, script and check could differ for some time | One change (step 2) | Changed |
| 30 | Medium | Pins in software and board could differ | One pin file and a check in CI (U11) | Changed |
| 31 | Medium | SW-045 contradicts itself | New text | Changed |
| 32 | Low | Supply limit of 200 mA stops a radio test | 6.5 | Changed |
| 33 | Low | Test points may not be driven without power | 4.2 | Changed |
| 34 | Low | Use the limited mode on each charger | Asked. The owner keeps two modes (D144); alternative b | Rejected by the owner |
