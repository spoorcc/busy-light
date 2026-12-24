# Review Record RV-044

- **Subject:** `docs/plans/33-settings-store.md`, ADR-0042, SW-023 to SW-025, and the corrected texts of SYS-003, SYS-006, SYS-015, SYS-039 and SYS-040
- **Type:** Design (comprehension, antagonistic, readiness)
- **Date:** 2026-12-24  **Reviewer(s):** stateless subagents: three on revision 1, one each on revisions 2 to 6. No owner review. Not an approval.
- **Independent?** no for the author. The reviewers had no conversation context. The original reports are not stored; this table is the record.

## Findings on revision 1

The comprehension reviewer understood the intent. The readiness reviewer said **NO-GO**. Findings with the same cause are together. "Plan" is plan 33, revision 2.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | An erase of up to 0.6 s stops the main loop. SW-011 permits 50 ms, SW-005 and SW-006 ask for reads each 100 ms | New design: erase only at start (ADR-0042, option E; SW-024) | Text revised |
| 2 | Critical | The dark time at each save can be a fourth flash in one second (SYS-057), and the ring goes almost dark, not "darker" | No power hold any more. A save does not change the light | Text revised |
| 3 | High | The hold makes wrong events for SW-007, and ends on an old sample | No power hold any more | Text revised |
| 4 | High | A failed save can win over a later one with the same number | Plan 4.2 rule 5; a test and a mutant | Text revised |
| 5 | High | A wipe can get lost: no state, three tries, a flag that a later save drops | Plan 4.2 rules 13 and 14, 4.3 | Text revised |
| 6 | High | The wipe criterion cannot be met for a cut before the wipe is written | SW-025: "after the firmware reports that a wipe is in force" | Text revised |
| 7 | High | In the simulation the step of the service never runs, because the panel replaces the hook | Plan 5.1, `app_frame.[ch]` | Text revised |
| 8 | High | Buffers, mutex, changes during a save and the states are not defined | Plan 4.3, table | Text revised |
| 9 | High | It is not stated who applies and checks the flow name | Plan 4.4 | Text revised |
| 10 | High | The tests of the simulation share one flash file | Plan 5.1 and 5.3 | Text revised |
| 11 | High | Files are missing in the list (CRC move, CI, suites, mutant) | Plan 5.1 | Text revised |
| 12 | Medium | A client that changes settings all the time wears out the flash, or delays a save without end | An erase only at start; a save at the latest [2] s after the first change | Text revised |
| 13 | Medium | SW-023 and the plan disagree about a failed save | SW-023: the old image stays valid, the firmware reports "not saved" | Text revised |
| 14 | Medium | A stored flow that stops the firmware does so after each start | Plan 4.4: `default-status` after a watchdog reset | Text revised |
| 15 | Medium | A test on the PC does not show the times of the flash | TC-372 has a part on the board | Text revised |
| 16 | Medium | Encryption needs units of 32 bytes | An image has a multiple of 32 bytes | Text revised |
| 17 | High | SYS-006: three failed polls at 3600 s break the 15 min of SYS-010 | Poll again after at most [300] s when a poll fails | Text revised |
| 18 | High | "The active flow" does not fit several enabled flows (SYS-056) | "The enabled flows" in SYS-006, SYS-015, SYS-040 | Text revised |
| 19 | High | SYS-040 disagrees with the engine, which shows `unknown` for an unknown name | The check is in the push endpoint, which does not exist yet. The simulation page stands behind it and does not change | Text revised |
| 20 | Medium | SYS-015 does not permit the old value after a power cut | "Each change that the interface showed as saved" | Text revised |
| 21 | Medium | SYS-003 and SYS-039 cannot be tested fully | A named flow in SYS-003; the mark of a browser has a number, a time and a removal in SYS-039 | Text revised |
| 22 | Medium | SW-023 to SW-025 and ADR-0042 are not approved | The owner approved them on 2026-12-24 | Closed |

## Findings on revision 2

