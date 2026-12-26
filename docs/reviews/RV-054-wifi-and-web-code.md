# Review Record RV-054

- **Subject:** code of plan 39 steps 1 to 7 (`sw/app/src/wifi/`, `web/`, `net/`, `button/`, `reset.c`, `event_log.c`, `supervision.c`, `poll_thread.c`, the pages) and its tests, commit `6ec600a`
- **Type:** Code
- **Date:** 2026-12-26  **Reviewer(s):** two stateless reviewer agents, one for security, one for threads, limits and the driver  **Independent?** yes for the findings; no for the resolutions. No human reviewed the code.

The reviewers read the code, the source of Zephyr v4.5.0 and the build files. The security reviewer also sent 3 million random inputs to each reader. The author checked each finding again in the source or in the build.
Numbers with S are from the security review, numbers with T from the other one.

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| T1 | High, on the device | The socket service of Zephyr waits for 5 sockets, and the image permits 3. Its thread ends at the start. Then there is no DHCP server, no DNS and no mDNS: nobody can set the device up. The PC tests have the limit 16 and did not show it | Limit 8 in `wifi_check.conf`. `check_wifi_image.py` counts the need in each image and refuses a smaller limit | Changed |
| T2 | High, on the device | At the start, the main thread reads the stored certificate of the Jenkins server. This needs more than half of its 2048 bytes of stack, on top of what the start uses. The device can crash at each start | The poll thread, with 8192 bytes, reads it. The start waits for the end, so nobody can change the connection before. Mutant `poll-load-main-stack` | Changed |
| S1 | Medium | The browser also sends the cookies of another device that had the same address. Long ones pushed the cookies of Lumnal out: the owner could not log in | The reader keeps only the two cookies of Lumnal. Mutant `cookie-of-others`, and a test of the complete login | Changed |
| T3 | Medium | A device that is on for 25 to 50 days without a join does not start the next join | The port measures only the time since a failed start. Mutant `port-late-clock` | Changed |
| T4 | Low | The supervision did not see a hang in the first call of the radio | The Wi-Fi thread reports before that call | Changed, no test: the first call works in each test |
| S2 | Low | A stranger who changes between two kinds of events can push the others out of the list | The events that a stranger can cause join their older entry, also with others of them between. Mutant `event-flush` | Changed |
| S3 | Low | The page said "logged out" when the device did not answer | The page says that the person is not logged out | Changed |
| S4 | Low | A factory reset counted as complete when an area of the flash did not open. The old secrets can still be there | The reset is not complete. Each start tries again and the ring shows it. Mutant `reset-closed-area` | Changed |
| S5 | Low | The setup password went through the log, which can get another output later | `CONFIG_LOG_PRINTK=n`: it goes only to the console. The image check looks at it | Changed |
| S6 | Low | The page repeats the search for networks without telling that no person asked. This kept a session open | The repeats have the mark | Changed |
| T5 | Low | One lost beacon gave "network not found" | Three tries, as for the other failures | Changed |
| T6 | Low | Some time limits of the driver come out as "the network refused the password" | Not changed. The author does not know which reasons a real router gives. Step R5 of the board procedure writes them down | Open, board |
| T7 | Low | A loss between the join and the address waited for the time limit of 30 s | The port joins again. Mutant `port-loss-before-address` | Changed |
| T8 | Low | When the event "client left" is lost, no other phone can use the setup network | The port asks the driver if the client is there. Mutant `port-client-stays` | Changed |
| T9 | Low | A stop of the setup network that failed was not repeated | It is repeated. Mutant `port-setup-goes-on` | Changed |
| T10 | Low | The name server of the setup had one try | A try each 5 s. Mutant `setup-dns-one-try` | Changed |
| T11 | Low | It is not known what the driver does with a search during a join | Step R12 of the board procedure | Open, board |
| T12 | Low | A device that is set up, and whose identity is damaged, polls but has no web interface. Only the log tells why | Accepted for now: the light goes on, and a factory reset makes a new identity. A light pattern for it needs a decision of the owner | Open |
| T13 | Low | A reset gave no sign of life between two parts of the erase | It does | Changed |
| T14 | Low | The answer to "done" of the setup could get lost, because the network stopped first | The server sends the answer, closes the connection and then stops the network. Mutant `setup-done-at-once` | Changed |
| T15 | Info | The work queue of the system, with 1024 bytes of stack, sends DHCP packets | The stacks are part of the board measurement | Open, board |

The reviewers found no way around the login or the check against other sites, no error with memory, no script in a page, and no way from the home network to the setup. The locks, the DHCP client, the other clocks and the order of writes at a power cut had no finding.

## Limits
- Not checked: the chip, the radio, the libraries of Espressif, the DHCP server and the TCP code of Zephyr.
- T1 and T2 cannot show themselves in the PC tests. The check of the image shows T1. For T2 a test looks at the thread, and only the board shows the real use of the stacks.
- The change to `wifi_radio_esp.c` (T8) compiles, but no test reaches it.

## Outcome
Approved with actions, for the simulation only. This is the verdict of the author after the changes, not of a person. The board procedure must be run before the open rows can close.
