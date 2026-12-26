# Evidence: tests of Wi-Fi, setup and the web interface on a PC (plan 39)

- **Date:** 2026-12-26. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware or over Wi-Fi. This report grows with each step of plan 39.
- **Basis:** plan 39 revision 4, ADR-0039, ADR-0047, ADR-0048, ADR-0049, SW-002, SW-026, SW-030 to SW-034.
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
