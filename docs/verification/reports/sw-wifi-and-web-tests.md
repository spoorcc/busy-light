# Evidence: tests of Wi-Fi, setup and the web interface on a PC (plan 39)

- **Date:** 2026-12-26. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware or over Wi-Fi. This report grows with each step of plan 39.
- **Basis:** plan 39 revision 4, ADR-0039, ADR-0047, ADR-0048, ADR-0049, SW-002, SW-026, SW-030 to SW-036.
- **Environment:** Zephyr v4.5.0, host gcc, `native_sim/native/64`; Zephyr SDK 1.0.1 and Espressif QEMU for the ESP32-C3. The commands of `scripts/ci_sw.sh` and `scripts/ci_sim.sh` were run one by one, not the scripts as a whole. The simulation tests ran in four parts at the same time.
- **Review:** no agent and no person has reviewed the code of this plan. Step 8 of the plan has a review by agents.

## Step 1: one connection at a time

Code: `sw/app/src/net/http_request.[ch]`, `push_http.[ch]`, `net_server.[ch]`, `net_limit.[ch]`.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 470 of 470 cases passed |
| - | Coverage of `http_request.c`, `push_http.c` and `net_limit.c` | 100 % of lines and branches |
| - | Coverage of `net_server.c` | 100 % of lines, 87 % of branches (89 of 102; the log macros of Zephyr count here) |
| - | The changed suites, `identity` and `poll_client` with ASan, LSan and UBSan | 81 of 81 cases passed |
| - | Mutants of this step, and `net-limit-ignored` | 6 of 6 killed |
| N4 | Requests cut in pieces of 1 and 7 bytes, two and three requests in one packet, each header two times or too long, the exact limits, 20 000 changed requests | Passed. The cut never changed the answer |
| N1 | All tests of push and poll in the simulation, with a TLS heap of 60 000 bytes | 84 of 84 passed |
| SW-026 | A client with half a request, then a correct message | The message got 200 after the limit of 3 s, within 5 s |
| SW-026 | A silent client after the handshake, then a correct message | The silent client lost its connection after 1 s, and the message got 200 |
| - | Image for the ESP32-C3 with push and poll, without Wi-Fi | Builds. Static RAM of `src/net/`: 13 694 bytes. The limit in `scripts/sim_target.sh` went from 28 672 to 16 384 |
| - | Image for the ESP32-C3 in QEMU | Booted once and ran for 20 s without a reset |

The tests of the time limits use the clock of the simulation or allow 0.7 s for the PC. The time of a TLS handshake on the ESP32-C3 is not known (plan 39, A2).

## Step 2: the Wi-Fi thread, the start and the setup passphrase

Code: `sw/app/src/wifi/`, `src/web/web_hash.[ch]`, `src/net/identity.[ch]`, `src/app_start.[ch]`, `src/cfg/cfg_records.[ch]`, `cfg_service.[ch]`, `src/poll/poll_thread.[ch]`, `src/sim/sim_wifi.[ch]`. The radio is simulated (`wifi_port_sim.c`). **No code for the radio of the ESP32-C3 exists yet.**

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 519 of 519 cases passed |
| - | All suites with ASan, LSan and UBSan | 519 of 519 cases passed |
| - | Coverage of `wifi_plan.c`, `wifi_record.c`, `cfg_records.c`, `connection.c` | 100 % of lines and branches |
| - | Coverage of `wifi_thread.c`, `wifi_store.c`, `web_hash.c`, `poll_thread.c`, `cfg_service.c` | 100 % of lines. Not all branches: for example, no test has a full settings area at the moment of the save |
| - | Mutants of this step, and the changed older ones | 17 of 17 killed |
| N1, N2 | States and records | Passed: each state and input, 200 000 random events, 10 000 changed records |
| N6 | The hash of the web password | The two known answers of RFC 7914 section 11 are correct |
| N10 | The passphrase | 1000 different ones, 32 characters in use. A damaged identity area and a damaged record: the same passphrase comes back from the settings. No radio: no identity |
| N14 | The poll without a network | No poll before the network and after a loss. A result over a lost network does not count. The three time servers in their order |
| N15 | The start and the save | No erase after the start of the radio, and the watchdog is fed during a scan of 5 s. The current stays at the low level until the end of the start. A power cut in each part of a save: all records or none. A setup or a change that is not saved leaves the old settings |
| P3 | Loss of the network in the running simulation, 5 s and 5 min; the router refuses the password or gives no address | The device came back by itself, and never opened the setup network. A change of the address is not tested yet |
| P9 | The label line at the first start of a new device | One time. The second start does not write it. The line after a press of the button comes with step 6 |
| - | All simulation tests | 142 of 142 passed, in parts, each in the last run that had it |
| - | Images for the ESP32-C3, without Wi-Fi | Build. Static RAM of `src/net/`: 13 926 of 16 384 bytes; of the poll: 20 361 of 20 480 bytes. QEMU: booted once and ran for 20 s |

