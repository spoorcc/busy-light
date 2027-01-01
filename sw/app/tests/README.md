# Tests

Every code change in `sw/` is accompanied by tests here (Zephyr ztest, run via `west twister -T sw/app/tests`).
Each test cites the `TC-nnn` it implements. See `docs/process/verification-strategy.md`.

| Suite | Platform | Cases | Covers |
|-------|----------|-------|--------|
| `power_cap/` (`lumnal.power_cap`) | `native_sim/native/64` | 59 | `sw/app/src/power_cap.c`: TC-105 to TC-110 at unit level (SW-005, SW-006, SW-007, SW-008, SW-009, SW-010), explicit clock, fake store |
| `led_out/` (`lumnal.led_out`) | `native_sim/native/64` | 20 | `sw/app/src/led_out.c`: TC-111 (SW-011), one-LED exhaustive, 10 million random frames, a recording driver stub |
| `power_cap_zephyr/` (`lumnal.power_cap_zephyr`) | `native_sim/native/64` | 22 | `sw/app/src/power_cap_zephyr.c`, `app_config.c`: Kconfig values, pins, call order, edges, watchdog feed, `led_out` hookup. GPIO emulator; `fakes.c` replaces `power_cap_hw.c` |
| `sim_state/` (`lumnal.sim_state`) | `native_sim/native/64` | 11 | `sw/app/src/sim/sim_state.c`: TC-037 (SYS-037), the state of the simulation panel |
| `flow_parse/` (`lumnal.flow_parse`) | `native_sim/native/64` | 13 | `sw/app/src/flow/flow_parse.c`, `flow_export.c`: TC-352, TC-353, TC-356 (SW-012, SW-013, SYS-059), the corpus and the fuzz loop |
| `flow_validate/` (`lumnal.flow_validate`) | `native_sim/native/64` | 17 | `sw/app/src/flow/flow_validate.c`, `flow_desc.c`, the stored form: TC-352, TC-353, TC-364 (SW-012, SW-013, SW-017) |
| `flow_hosts/` (`lumnal.flow_hosts`) | `native_sim/native/64` | 5 | `sw/app/src/flow/flow_hosts.c`, `flow_credentials.c`: TC-358, pure cases (SW-014) |
| `flow_engine/` (`lumnal.flow_engine`) | `native_sim/native/64` | 28 | `sw/app/src/flow/flow_engine.c`, `flow_nodes_logic.c`: TC-351, TC-360, TC-361, TC-366, TC-367 (SYS-056, SYS-062, SW-015, SW-019, SW-020), a reference interpreter with random graphs |
| `flow_presets/` (`lumnal.flow_presets`) | `native_sim/native/64` | 11 | `sw/app/src/flow/presets/` on the engine: TC-359 (SYS-061), without the LED frames |
| `cfg_store/` (`lumnal.cfg_store`) | `native_sim/native/64` | 56 | `sw/app/src/cfg/cfg_store.c`: TC-371, TC-373 (SW-023, SW-025), a fake flash that cuts the power and leaves bits half written, more than 100 000 random cuts |
| `cfg_records/` (`lumnal.cfg_records`) | `native_sim/native/64` | 10 | `sw/app/src/cfg/cfg_records.c`, `crc32.c`: TC-371 (SW-023) |
| `cfg_service/` (`lumnal.cfg_service`) | `native_sim/native/64` | 21 | `sw/app/src/cfg/cfg_service.c`: TC-371 to TC-373 (SW-023, SW-024, SW-025), the states of plan 33 section 4.3 |
| `cfg_flash/` (`lumnal.cfg_flash`) | `native_sim/native/64` | 3 | `sw/app/src/cfg/cfg_flash_zephyr.c` with the service on the simulated flash: TC-371 to TC-373 (SW-023, SW-024, SW-025), no erase in operation |
| `flow_thread/` (`lumnal.flow_thread`) | `native_sim/native/64` | 15 | `sw/app/src/flow_thread.c`: the load, the lock, the push of a value (SYS-040) and the results of a poll (TC-007, TC-010; SYS-007, SYS-010) |
| `app_start/` (`lumnal.app_start`, `.push`, `.poll`, `.radio_limit`) | `native_sim/native/64` | 11 | `sw/app/src/app_start.c`, `app_frame.c` with the real service, flows and power cap: TC-371, TC-372 (SYS-019, SW-023, SW-024) |
| `push_body/` (`lumnal.push_body`) | `native_sim/native/64` | 7 | `sw/app/src/net/push_body.c`: the JSON body, each limit and cut, 10 000 changed inputs (SYS-040, SYS-005) |
| `http_request/` (`lumnal.http_request`) | `native_sim/native/64` | 12 | `sw/app/src/net/http_request.c`: each header, limit and cut, more requests in one packet, 20 000 changed inputs: TC-392 (SW-032) |
| `push_http/` (`lumnal.push_http`) | `native_sim/native/64` | 13 | `sw/app/src/net/push_http.c` with `http_request.c`: token, a new token, rate, limits and answers, the last event, 10 000 changed inputs (SYS-004, SYS-005, SYS-040) |
| `identity/` (`lumnal.identity`) | `native_sim/native/64` | 14 | `sw/app/src/net/identity.c` with the fake flash and chosen random numbers, the name in the certificate the two copies of the passphrase, and a new token: TC-382, TC-393 (SW-027, SW-033) |
| `net_limit/` (`lumnal.net_limit`) | `native_sim/native/64` | 8 | `sw/app/src/net/net_limit.c`: the time limits for a server or client that never stops, and for TCP: TC-381, TC-387 (SW-026, SW-028, RV-050) |
| `net_server/` (`lumnal.net_server`) | `native_sim/native/64` | 15 | `sw/app/src/net/net_server.c` with sockets that fail or are slow, more requests in one connection, a port that does not open, the change between setup and TLS, clients outside the setup network, and work after an answer: TC-381, TC-392 (SW-026, SW-032) |
| `setup_net/` (`lumnal.setup_net`) | `native_sim/native/64` | 6 | `sw/app/src/net/setup_net.c` with two network interfaces: the network of the user cannot reach the setup page or the name server: TC-392 (SYS-042) |
| `stack_guard/` (`lumnal.stack_guard`) | `native_sim/native/64` | 3 | `sw/app/src/stack_guard.c` with false registers: the limit of each kind of stack and a hit: TC-399 (SW-037). The overflow itself is a test on a board: `sw/app/board_tests/` |
| `text_out/` (`lumnal.text_out`) | `native_sim/native/64` | 4 | `sw/app/src/net/text_out.c`: texts of the answers, JSON and UTF-8: TC-394 (SW-034) |
| `web_json/` (`lumnal.web_json`) | `native_sim/native/64` | 7 | `sw/app/src/web/web_json.c`: the bodies that the pages send, 100 000 changed bodies: TC-389, TC-394 (SYS-012) |
| `web_setup/` (`lumnal.web_setup`) | `native_sim/native/64` | 10 | `sw/app/src/web/web_setup.c`: each request of the setup page, and the requests that it refuses: TC-389, TC-394 (SYS-012, SYS-039) |
| `wifi_plan/` (`lumnal.wifi_plan`) | `native_sim/native/64` | 9 | `sw/app/src/wifi/wifi_plan.c`: each state, input and time limit, 200 000 random events: TC-389 (SW-030) |
| `wifi_record/` (`lumnal.wifi_record`) | `native_sim/native/64` | 5 | `sw/app/src/wifi/wifi_record.c`: the stored network and the form, 10 000 changed records: TC-389 (SW-030, SYS-012) |
| `captive_dns/` (`lumnal.captive_dns`) | `native_sim/native/64` | 5 | `sw/app/src/wifi/captive_dns.c`: questions, cut packets, 100 000 random packets: TC-389 (SYS-012) |
| `wifi_thread/` (`lumnal.wifi_thread`) | `native_sim/native/64` | 24 | `sw/app/src/wifi/wifi_thread.c`, `wifi_store.c` with the real plan and settings, a false radio and a false flash: setup, a save that fails, loss, change, start, scan, which server is on, and the events, a new address, the name: TC-389 (SW-030, SYS-012) |
| `wifi_port/` (`lumnal.wifi_port`, `.limit`) | `native_sim/native/64` | 33 | `sw/app/src/wifi/wifi_port_zephyr.c` on the real IP stack, DHCP server and DHCP client of Zephyr, with a false driver that has the rules of the ESP32 driver: join, loss, the reasons, scan, one client in the setup network: TC-389 (SW-030, SYS-012, SYS-013) |
| `measure/` (`lumnal.measure`, `lumnal.measure.net`) | `native_sim/native/64` | 2 | `sw/app/src/measure.c`: the lowest free memory and the free network packets, for the measurement on a board: TC-102 (SW-002) |
| `web_login/` (`lumnal.web_login`) | `native_sim/native/64` | 9 | `sw/app/src/web/web_login.c` with the real hash: sessions, their ends, a third login, five wrong passwords, the marks of known browsers: TC-039, TC-390 (SYS-016, SYS-039, SW-031) |
| `web_api/` (`lumnal.web_api`) | `native_sim/native/64` | 18 | `sw/app/src/web/web_api.c`, `web_answer.c`: each request of the web interface, each one without a login and from another site, the longest state: TC-016, TC-039, TC-390, TC-392, TC-396 (SYS-004, SYS-015, SYS-016, SW-018, SW-031) |
| `jenkins_api/` (`lumnal.jenkins_api`) | `native_sim/native/64` | 3 | `sw/app/src/web/jenkins_api.c`: the JSON of the connection to a Jenkins server, for the panel and the web interface: TC-037, TC-390 (SW-029) |
| `event_log/` (`lumnal.event_log`) | `native_sim/native/64` | 2 | `sw/app/src/event_log.c`: the list of events: TC-396 (SW-036) |
| `button/` (`lumnal.button`) | `native_sim/native/64` | 5 | `sw/app/src/button/button.c`: each limit of the time, bounce, a stuck button, the first 10 s: TC-017, TC-391 (SYS-017) |
| `device_pattern/` (`lumnal.device_pattern`) | `native_sim/native/64` | 4 | `sw/app/src/device_pattern.c`: the frames against a list written by hand: TC-018 (SYS-018) |
| `reset/` (`lumnal.reset`) | `native_sim/native/64` | 13 | `sw/app/src/reset.c` with the real store: both resets, a power cut in each unit of work, full, locked and damaged stores, a search of the raw flash: TC-041, TC-391, TC-393 (SYS-041, SW-033) |
| `restart_hw/` (`lumnal.restart_hw`) | `native_sim/native/64` | 3 | `sw/app/src/restart_hw.c`: the values that survive a restart: TC-391, TC-395, TC-407 (SYS-041, SW-035, SW-045) |
| `radio_limit/` (`lumnal.radio_limit`) | `native_sim/native/64` | 6 | `sw/app/src/wifi/radio_limit.c`: the order of the calls, each fault, and the next try: TC-407 (SW-045) |
| `supervision/` (`lumnal.supervision`) | `native_sim/native/64` | 4 | `sw/app/src/supervision.c`: a thread that hangs, at most one restart in an hour: TC-395 (SW-035) |
| `web_hash/` (`lumnal.web_hash`) | `native_sim/native/64` | 6 | `sw/app/src/web/web_hash.c`: the known answers of RFC 7914, a mark, the record: TC-390 (SW-031, SYS-034) |
| `sim_wifi/` (`lumnal.sim_wifi`) | `native_sim/native/64` | 3 | `sw/app/src/sim/sim_wifi.c`: the networks of the simulated radio: TC-037 (SYS-037) |
| `connection/` (`lumnal.connection`) | `native_sim/native/64` | 10 | `sw/app/src/poll/connection.c`: the rules of address, login and certificate, when the token stays, the record, 10 000 changed records: TC-388 (SW-029, SYS-030) |
| `jenkins_body/` (`lumnal.jenkins_body`) | `native_sim/native/64` | 8 | `sw/app/src/poll/jenkins_body.c`: answers of a real Jenkins, each value, depth and cut, 10 000 changed inputs: TC-387 (SYS-007) |
| `poll_http/` (`lumnal.poll_http`) | `native_sim/native/64` | 14 | `sw/app/src/poll/poll_http.c`: the request, the codes, three kinds of length, the limits, 10 000 changed inputs: TC-387 (SYS-007, SW-014, SW-028) |
| `poll_plan/` (`lumnal.poll_plan`) | `native_sim/native/64` | 7 | `sw/app/src/poll/poll_plan.c`: the wait after each result, the stop after three refused logins: TC-387 (SYS-006, SYS-010, SW-028) |
| `poll_lookup/` (`lumnal.poll_lookup`) | `native_sim/native/64` | 4 | `sw/app/src/poll/poll_lookup.c`: the address of a server, and each refused address: TC-358 (SW-014) |
| `poll_clock/` (`lumnal.poll_clock`) | `native_sim/native/64` | 1 | `sw/app/src/poll/poll_clock.c`: when it asks for the time, and which answer is good: TC-387 (SYS-031, SW-028) |
| `poll_cert/` (`lumnal.poll_cert`) | `native_sim/native/64` | 4 | `sw/app/src/poll/poll_cert.c`: authority, self-signed or refused, the shown name, 10 000 changed certificates: TC-387 (SYS-030, SYS-031). It needs `openssl` for the build |
| `poll_client/` (`lumnal.poll_client`) | `native_sim/native/64` | 12 | `sw/app/src/poll/poll_client.c`: one poll with sockets that fail or are slow, an error at each step, no login after a change: TC-387, TC-358 (SYS-007, SYS-030, SW-014, SW-028) |
| `poll_thread/` (`lumnal.poll_thread`) | `native_sim/native/64` | 18 | `sw/app/src/poll/poll_thread.c` with the real plan and store, a false client and a false flash: times, changes and removal during a poll, three refused logins, refused connections, the start: TC-387, TC-388, TC-006, TC-010 (SYS-006, SYS-010, SW-028, SW-029) |
| `tls_lock/` (`lumnal.tls_lock`) | `native_sim/native/64` | 3 | `sw/app/src/net/tls/tls_lock.c`: the TLS library locks its heap and its keys, and another thread waits: TC-381, TC-387 (SW-026, SW-028) |
| `cfg_common/` | none | none | The fake flash |
| `flow_corpus/`, `flow_common/` | none | none | Flow files with the expected result in the name, and shared test helpers |
| `mutants/` | none | none | The named mutants of plan 13 section 6 and plan 30 (M1) as patches. Not a Twister suite: `scripts/run_mutants.sh` applies each patch to a scratch copy and expects a failing suite |

