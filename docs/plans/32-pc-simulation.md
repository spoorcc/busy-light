# 32 -- Firmware simulation on the PC with web interface and LED view (design doc)

- **Status:** Approved for the direction and the four recommendations of section 7 (owner, Ben Spoor, 2026-12-24, chat answer
  "Approve ensure the layout of LEDs exactly match the pcb"; recorded by the assistant, `docs/journal/2026-12-24-plan-32-approval.md`).
  Revision 2 adds the layout condition of the owner (section 4.1) and the details for the implementation. Revision 3 resolves the
  goldfish findings (RV-042). Revisions 2 and 3 accepted (owner, Ben Spoor, 2026-12-24, chat answer "Accept and go"; recorded by the assistant, `docs/journal/2026-12-24-simulator-and-flow-text-approval.md`).
- **Date:** 2026-12-24  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-037 (Approved 2026-12-24), SYS-025 (Draft); prepares SYS-014, SYS-015, SYS-016 (all Draft). Uses SW-011.
- **EGM review record:** RV-042. **Decision record:** ADR-0041 (Accepted)

## 1. Problem definition

The owner wants to develop the complete firmware without hardware, open its web interface in a browser and see the LEDs.
The request names Renode for the ESP32-C3, or the Zephyr simulator. Today `sw/app` has the power cap and the LED limiter
only. It has no web server, no settings store, no button logic and no LED driver.

**Out of scope:** the product web interface itself, provisioning, the push endpoint, the poller and the flow engine
(plan 30). Each gets its own plan. This plan gives them the place to run. Plan number 31 is reserved by plan 30.

## 2. Constraints and assumptions

- C1: Open tools only (plan 02, section 4.13). Wokwi stays excluded.
- C2: Every frame passes through `led_out` (SW-011). The simulation replaces only the driver below it.
- C3: Simulation code must not be able to enter a product image.
- C4: No PC simulator found models the ESP32-C3 Wi-Fi radio. Wi-Fi, SoftAP and phone setup need a dev kit.
- A1 (confirmed 2026-12-24): TLS from the Zephyr stack works on the host sockets. The upstream sample `http_server` answered an
  HTTPS request from curl with TLS 1.2 on `native_sim`. The sample needs `NET_IPV6=n` on a PC without IPv6.
- A2 (confirmed 2026-12-24): the upstream sample `settings` with NVS on the flash simulator read its values back after a process kill
  (`SIGKILL`, one trial). This is not a power-cut test: nobody chose the moment of the kill.

### Evidence of 2026-12-24

Tried in a session scratchpad with throwaway code that is not in the repository. Zephyr v4.5.0 (commit `41d10b597`),
Zephyr SDK 1.0.1, Espressif QEMU `esp-develop-9.2.2-20261109`.

| Check | Observed |
|---|---|
| `sw/app` built for `esp32c3_devkitc/esp32c3/qemu` with the overlay of `esp32c3_devkitm` | Builds. Boots in QEMU to "power cap started: reset cause 0, locked 0". No reset seen in a 20 s run |
| Throwaway web page in the firmware on `native_sim`, opened in Chromium | Page loads at `127.0.0.1:8080`; a click changes the LEDs in the page |
| Colour request to all 36 LEDs, supply inputs high | Sent frame: 173 of 255 for red or green, 57 of 255 for white. Equal to a hand calculation with the 396.4 mA budget |
| Same request, supply inputs low (default USB budget, 46.4 mA) | Sent frame: 1 of 255 for red or green, **0 for white** |
| Renode source, `ESP32Generation.cs` on 2026-12-24 | Lists ESP32, ESP32-S2 and ESP32-S3. No ESP32-C3 |
| Zephyr v4.5.0, `boards/espressif/common/qemu.rst` | ESP32-C3 in QEMU: UART, flash, eFuse, RNG, crypto, timers. **Not** emulated: Wi-Fi, Bluetooth, USB, SPI, I2S, RMT, GPIO matrix, ADC |

The fourth row is a product finding, not a simulator fault: on a default USB source a full white ring is dark.
The status colours and the idle pattern must be designed for that budget.

## 3. Alternatives considered

