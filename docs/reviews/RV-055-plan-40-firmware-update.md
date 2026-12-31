# Review Record RV-055

- **Subject:** `docs/plans/40-firmware-update.md`, revision 1 at commit 30483207
- **Type:** Design
- **Date:** 2026-12-31  **Reviewer(s):** four stateless reviewers (goldfish protocol): comprehension; failure modes and security; testability and requirements; integration  **Independent?** yes, assistant subagents without the conversation; no person
- **Limits:** reading only. Nothing was built and no board was used for the review.

## Findings
Findings that several reviewers gave are one row. "Checked" means that the author read the source again before the change.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | No watchdog runs between the driver start and `main`. MCUboot's own option does not help, and its default is 300 s | Checked. RTC watchdog from the bootloader, with a trial and a fallback (4.4, A3) | Changed |
| 2 | Critical | The limit of 60 s fails with a large image, or with a hang just before 40 s | Checked, by calculation. 20 s and 25 s; at most 50 s with the maximum size (4.4) | Changed |
| 3 | Critical | A version whose web port never opens can confirm itself | Checked. "Healthy" has the port, the identity and the start of the threads (4.4) | Changed |
| 4 | High | An older version can erase settings and make a new identity | Checked. The file has a data format number, and a lower one is refused (4.2) | Changed |
| 5 | High | A signed file of another program is accepted | Product and hardware in a protected record (4.2) | Changed |
| 6 | High | Password check and final check do not fit in a connection of 3 s. The restart comes even when the answer is lost | Checked. Answer 202, work between connections, the page asks for the state (4.3) | Changed |
| 7 | High | Another session could send parts of the file | Checked. Only the session of `begin`; the end of the session ends the upload (4.3) | Changed |
| 8 | High | With the light off, the picture never appears and the upload waits for ever | Checked. New first rank, and a limit of 5 s (4.3, 5) | Changed |
| 9 | High | The events are lost at a restart, so nobody sees a way back | Checked. A record in the settings (4.5) | Changed |
| 10 | High | The binary body is refused by the present check (415) | Checked. A check of its own (4.3, 5) | Changed |
| 11 | High | `flash_img` erases in its init function, and erases blocks only with one option | Checked. Named, and called only in RECEIVE (4.1) | Changed |
| 12 | High | USB over a version that is not confirmed: the bootloader swaps the old one back | Checked. `flash_board.sh` erases the last block of both slots; test B4 | Changed |
| 13 | High | SW-004 has the same rule with other values | Checked. SW-004 is amended; no second requirement | Changed |
| 14 | High | Requirement texts have no criteria, parent or method, and SW-024 contradicts its own criterion | Annex with full texts | Changed |
| 15 | High | The simulation has no bootloader and small slots, so it cannot show "the old firmware runs" | Checked. Said openly; S3 to S5 and B5 (6.3, 6.4) | Changed |
| 16 | High | A test cannot see which image runs | Version, `git describe` and hash; the hash is the proof (4.6) | Changed |
| 17 | High | No map from tests to SYS-029, and no pass limits on the board | 6.1 and 6.4 | Changed |
| 18 | Medium | The 25 s rule would restart a firmware from USB for ever | Checked. Only with a way back (4.4) | Changed |
| 19 | Medium | A reset by the button, or one that is not complete, is not covered | 4.4 and text D | Changed |
| 20 | Medium | "Pushes get their turn between pieces" is wrong | Checked. Corrected: up to 3 s; limit in B1 | Changed |
| 21 | Medium | The build with a bootloader moves files that scripts use | List of the images that change (5) | Changed |
| 22 | Medium | Firmware and bootloader can have different keys | One key file for both, and a check | Changed |
| 23 | Medium | The default key is against ADR-0007 item 2 | A deviation record in step 2 | Changed |
| 24 | Medium | Three hangs in 10 minutes lock the light at the lowest level, and the default flow shows | Accepted: the rule of SW-007 protects the USB source. In the manual | Not changed |
| 25 | Medium | The release check has no release build | An option exists now; the risk table says that the rule is for people | Changed |
| 26 | Low | The random tests need a fixed seed | S2 | Changed |

## Implementation readiness, first check (revision 2, commit 3d4ecda8)
A fifth stateless reviewer: **NO-GO**, 8 blocking and 5 smaller points. The architecture was accepted.

| # | Finding | Resolution in revision 3 | Status |
|---|---------|--------------------------|--------|
| 27 | A slow Wi-Fi join sends a good version back | The port counts only at the moment of the confirmation (4.4). A limit of this rule is written down | Changed |
| 28 | Before a way back, the ring can stay above DEFAULT with no limit logic | Cap at DEFAULT until the confirmation (4.4) | Changed |
| 29 | The simulation has no update function, and another layout | Its own `update_flash_sim.c`, options and slots named (5) | Changed |
| 30 | The result is not closed at the confirmation, and the save is not finished before the mark | 4.3 and 4.5 | Changed |
| 31 | Trials without a method | Table in section 2 | Changed |
| 32 | Interfaces, JSON and errors not complete | 4.3 and 5 | Changed |
| 33 | No source for the hardware number | `LUMNAL_HARDWARE`, `LUMNAL_DATA_FORMAT` | Changed |
| 34 | Texts C, D and F without a test | U6, U8, B3 | Changed |
| 35 | Waits of the server loop make the check slow | No wait in CHECK (4.3) | Changed |
| 36 | The MCUboot simulator needs a patch | Named, with command and CI job (5) | Changed |
| 37 | The page has no way through the restart | 4.6 | Changed |
| 38 | A session can end in four ways | One call from all four (5), U7 | Changed |
| 39 | Test images and tools are not in the list | In the list (5) | Changed |

## Implementation readiness, second check
A sixth stateless reviewer, revision 3, commit c1743aa4: **GO**. No blocking point, 10 minor ones. All 10 are in revision 4: numbers of 7 digits in the JSON reader; a bootloader that accepts the later post-quantum record; RESTART without a way out; criteria of B3; a limit for the time to "healthy"; the same firmware again; the way of the product record; the hold of the cap; tests for `flash_board.sh`; details of the simulator and the watchdog.

Accepted with this: the bootloader ignores unknown records outside the signed part. It then checks less, but the hash and the signature still cover everything that runs.

## Outcome
Approved with actions for revision 3; revision 4 has these actions. The owner decides on the plan.