The case counts are the `ZTEST` lines in each suite (`python3 scripts/readme_facts.py` counts them).

Run them as `scripts/ci_sw.sh` does:

```sh
ZEPHYR_TOOLCHAIN_VARIANT=host west twister -T sw/app/tests -p native_sim/native/64 --inline-logs
```

Extra checks in `scripts/ci_sw.sh`: gcov coverage thresholds (100 % statement and branch for `led_out.c` and
`power_cap.c`, `flow_parse.c`, `flow_validate.c`, `flow_hosts.c`, `flow_nodes_logic.c`, `flow_engine.c`, `cfg_store.c`, `cfg_records.c`, `wifi_plan.c`, `wifi_record.c`, `captive_dns.c`, `web_json.c`, `web_login.c`, `text_out.c`, `net_limit.c`, `http_request.c`, `push_body.c`, `push_http.c`, `connection.c`, `jenkins_body.c`, `poll_http.c`, `poll_plan.c`, `poll_lookup.c`, `poll_clock.c` and `crc32.c`; 90 % and 80 % for the other files), the sanitizers (ASan, LSan, UBSan), a host compile with
`-Wall -Wextra -Werror`, clang-tidy, `scripts/check_led_choke_point.py` and `scripts/check_power_budgets.py`.
The mutation check is a separate command, about 15 minutes: `scripts/run_mutants.sh`.

The simulation has its own tests in `sw/app/sim_tests/` (pytest and a browser), run by `scripts/ci_sim.sh`.

Each suite has its own devicetree overlay or none (`sw/app/boards/*.overlay` does not apply to a test directory);
`power_cap_zephyr/app.overlay` includes the app overlay of `native_sim`.

What the tests do **not** show: retention of the store over a brown-out and a power-on reset, the real watchdog,
the reset-cause mapping on the ESP32-C3, the interrupt context (the emulator calls the edge callback from the
calling thread), the real LED driver (SW-011 criterion 8), and the target build. These are bench steps or need
the toolchain. The records of the last runs are
`docs/verification/reports/sw-power-cap-unit-tests.md`, `sw-flow-unit-tests.md`, `sw-settings-unit-tests.md` and
`sw-push-unit-and-simulation-tests.md`.