**Not run:** a real radio, the random numbers and the time of a hash on the chip, the setup page (step 3).

## Step 3: the setup of a new device

Code: `sw/app/src/net/setup_net.[ch]`, `net_server.[ch]`, `text_out.[ch]`, `src/web/web_setup.[ch]`, `web_json.[ch]`, `src/wifi/captive_dns.[ch]`, `wifi_thread.[ch]`, `sw/app/web/`, `scripts/web_page.py`. The radio is still simulated.

| Plan row | Step | Result as observed |
|---|---|---|
| N12 | Two interfaces of the Zephyr IP stack, one with the setup network and one with the network of the user | Without the binding to the interface, the network of the user reaches the setup page: the danger is real. With the binding it gets no answer on port 80 and 53, also with a source address of the setup network |
| - | All suites with gcov | 553 of 553 cases passed |
| - | All suites with ASan, LSan and UBSan | 553 of 553 cases passed |
| - | Coverage of `captive_dns.c`, `web_json.c`, `text_out.c`, `http_request.c`, `push_body.c` | 100 % of lines and branches |
| - | Coverage of `net_server.c`, `setup_net.c`, `wifi_thread.c`; `web_setup.c` | 100 % of lines; 144 of 145 lines. The open line is the answer 500 for a text that does not fit, which no input reached |
| - | Mutants of this step | 9 of 9 killed |
| N3 | Name server for the page | Passed: IPv4 and other questions, two questions, each cut, 100 000 random packets |
| P1 | Setup of a new device in Chromium, with a wrong password first | The page told the reason and kept the form. After the correct password it showed the address, and the fingerprint of the certificate that the push receiver then used |
| P6 in part, P11 in part | The setup page at 360 and 1100 px | No finding of the measuring script: no sideways scroll, small text, small control or low contrast. The assistant looked at the pictures. A script that the test added did not run. A network name with markup was shown as text. The page has no address of another server, and the policy permits none |
| ADR-0048 | The ports during the change from setup to the network | The port without TLS and the port with TLS were never open at the same time |
| - | All simulation tests | 151 of 151 passed, in five parts at the same time |
| - | Images for the ESP32-C3, without Wi-Fi | Build. Static RAM of `src/net/`: 14 513 of 16 384 bytes; of the poll: 20 361 of 20 480 bytes. QEMU: booted once and ran for 20 s |

**Not run:** a phone (Android, iOS) with its own check for a sign-in page, a browser other than Chromium, a real radio, a screen reader, and a person who did not write the page.

## Step 4: the login and the requests of the web interface

Code: `sw/app/src/web/web_login.[ch]`, `web_api.[ch]`, `web_answer.[ch]`, `web_hash.[ch]`, `jenkins_api.[ch]`, `src/event_log.[ch]`, and changes in `identity.c`, `push_http.c`, `net_server.c` and `wifi_thread.c`. The page itself is step 5.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 585 of 585 cases passed |
| - | All suites with ASan, LSan and UBSan | 585 of 585 cases passed |
| - | Coverage of `web_login.c`, `web_json.c`, `text_out.c`, `http_request.c`, `push_http.c` | 100 % of lines and branches |
| - | Coverage of `web_api.c`, `event_log.c`, `net_server.c`; `web_answer.c`, `jenkins_api.c` | 100 % of lines; `web_answer.c` 73 of 74. The open line is the answer 500 for a text that does not fit |
| - | Mutants of this step | 14 of 14 killed. The first run found that no test saw work that ran again after the next connection. A test for it was added |
| N5 | Sessions, both time limits, a third login, marks, five wrong passwords | Passed |
| N7 | Each request without a session, with only a mark, from another origin, without the token against forgery, with another type and way | 401, 403, 415 and 405, and nothing was changed |
| P4 | Another network from the web interface | A wrong password: back in the first network, with the reason. A correct one: joined |
| P6 | Attacks over TLS | Five wrong passwords stop a stranger for 60 s. A browser with a mark could still log in, also after a restart of the device. Cookies of before a logout did not work. Plain HTTP on the port gave no data. `POST reset` comes with step 6 |
| P7 in part | An open page with ten push messages together; a silent client; half a request | Each answer within 5 s, and within 1 s without another client. The hash takes no time in the simulation, so its 0.8 s are not in this result |
| P8 | A new push token | The old one got 401 and the new one 200, also after a restart |
| P10 in part | The log and the state after logins and changes | No password, token or session id in them |
| - | All simulation tests | 161 of 161 passed, in five parts at the same time. In an earlier run beside builds of the firmware, 29 tests in two of the parts failed or did not start in time. They passed when nothing else ran |
| - | Images for the ESP32-C3, without Wi-Fi | Build. Static RAM of `src/net/`: 14 577 of 16 384 bytes; of the poll: 20 361 of 20 480 bytes. QEMU: booted once and ran for 20 s |