| Option | Web interface in the browser | LED view | Real ESP32-C3 code | Cost and risk |
|---|---|---|---|---|
| **A. `native_sim` first, C3 QEMU as a boot check (recommended)** | Yes, tried | Yes, tried | Boot, flash, crypto and memory layout in QEMU | Low. Both targets are upstream in the pinned Zephyr |
| B. `native_sim` only | Yes | Yes | No | Lowest. Misses faults that only the RISC-V build shows |
| C. Renode for the ESP32-C3 | No Wi-Fi model found; needs another network path | Needs a model of the LED output peripheral | Yes, after the work | High. We write and maintain the C3 platform (interrupt matrix, system timer, flash cache, GPIO) |
| D. C3 QEMU only | No: no Wi-Fi, and no Ethernet driver for it found in Zephyr v4.5.0 | Only as text on the UART | Yes | Does not meet the goal |
| E. Do nothing; use a dev kit | Yes, with real Wi-Fi | Yes, with a real LED strip | Yes | No repeatable CI test, no power-cut test. Still needed for Wi-Fi |

Option A does not exclude C. If Renode adds the ESP32-C3, it can replace QEMU without a change to the application.
An ADR records the choice after the owner answers Q1.

## 4. Technical plan

```mermaid
flowchart LR
  B[Browser] -->|product web interface| W[Application code<br/>same as on the target]
  B -->|simulation panel| P[Panel<br/>native_sim only]
  W --> L[led_out limiter]
  L --> D[led_driver_sim.c<br/>native_sim only]
  D --> P
  P -->|supply inputs, button| G[GPIO emulator]
  G --> W
```

*Figure: planned data flow on `native_sim`.*

- **Two ports.** Only the panel (8081) exists after this plan. Port 8080 is for the product web server of a later plan. The product web server and the simulation panel are separate HTTP services. The panel is never part of
  the product interface, so tests of the product interface see the real one.
- **Panel functions.** Show the 36 LEDs at the board positions (section 4.1). Set `CC_OK_1A5`,
  `HOLD_OK` (`supply-ok` in the devicetree) and `FAULT_N`. Show the power level, the budget, the lock and the remaining back-off (SW-007), so that a
  locked cap is not mistaken for a simulator fault. Press the button when button logic exists.
- **True values and visible values.** The panel shows the sent value of a selected LED as a number. The option "Brighten for the screen"
  (off at start) scales the drawn colours so that the brightest channel of the frame is 255. It never changes the numbers.
- **Threads.** The HTTP thread must not call `led_out`. The main loop owns it. Also, `gpio_emul_input_set` runs the edge
  callbacks in the calling thread. So the HTTP thread only stores requests, and the frame hook applies them in the main loop.
- **Security.** Both services bind to `127.0.0.1` only. `native_sim` uses a test entropy source, so its keys have no value.
  The Kconfig symbol of the panel depends on `ARCH_POSIX`, which a target build cannot set.
  A web page of another site must not control the panel: the panel refuses a `Host` other than `127.0.0.1` or `localhost`, and a `POST` without
  `Content-Type: application/json`. This is a rule for the simulator. It gives no evidence for the security of the product (SYS-016).
- **Failure behaviour.** The Zephyr HTTP server retries for ever when it cannot bind. So the panel binds (with `SO_REUSEADDR`) and closes the port once before the
  server starts. If that fails, it logs the port and the process ends with exit code 1. In the trial an old process kept the port and gave wrong readings.
- **Start of the inputs.** The emulator accepts a level only after `power_cap_zephyr_init` has configured the pin. The first call of the hook sets the
  start levels. So the first read of the supply at boot is always low, and the boot branches of SW-007 with a high first read stay with the unit tests.

**Not covered by the simulation:** Wi-Fi, SoftAP, captive portal on a phone, LED signal timing, real current and
colour, brown-out, real flash timing, heap use of the target. `native_sim` does not show the RAM limit of the ESP32-C3.

### 4.1 LED layout: exactly the PCB

Owner condition of 2026-12-24: the layout of the LEDs matches the PCB exactly.

