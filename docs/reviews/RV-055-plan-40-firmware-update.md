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

## Implementation readiness
See the end of this record.

## Outcome
Rejected for revision 1. Revision 2 has the changes above.