**Not run:** a board, a real browser with these requests (step 5), and the time of a login on the chip.

## Step 5: the page of the web interface

Code: `sw/app/web/web.html`, `web.css`, `web.js`, `common.js` and `scripts/web_page.py`. The page shares its look and its list of networks with the setup page.

| Plan row | Step | Result as observed |
|---|---|---|
| P5 | The page in Chromium at 360 px: login, light, name, Jenkins, token, password, network, logout | Passed. The command that the page gives for a new token was run with `curl`: answer 200. The texts of the page have an entry for each name that the firmware can send |
| P5, P11 | Each screen at 320, 360 and 1100 px with the measuring script | No finding after one correction: a long name was cut at 320 px |
| P11 | The assistant looked at pictures of all screens at 360 and 1100 px | Corrected: an example in an empty field looked like a value; the button of the login was far from its field |
| P5 | Text with markup in a network name | Shown as text. A script that the test added did not run. The page asked no other server |
| - | Defects that the tests found | The page did not go back to the list after a change of the network. The setup page could show the list again when the device had not begun to join. Both corrected |
| - | Unit suites `web_api`, `web_setup` with gcov, and with ASan, LSan and UBSan | 26 of 26 cases passed, in both builds |
| - | All simulation tests | 175 tests. In the full run 173 of 174 passed: one test of the push receiver expected 404 for a message to `/`, where the page now is. The test now wants 405 there and 404 for an unknown address. Both passed |
| - | Size of both pages, compressed | Setup 5 731 bytes, web interface 11 126 bytes. The limit is 20 480 for each |

**Not run:** Firefox, Safari and a real phone; a screen reader; a person who did not write the page; a board.

## Step 6: the button, the resets, the light patterns and the supervision

Code: `sw/app/src/button/`, `reset.[ch]`, `restart_hw.[ch]`, `device_pattern.[ch]`, `supervision.[ch]`, `cfg/cfg_store.[ch]`, `app_start.c`, `frame_mux.c`, and changes in `web_api.c`, `wifi_thread.c` and the page.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 641 of 641 cases passed. Then 4 cases were added, and their suites passed again |
| - | All suites with ASan, LSan and UBSan | 638 of 644 cases passed, no finding of the sanitizers. The 6 failed cases were in `app_start`: a new test used a wrong time and left its state for the next ones. After the correction, `app_start`, `reset`, `cfg_store` and `restart_hw` passed: 109 of 109 |
| - | Coverage of `button.c`, `device_pattern.c`, `supervision.c`, `restart_hw.c`, `frame_mux.c` | 100 % of lines and branches |
| - | Coverage of `reset.c`; `cfg_store.c` | 106 of 107 lines, 67 of 72 branches: the open ones are records that do not fit, which no test reached. `cfg_store.c`: 100 % of lines, one branch open, for which a case was added |
| - | Mutants of this step, and the changed older ones | 23 of 23 killed at the end. The first run found two gaps in the tests: the passphrase in a power cut, and a reset that is not possible. Tests were added |
| N8 | Each limit of the press, bounce, a stuck button, a press in the first 10 s | Passed |
| N9 | Both resets with a power cut in each byte of a write and each part of an erase, in each of the three areas, also with bits that read as 0 or 1 by chance | The next start completed the reset, or nothing had changed. The passphrase of the label was the same in all cases. A search of the raw flash found no old secret after a complete reset |
| N9 | Stores that are full, locked or damaged; a sector that cannot be erased | The factory reset works. With the bad sector it says that it is not complete, each start tries again, and the ring shows "connection lost" |
| N11 | Frames of all patterns against a list written by hand; brightness 10, 50 and 100 % | Passed. The assistant looked at pictures of two patterns in the simulation |
| N13 | A network thread that hangs | One restart after 60 s, no second one within the hour, and the light goes on. The test uses the main loop with a thread that never reports. No test stops a thread of the complete firmware |
| P9 | The button through the panel, setup again, the factory reset by the button and by the web interface | Passed. After "setup again" the token and the name were the same and the old web password was refused. After a factory reset the token and the certificate were new |
| P9 | The label line after a press of 3 s in the first 10 s | Written, and the same as at the first start |
| P10 | A search of the flash file after both resets for the Wi-Fi password, the network and the push token | Not found |
| P5, P11 | The new parts of the page at 320, 360 and 1100 px | No finding of the measuring script. The assistant looked at the pictures and corrected the colour of the tick box |
| - | All simulation tests | 182 tests. In the full run 181 passed. One test expected that a device with a damaged settings area joins its network; now it opens its setup. The test was changed, and its file passed: 50 of 50 |
| - | Images for the ESP32-C3, without Wi-Fi | Build. Static RAM of `src/net/`: 14 581 of 16 384 bytes; of the poll: 20 365 of 20 480 bytes. QEMU: booted once and ran for 20 s |

