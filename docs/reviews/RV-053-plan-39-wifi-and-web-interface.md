# Review Record RV-053

- **Subject:** `docs/plans/39-wifi-and-web-interface.md`, ADR-0047, ADR-0048, ADR-0049, with the requirement drafts of 2026-12-26
- **Type:** Design
- **Date:** 2026-12-26  **Reviewer(s):** stateless reviewer agents (comprehension; security and failure modes; integration; testability and requirements; readiness)  **Independent?** yes for the findings; no for the resolutions. No human reviewed the plan.

The reviewers read documents and sources. They built and ran nothing.

## Comprehension (revision 1)
The reviewer described the design correctly and gave 25 unclear places. All were made clear in revision 2, or are in the rows below.

## Findings on revision 1
Findings that several reviewers gave are in one row. All three said: not ready.

| # | Severity | Finding | Resolution (revision 2) | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | The setup page without login can be reached from the home network, because Zephyr does not check the interface | `SO_BINDTODEVICE`, check of the client address, N12, board step. The source confirms the finding | Changed |
| 2 | Critical | A reset leaves old keys and passwords in the flash: a save keeps the image before it | New operation "purge" for both resets; N9 searches the raw flash | Changed |
| 3 | Critical | The factory reset needs the radio before the radio runs | The reset removes the key; the start makes the new one | Changed |
| 4 | High | A flash fault opens the setup network | Third start result "fault" | Changed |
| 5 | High | With the light off, the user does not see a reset | A press of 5 s switches the light on. No change of SYS-058 | Changed, other solution |
| 6 | High | Damage of the identity area makes the label wrong | Two copies of the passphrase (ADR-0049) | Changed |
| 7 | High | The retry of a reset that cannot be saved has no memory | The request is in RAM that survives a restart | Changed |
| 8 | High | Another web site can send the setup form | `Origin` check in setup mode also | Changed |
| 9 | High | The state table has no exit for a failed save and for a lost link | `W_SAVE`, `W_CHANGE_SAVE` | Changed |
| 10 | High | A home network with 192.168.4.x collides | The access point stops after the save | Changed |
| 11 | High | The button has no pull-up | `GPIO_PULL_UP`, build check | Changed |
| 12 | High | The driver cannot disconnect a second client through `wifi_mgmt` | One Espressif call in the port file | Changed |
| 13 | High | The RAM trial had no WPA3, no PBKDF2 and no dynamic host name | Built again: 32 192 bytes free in place of 36 000 | Changed |
| 14 | High | The phone gets no DNS server | Option of the DHCP server | Changed |
| 15 | High | The ring counts down at a factory reset, so the user releases too late | Steady pattern "release now" | Changed |
| 16 | High | SYS-003 (1 s) conflicts with one worker (5 s) | Amendment for the owner | Open (owner) |
| 17 | High | A change of the password needs two hashes in 3 s | [0.8] s for each hash | Changed |
| 18 | High | System requirements go for approval without a test | Table 6.5. The procedures come with each step | Changed |
| 19 | High | SW-030: 60 s is not possible | [95] s | Changed |
| 20 | Medium | Accepted ADRs were changed in place | ADR-0049; ADR-0047 says what it replaces | Changed |
| 21 | Medium | The trials cannot be audited | Report in `docs/verification/reports/` | Changed |
| 22 | Medium | SYS-026 (25 % free) has no position | Question Q4 | Open (owner) |
| 23 | Medium | No supervision of network threads, no record of logins | SW-035, SW-036 | Changed |
| 24 | Medium | 401 against `{"login":true}` | 401 | Changed |
| 25 | Medium | The port does not fit the driver (off, DHCP, events of an old attempt) | Table of the port in 5.3 | Changed |
| 26 | Medium | Closing sockets from another thread | Only the worker does it | Changed |
| 27 | Medium | Password checks in a session have no limit | One function, same counts | Changed |
| 28 | Medium | Setup gives the user no clear result; hidden networks | Patterns "ready" and "setup failed"; typed name | Changed |
| 29 | Medium | Read-back and reset of the button overlap | A press in the first 10 s has one function only | Changed |
| 30 | Medium | Network code of others is not tested | RISK-075, board step | Changed, rest open (owner) |
| 31 | Low | The certificate has another name than the network | Same name | Changed |

## Readiness check of revision 2
A fresh reviewer said NO-GO, with 9 blocking and 5 other findings.

| # | Severity | Finding | Resolution (revision 3) | Status |
|---|----------|---------|------------|--------|
| B1 | High | A link lost during a save is forgotten | Table and struct | Changed |
| B2 | High | No interface to purge the identity | `identity_purge` | Changed |
| B3 | High | Life of the reset word not defined | Section 4.7; exception in SYS-041 | Changed |
| B4 | High | Records of one setup can be split; a refused network stays in RAM | `cfg_service_set_all`, old records back | Changed |
| B5 | High | The poll has no online switch and no time server of DHCP | `poll_thread_online`, N14 | Changed |
| B6 | High | Nothing keeps the current cap at DEFAULT | `power_cap_zephyr_hold`, N15 | Changed |
| B7 | High | Types and functions missing | Section 5.3 | Changed |
| B8 | High | The setup tests cannot run with a fixed address | Options for address and ports | Changed |
| B9 | Medium | Two body limits | SW-032 | Changed |
| N1 to N4 | Medium | Unfinished reset, hour of the supervision, events of the driver, test of the label line | Sections 4.2, 4.11, 5.3, P9, P10 | Changed |
| N5 | Low | This record did not exist | Written | Changed |

## Readiness check of revision 3
Another fresh reviewer said NO-GO for rows 1 and 2, and: "With the text of rows 1 and 2 in the plan, my answer is GO."

| # | Severity | Finding | Resolution (revision 4) | Status |
|---|----------|---------|------------|--------|
| 1 | High | A new address from the router is not seen while the link stays | Event for a lost address; test in P3 | Changed |
| 2 | High | A second device gets no address in setup for a day | DHCP server starts again when a client leaves; board step | Changed |
| 3 | Medium | No way from `W_ONLINE` to `W_CHANGE` in the table | Row and 409 | Changed |
| 4 | Medium | The driver gives false "refused" events | Port table | Changed |
| 5 | Medium | SYS-016 asks for 401 on the page itself | Amendment for the owner | Open (owner) |
| 6 | Low | A press of more than 20 s switches the light on | Criterion of SYS-017 | Changed |

## Verdict
Ready for the decision of the owner. Revision 4 has the texts of rows 1 and 2. No reviewer read revision 4 again.
Open for the owner: the amendments, questions Q1 to Q4 of the plan, and RISK-072 to RISK-075.

**Later:** the owner approved the plan on 2026-12-26 (D123). RISK-072 to RISK-075 are still drafts.