- **One source.** `scripts/sim_led_layout.py` reads `hw/kicad/board/lumnal.kicad_pcb` at each build and writes
  `led_layout.json` in the build folder. No copy is stored in the repository, so the layout cannot go out of date.
- **Content.** For each LED: chain index, reference, x, y, rotation, the body corners (`F.Fab`, 2.2 x 2.0 mm with the chamfer at pin 1) and the centre of pad 1 (DOUT).
  Also the board outline (`Edge.Cuts`, with the antenna notch), the outline of the USB connector J1 (`F.Fab`) and the SHA-256 of the board file. Unit: millimetres
  from the board centre (40, 40), x to the right, y down, seen from the LED side (all LEDs are on `F.Cu`).
- **Rotation.** `rot` is the KiCad angle: degrees, positive is counter-clockwise on the screen. SVG turns clockwise, so the page does not use the angle. The
  script turns every corner and pad into board coordinates, and the page draws these points without a further turn.
- **Chain order, not reference order.** The script follows the data nets from pad 1 (DOUT) to pad 3 (DIN). Read from the board on
  2026-12-24: **D17 to D32, then D1 to D16, then D33 to D36.** Frame index 0 is D17. The node annex (`docs/schema/lumnal-flow-1-nodes.md` section 5) defines
  the order as the chain order, so its `arc_a` (0 to 15) is D17 to D32 and its `arc_b` is D1 to D16. Plan 08 uses the names arc A and arc B the other way round. The index
  increases counter-clockwise on the ring, seen from the LED side.
- **Build rule.** A CMake custom command depends on the board file and the script, so a changed board gives a new layout in the next build.
- **Errors stop the build:** not exactly 36 LEDs (`CONFIG_LUMNAL_LED_COUNT`), a broken or branched chain, an LED on the back side, an unknown footprint.
- **Drawing.** The page draws the body outline of each LED with a mark at pad 1, inside the board outline, at one scale for x and y. The view box holds the outline and J1, which extends past
  the board edge. A click on an LED shows its reference, index and sent value.

## 5. Detailed implementation plan

**Files to create:**

| File | Purpose |
|---|---|
| `sw/app/boards/native_sim_native_64.conf` | Panel on, stub driver off, host sockets (`NET_DRIVERS`, `NET_SOCKETS_OFFLOAD`, `NET_NATIVE_OFFLOADED_SOCKETS` = y, `ETH_NATIVE_TAP` = n), HTTP server, JSON library |
| `sw/app/boards/esp32c3_devkitc_esp32c3_qemu.overlay` | Includes `esp32c3_devkitm.overlay` (same pins) |
| `sw/app/src/led_driver_sim.c` | `led_driver_send` that gives the frame to the panel (the name fits `check_led_choke_point.py`) |
| `sw/app/src/sim/sim_state.c`, `.h` | Frame copy with counter, pending requests, text formats and parsers. No socket and no GPIO, so ztest can run it |
| `sw/app/src/sim/sim_panel.c`, `.h` | HTTP service, port check, frame hook that applies the requests; `int sim_panel_start(void);` |
| `sw/app/src/sim/panel.html` | Panel page, no external files |
| `sw/app/src/sim/sections-rom.ld` | Linker section of the HTTP resources |
| `sw/app/tests/sim_state/` | ztest suite of `sim_state.c` |
| `scripts/sim_led_layout.py`, `scripts/tests/test_sim_led_layout.py` | Layout of section 4.1 and its tests |
| `scripts/sim_run.sh` | One command: build (in `build-sim/`), start, print the address. `--build-only`; `--check` adds coverage, ASan and UBSan and builds in `build-sim-check/` |
| `scripts/sim_target.sh` | Builds `esp32c3_devkitm` (panel absent, sizes) and `esp32c3_devkitc/esp32c3/qemu`, runs QEMU for 20 s, checks the boot text |
| `scripts/ci_sim.sh` | The CI job: layout tests, `sim_run.sh --check --build-only`, pytest, coverage, `sim_target.sh` |
| `sw/app/sim_tests/test_sim.py` | pytest with a browser; starts a new simulation for each test |
| `docs/contributing/simulation.md` | How to use it and what it does not cover |
| `docs/decisions/ADR-0041-pc-simulation.md` | The choice of section 3 |