The reviewer found no power cut that loses settings, and said **NO-GO** because of flash errors, a wipe after a rollback and missing details. "Rule" is a rule of plan 33, revision 3, section 4.2.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 23 | High | A failed write with a wrong length can hide the next good image | Rule 7: go to the next blank sector. The trial confirmed the finding and the correction | Text revised |
| 24 | High | A read error that goes away can bring old settings back | Rule 4: read again, and jump the number | Text revised |
| 25 | High | A flash error in the start after a wipe loses the flag | Rule 14: stop, keep the flag, refuse changes | Text revised |
| 26 | High | After a rollback, a wipe keeps the sector of the newer format | Rules 10 and 14: no exception in a wipe | Text revised |
| 27 | High | A change in the state `FULL` gets lost at the start that the page asks for | Rule 6: a change without a place is refused | Text revised |
| 28 | Medium | A slow erase at start gives a false fault, and a step runs before the init | Plan 4.4 step 4; 4.3 | Text revised |
| 29 | Medium | An image with weak bits can become the only copy | Rule 12 keeps a second good image; assumption A5 | Text revised |
| 30 | Medium | The state table has gaps | Plan 4.3 | Text revised |
| 31 | Medium | Files without a signature or a test | Plan 5.1 and 6 | Text revised |
| 32 | Medium | The marks of SYS-039 need many saves and the real time | The device makes a mark that it can check, and stores one key | Text revised |
| 33 | Medium | SYS-040 against SYS-004: which answer without a token | HTTP 401 comes first. One body has one field; a sender of a state and a level sends two requests | Text revised |
| 34 | Low | Unclear words in SYS-006 and SYS-015 | Jenkins node; a new random token | Text revised |

Revision 3 had a readiness check on 2026-12-24 (below).

## Findings on revision 3 (readiness check, 2026-12-24)

A fresh reviewer said **NO-GO**. The assistant read the findings against the plan text. The reviewer repeated finding 35 in a small model; the assistant did not run it again. The column "Correction" is in revision 4. For findings 36 and 38, revision 4 goes further: if a sector is unreadable, the start stores and erases nothing (rule 4).

| # | Severity | Finding | Correction | Status |
|---|----------|---------|------------|--------|
| 35 | Critical | A power cut at the last step of a wipe can keep the old settings in the flash for ever. The empty image has no flag, so the next start keeps the old sector as its second copy | The empty image gets its own flag "wipe done". Each start erases all other sectors until they are blank | Text revised |
| 36 | High | A read error of one start cancels a wipe, if a save follows | Look for the newest wipe in all sectors, and erase what is older | Text revised |
| 37 | High | A damaged start of an image from a power cut can hide a later save | A sector with a damaged image gets no new image | Text revised |
| 38 | High | One bad sector stops the storage of settings for ever, also after a wipe | Clean the other sectors. After a wipe: **decision of the owner** | Text revised (rule 17, owner 2026-12-24) |
| 39 | High | The state table and the text do not agree on a failed wipe | One rule: a wipe tries again while a blank sector exists, then `FAILED` until the next start | Text revised |
| 40 | Medium | A change at the last place can get lost between two threads | Copy and reservation are one step under the mutex | Text revised |
| 41 | Medium | The CRC of the largest image does not fit in the buffer | CRC in pieces | Text revised |
| 42 | Medium | A wipe by a newer firmware is not defined after a rollback | The wipe flag counts in all formats | Text revised |
| 43 | Low | The content of `work` after the start is not stated | State it | Text revised |
| 44 | Low | The answer is not defined if the light changes but the store refuses | HTTP 200, and the page shows "not saved" | Text revised |

## Findings on revision 4

One stateless reviewer with an own model of the rules: **NO-GO**. Clean cuts and flash errors lost nothing. Bits that a cut left half written did. "Rule" is a rule of plan 33, revision 5.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 45 | Critical | A start trusts a half-written image with a flag, erases on its word, and a second cut brings old settings back | Rule 16: always a new, checked image in a blank sector before an erase. `CLEARED` is not necessary any more | Text revised |
| 46 | Critical | The number 16 above the highest good one can occur two times | Rule 5: headers in damaged sectors count | Text revised |
| 47 | High | A cut erase can leave a sector that reads as blank | Rule 3: a mark after each complete erase, made invalid before the next one | Text revised |
| 48 | High | The table does not repeat a failed save; "open" has no definition | 4.3 | Text revised |
| 49 | Medium | The same choice in `FAILED` gives success and saves nothing | 4.3: it counts as a change | Text revised |
| 50 | Medium | A test of the wipe disagrees with the rules | Section 6, two rows | Text revised |
| 51 | Medium | The tests of the start order have no suite | `app_start.[ch]` with its suite | Text revised |
| 52 | Medium | A damaged sector "in use" after a wipe | Rule 16 (1): only if it is clean | Text revised |
| 53 | Medium | One wrong read without an error can erase the newest image | Rule 2: read again. Rule 7: lock if no candidate reads correctly | Text revised |
| 54 | Low | One bit error in a complete wipe image brings the settings back | Section 7 names this risk | Accepted by the owner on 2026-12-24 (`docs/journal/2026-12-24-board-plan-approval.md`) |
| 55 | Low | The first sector of an empty area is not defined | Rule 9: sector 0 | Text revised |