**Not run:** the button, the pull-up and a restart on the chip; that its RAM keeps the request over a restart; the blind test of the patterns with people.

## Step 7: the Wi-Fi code for the chip

Code: `sw/app/src/wifi/wifi_port_zephyr.c`, `wifi_radio_esp.c`, changes in `wifi_thread.c`, `sw/app/wifi_check.conf` and `scripts/check_wifi_image.py`.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 674 of 674 cases passed |
| - | All suites with ASan, LSan and UBSan | 674 of 674 cases passed, no finding |
| - | `wifi_port_zephyr.c` on the real IP stack, DHCP server and DHCP client of Zephyr, with a false driver | 23 of 23 cases. 265 of 268 lines, 138 of 146 branches. The open lines are errors of Zephyr calls |
| P3 in part | The router gives another address while the link stays | The server and the poll use the new one. Tested in the suite `wifi_thread`, not in the complete firmware |
| - | Defect that the tests found | The refusal of a join by the driver can also come as a late event. The port counted it as the end of the next join. Corrected |
| - | Mutants of this step | 8 of 8 killed |
| 6.3 | Image for the ESP32-C3 with Wi-Fi, web interface, push and poll | Builds. Static RAM 358 832 of 364 000 bytes (378 640 exist). `src/web`, `src/wifi` and `src/net`: 31 559 of 40 960 bytes. Flash 899 812 of 1 376 256 bytes. All options are set, the button has its pull-up, and no code of the simulation is in it |
| 6.3 | First build of this image | Static RAM 367 584 bytes: over the limit. The tables of AES went to the flash, which saves 8 KB |
| - | Images without Wi-Fi | Build. Wi-Fi is not in them. QEMU: booted once and ran for 20 s |
| - | All simulation tests | 182 of 182 passed |

**Not run:** the Wi-Fi image on a chip or in QEMU, a radio, and `west blobs fetch` of all libraries. The network of the assistant refuses the libraries of the other chips. The build here used the 8 libraries of the ESP32-C3, each with a correct SHA-256, and the check of the others was off. The first run in CI must show that the fetch works. The free heap at run time is not known: the static RAM holds a heap of 55 660 bytes for the Wi-Fi library and the system, and one of 60 000 bytes for TLS. Nobody saw yet if they are large enough, so **the measurement on a board decides if this chip is enough** (RISK-072).

## Step 8: the code review, the measurement image and the documents

Code: the corrections of [RV-054](../../reviews/RV-054-wifi-and-web-code.md), `sw/app/src/measure.[ch]`, `measure.conf` and `dev_board.overlay`.

| Plan row | Step | Result as observed |
|---|---|---|
| - | Two reviews of the code by agents | 21 findings, two of them high. Both high ones exist only on the chip, and no test on the PC showed them. RV-054 has each resolution; four rows are open |
| - | All suites with gcov | 675 of 681 cases passed. The 6 failed cases were two tests of `app_start`, in three builds: they opened one area of the flash, and a factory reset now needs all three. The firmware opens the three. After the correction of the tests, `app_start` passed: 38 of 38 |
| - | All suites with ASan, LSan and UBSan | 681 of 681 cases passed, no finding |
| - | Coverage | 7 928 of 7 956 lines, 5 507 of 5 590 branches. `measure.c` has 11 of 19 lines: the open ones write the free memory of the chip |
| - | Mutants of this step | 12 of 12 killed. The first run found a gap in the test of a reset with a closed area; the test was extended |
| - | All simulation tests | 185 of 185 passed |
| 6.3 | Image for the ESP32-C3 with Wi-Fi | Builds. Static RAM 358 528 of 364 000 bytes, flash 899 668 bytes. The socket service needs 5 sockets and has 8; before the review it had 3 |
| 6.4 | Image for the measurement on the development board | Builds. Static RAM 363 472 of 364 000 bytes, so almost no room for more |
| - | The console | Defect that the author found: the image for our board wrote the label line to pins that our board does not connect. Now it goes to the USB of the chip, and the build checks this |
| - | Images without Wi-Fi | Build. QEMU: booted once and ran for 20 s |

**Not run:** each step of the [board procedure](../wifi-board-procedure.md), because the board arrives on 2026-12-31; the user documents with a person who did not write them (TC-397); the fetch of all Wi-Fi libraries, as in step 7. Nobody saw the console on the USB of the chip.