**Files to change:** `sw/app/Kconfig.lumnal`, `sw/app/CMakeLists.txt`, `sw/app/src/main.c`, `sw/app/src/power_cap_zephyr.c`, `.h` and
its test suite (frame hook), `scripts/ci_sw.sh`, `.github/workflows/ci.yml` (job `simulation`, also in `needs` of `deploy-pages`), `pyproject.toml`, `.gitignore`,
`sw/app/tests/README.md`, `docs/contributing/README.md`, `docs/verification/test-cases-system.md` (TC-037), `CHANGELOG.md`.

**Kconfig:** `LUMNAL_SIM_PANEL` (bool, default n, `depends on ARCH_POSIX`), `LUMNAL_SIM_PANEL_PORT` (int, default 8081).
Port 8080 stays free for the product web interface.

**Frame hook.** The application has no code yet that makes frames, so the panel can send a test frame. It uses the hook that plan 30 step 4 defines:
`void power_cap_zephyr_set_frame_hook(void (*hook)(void *user, uint32_t now_ms), void *user);`. `power_cap_zephyr_pass()` calls it once,
before the first `led_out_poll`. The panel hook takes a pending test frame and calls `led_out_submit` in the main loop. The hook is product code,
already part of the approved plan 30 (SW-011). It is NULL on the target until plan 30 step 4. Then `main.c` calls the panel function after the frame mux, and a test frame stays possible.

**Interfaces:**

- `void sim_state_put_frame(const struct led_rgb *frame, uint16_t n_led);`
- `int sim_state_frame_json(char *buf, size_t len);` returns the length or `-ENOMEM`.
- `int sim_state_post_inputs(char *json, size_t len);` changes only the given keys of the requested inputs; returns 0 or `-EINVAL`.
- `int sim_state_post_test(char *json, size_t len);` stores a pending test frame (a newer one replaces it); returns its sequence number or `-EINVAL`.
- `void sim_state_get_inputs(struct sim_inputs *out);` and `bool sim_state_take_test(struct led_rgb *frame, uint16_t n_led, uint32_t *seq);` for the hook.
- `void sim_state_put_status(const struct sim_status *st);` with level, budget, lock, back-off, applied inputs and the last applied `seq`.
- `GET /`: page. `GET /layout.json`: layout of section 4.1.
- `GET /frame`: `{"n": .., "seq": .., "level": 0, "budget_ua": .., "locked": false, "backoff_s": 0, "cc_ok_1a5": false, "hold_ok": true, "fault_n": true, "f": ["rrggbb", ...]}`.
  `f` has 36 entries in chain order. `n` counts the calls of the driver, with the first dark frame and frames sent again.
- `POST /inputs`: `{"cc_ok_1a5": true}`, keys `cc_ok_1a5`, `hold_ok`, `fault_n`. Start values: `cc_ok_1a5` low, the other two high (a good default USB source).
- `POST /test`: `{"led": 0, "rgb": "ff0000"}`; `led` -1 means all LEDs, 0 to 35 means that LED on, all others dark. The answer is `{"seq": n}`.
- `POST /inputs` without a known key is an error. The server gives the headers only with the first part of a request, so the panel keeps the verdict on them.
- The body is collected until the last part; an aborted request clears it. Wrong input gives HTTP 400, a body above 128 bytes 413, a wrong `Host` 403, a wrong content type 415.
  The Zephyr server gives 409 when two clients use one address at the same time; the page tries again at its next poll.

**Workspace:** `sim_run.sh` and `sim_target.sh` need a west workspace (`.west` in the repository root) and stop with a message when it is missing. `ci_sim.sh` creates it as `ci_sw.sh` does.

**Locking:** a `k_mutex` in `sim_state.c` protects the frame copy, the status and the requests. No lock is held during a `led_out` call.

**Increments:**

1. Panel, LED view, supply inputs, one-command start, frame hook, tests.
2. Target checks: the panel is absent from the `esp32c3_devkitm` image, its size is recorded, the C3 image boots in QEMU. The SDK 1.0.1 and QEMU
   `esp-develop-9.2.2-20261109` are downloaded with a fixed SHA-256. Both increments run in the CI job `simulation`.