The author then ran a draft of the core against a fake flash with half-written bits (plan section 4.6).

## Findings on revision 5

One stateless reviewer with the draft program: **NO-GO**. "Rule" is a rule of plan 33, revision 6. Findings 57 to 59 have one cause: a start trusted an image that a cut can have stopped. So the design changed, not single rules.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 56 | High | Without a blank sector, a wipe does not protect the newest settings, because its own image counts as the newest. The author found the same with a directed test | Rule 12: the source and the last checked image stay | Text revised |
| 57 | High | Three cuts can leave only images that were never checked, and all settings get lost | Last part of a slot, written after the check; a copy before any erase (rules 11 to 13) | Text revised |
| 58 | High | A cut image without a readable number can get the same number as the next save | A damaged sector is erased before any save (rule 13). Rule 5 is for sectors that cannot be erased | Text revised |
| 59 | High | A cut piece can read as only 0xFF, and the next save goes over it | First part of a slot with fixed bytes (4.1) | Text revised |
| 60 | High | The random test does not fill the area, leaves only one byte half written and permits too much after a start | Section 4.6 and the first rows of section 6 | Text revised |
| 61 | Medium | One stuck sector stops the erase of the sectors after it | Rule 17: erase the other ones first | Text revised |
| 62 | Medium | One wrong bit in a header, without an error, can hide the newest image | Rules 2 and 3: scan a damaged sector again; the CRC covers the bytes that are used | Text revised |
| 63 | Low | The mark does not fit units of 32 bytes | Section 7 | Text revised |

## Findings on revision 6

One stateless reviewer with the draft program and an own random test: **GO for step 1, with text corrections first**. The own test found no loss in 404 000 starts with 283 239 cuts. "Rule" is a rule of plan 33, revision 7.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 64 | Medium | A value that has a complete image in it can count as an image after a cut | Rule 14: such a value is refused | Text revised |
| 65 | Medium | A cut in the last save of a newer firmware, and then a rollback, loses its settings | Rules 13, 16 and 18 keep a damaged sector of a newer format | Text revised |
| 66 | Medium | The state can report a failed wipe before the wipe starts. The author found the same with a test of the service | 4.3, `cfg_service_state` | Text revised |
| 67 | Medium | The random test has fewer cuts than SW-023 asks for, and does not compare all bytes after a wipe | Section 6 | Text revised |
| 68 | Low | A sector that cannot be erased and two cuts can give the same number two times | Section 7, limit of two faults | Accepted by the owner on 2026-12-24 (`docs/journal/2026-12-24-board-plan-approval.md`) |
| 69 | Low | A stuck sector after a wipe does not stop the store if there are settings of a newer format | Rules 16 and 17 | Text revised |
| 70 | Low | It is not clear when a sector with a failed copy is used again | Rule 12 | Text revised |
| 71 | Low | With errors, a start can erase more than 8 times and come near the watchdog time | 4.4: each sector at most one time | Text revised |
| 72 | Low | Without a blank sector, a copy can erase the settings of a newer format too early | Rule 12: as the last one | Text revised |

The implementation starts on this GO. The corrections change rules, so their tests are part of the first step.

## Findings by the author

The trial of the new design lost settings in 13 % of the cuts at first. A new image started inside the declared length of a damaged one. Rule 3 of the plan is the correction; after it, 188 000 cuts lost nothing. An earlier comparison of the candidates was wrong, because several programs shared one flash file. It was thrown away and repeated.