3. Power-cut test for the settings store, when the store exists.

**After this plan, each with its own plan and approved requirements:** settings store; web server with login (SYS-016);
the web interface from the prototype in `docs/site/_static/web/` (SYS-014, SYS-015); push endpoint and flow engine
(plan 30); then Wi-Fi and setup on a dev kit.

## 6. Test and verification plan

| Check | Level | Pass criteria |
|---|---|---|
| Panel state | ztest | Frame copy, JSON and parsers give the expected results; wrong input gives an error |
| Layout file | pytest | Position and rotation equal the numbers in the board file, read by a second, independent parser; order equals the nets; each error case of 4.1 stops the script |
| Layout on the screen | Playwright | The drawn body corners and pad 1 mark of each LED, converted to mm, are within 0.01 mm of the board file |
| Layout is current | pytest | The SHA-256 in the served layout equals that of the board file in the repository |
| LED identity | Playwright | A test frame for index n lights only the drawn LED with the reference that the net order gives, for all 36 |
| Frame through the limiter | pytest on the running simulation | Exact values for the default and the 1.5 A supply inputs (section 2 values) |
| Power cap in the panel | pytest | Back-off and lock (SW-007) show in the status; a new process clears them |
| Used port, HTTP errors | pytest | Second process ends with code 1; 400, 403, 413 and 415; a body in two parts works; the panel does not answer on another address |
| Frame hook | ztest `power_cap_zephyr` | Called once for each pass, before the first poll; without a hook the behaviour is unchanged |
| Panel absent from the target | Build check | `.config` of `esp32c3_devkitm` has no `LUMNAL_SIM_PANEL=y`; the ELF has no symbol with `sim_state`, `sim_panel` or `led_driver_sim` |
| C3 boot | QEMU script | The start text of the power cap appears once in 20 s: the image boots and does not reset |

Each pytest starts a new process and waits for a status value, not for a fixed time. The simulation under test is built with ASan, UBSan and gcov. Coverage:
`sim_state.c` 90 % statements and 80 % branches from its ztest suite; `sim_panel.c` and `led_driver_sim.c` the same from the simulation run. A missing browser is a failure, not a skip.

**SYS-037 is only partly met by this plan.** TC-037 stays open until all rows are closed.

| Part of SYS-037 | Closed by |
|---|---|
| One command builds and starts; runs in CI; read 36 LEDs; layout as the PCB; expected frames | This plan |
| List of what is not covered | This plan (`docs/contributing/simulation.md`) |
| Press the button | The plan of the button logic (SYS-017) |
| Push events through the network interface | The plan of the push endpoint |
| Persistent storage, power cut at [1000] points | The plan of the settings store (SYS-019) |

## 7. Risks and open questions

| Risk | Mitigation |
|---|---|
| A green simulation is taken as proof for the target | The guide and the panel list what is not covered; dev kit tests stay mandatory |
| Memory use grows unseen on the PC | Record the flash and RAM size of the ESP32-C3 build in each increment |
| TLS does not work on host sockets | Fall-back: the Zephyr network stack with a TAP interface, which needs root |

Questions for the owner, all answered with the recommendation on 2026-12-24 (the third as an order of work; each part still needs its own plan and approved requirements):

- **Q1:** Option A (`native_sim` plus C3 QEMU) in place of Renode? Recommended: yes.
- **Q2:** Approve SYS-037 with two corrections? It says "16 LED values", but the board has 36 LEDs (ADR-0027). It
  asks for [1000] random power cuts, which can only be tested when a settings store exists.
- **Q3:** Which product part comes first after the simulation? Recommended: settings store, then web server with login.
- **Q4:** Run the C3 QEMU check in CI? It adds the Zephyr SDK (about 220 MB of downloads) to the job. Recommended:
  yes, as a separate job.

## 8. Rollout / rollback and traceability

The simulation files are used only by a `native_sim` build. The frame hook is the one change in the target image: one pointer check for each pass of the main loop.
Rollback removes the simulation files; the hook can stay for plan 30. IDs changed: SYS-037 (approved with the changes of 2026-12-24), TC-037 (procedure), ADR-0041 (new).
