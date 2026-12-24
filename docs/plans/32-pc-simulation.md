# 32 -- Firmware simulation on the PC with web interface and LED view (design doc)

- **Status:** Draft. Not approved. The goldfish review (`egm-review`) is not run yet; it follows the owner answers of section 7.
- **Date:** 2026-12-24  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-037 (Draft), SYS-025 (Draft); prepares SYS-014, SYS-015, SYS-016 (all Draft). Uses SW-011.
- **EGM review record:** none yet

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
- A1 (not tested): TLS from the Zephyr stack works on top of the offloaded host sockets. Increment 1 tests it, because
  ADR-0008 depends on it.
- A2 (not tested): the settings store works on the `native_sim` flash simulator with a file that survives a process kill.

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

- **Two ports.** The product web server and the simulation panel are separate HTTP services. The panel is never part of
  the product interface, so tests of the product interface see the real one.
- **Panel functions.** Show the 36 LEDs at the board positions (source: `scripts/docs_led_layout.py`). Set `CC_OK_1A5`,
  `HOLD_OK` and `FAULT_N`. Press the button when button logic exists.
- **True values and visible values.** The panel shows the sent value of each LED as a number. A display gain is an option
  of the panel and is labelled, because 1 of 255 is not visible on a screen.
- **Threads.** The HTTP thread must not call `led_out`. The main loop owns it. The panel reads a copy of the frame under
  a lock.
- **Security.** Both services bind to `127.0.0.1` only. `native_sim` uses a test entropy source, so its keys have no value.
  The Kconfig symbol of the panel depends on `ARCH_POSIX`, which a target build cannot set.
- **Failure behaviour.** A used port gives an error message and a non-zero exit code. In the trial an old process
  kept the port and gave wrong readings.

**Not covered by the simulation:** Wi-Fi, SoftAP, captive portal on a phone, LED signal timing, real current and
colour, brown-out, real flash timing, heap use of the target. `native_sim` does not show the RAM limit of the ESP32-C3.

## 5. Detailed implementation plan

**Files to create:**

| File | Purpose |
|---|---|
| `sw/app/boards/native_sim_native_64.conf` | Host sockets: `NET_DRIVERS=y`, `NET_SOCKETS_OFFLOAD=y`, `NET_NATIVE_OFFLOADED_SOCKETS=y`, `ETH_NATIVE_TAP=n` |
| `sw/app/src/led_driver_sim.c` | `led_driver_send` that stores the frame and a counter (the name fits `check_led_choke_point.py`) |
| `sw/app/src/sim/sim_panel.c`, `.h` | Panel service: `GET /`, `GET /frame`, `POST /input` |
| `sw/app/src/sim/panel.html` | Panel page, no external files |
| `sw/app/tests/sim_panel/` | ztest of the frame copy, the JSON and the input parser |
| `scripts/sim_run.sh` | One command: build, start, print both addresses |
| `scripts/sim_qemu_c3.sh` | Build for `esp32c3_devkitc/esp32c3/qemu`, run for a limited time, check the boot text |
| `scripts/tests/test_sim_run.py` | Starts the simulation, sets inputs, compares frames with expected values |
| `docs/contributing/simulation.md` | How to use it and what it does not cover |

**Files to change:** `sw/app/Kconfig.lumnal` (`LUMNAL_SIM_PANEL`, depends on `ARCH_POSIX`), `sw/app/CMakeLists.txt`,
`scripts/ci_sw.sh`, `.github/workflows/ci.yml`, `CHANGELOG.md`.

**Interfaces:**

- `void sim_panel_get_frame(struct led_rgb *out, uint16_t n_led, uint32_t *sent_count);`
- `int sim_panel_set_input(enum sim_input input, bool level);` returns 0 or `-EINVAL`.
- `GET /frame`: `{"n": <frames sent>, "f": ["rrggbb", ... 36 entries]}`.
- `POST /input`: `{"cc_ok_1a5": true}`, with the keys `cc_ok_1a5`, `hold_ok` and `fault_n`.

**Increments:**

1. Panel, LED view, supply inputs, one-command start, frame test. Also the checks of A1 and A2.
2. C3 QEMU boot check, first as a local script, then in CI (Q4).
3. Power-cut test for the settings store, when the store exists.

**After this plan, each with its own plan and approved requirements:** settings store; web server with login (SYS-016);
the web interface from the prototype in `docs/site/_static/web/` (SYS-014, SYS-015); push endpoint and flow engine
(plan 30); then Wi-Fi and setup on a dev kit.

## 6. Test and verification plan

| Check | Level | Pass criteria |
|---|---|---|
| Panel functions | ztest | Frame copy, JSON and input parser give the expected results; wrong input gives an error |
| Frame through the limiter | pytest on the running simulation | Exact values for the default and the 1.5 A supply inputs (section 2 values) |
| Panel in a browser | Playwright | 36 LEDs are drawn; a changed frame shows in the page |
| Panel absent from the target | Build check | The ESP32-C3 image has no `sim_panel` symbol |
| C3 boot | QEMU script | The boot text appears within the time limit and no reset occurs |

These checks implement TC-037 and TC-025. Test case numbers are assigned after the owner approves the requirement.

## 7. Risks and open questions

| Risk | Mitigation |
|---|---|
| A green simulation is taken as proof for the target | The guide and the panel list what is not covered; dev kit tests stay mandatory |
| Memory use grows unseen on the PC | Record the flash and RAM size of the ESP32-C3 build in each increment |
| TLS does not work on host sockets | Fall-back: the Zephyr network stack with a TAP interface, which needs root |

Questions for the owner:

- **Q1:** Option A (`native_sim` plus C3 QEMU) in place of Renode? Recommended: yes.
- **Q2:** Approve SYS-037 with two corrections? It says "16 LED values", but the board has 36 LEDs (ADR-0027). It
  asks for [1000] random power cuts, which can only be tested when a settings store exists.
- **Q3:** Which product part comes first after the simulation? Recommended: settings store, then web server with login.
- **Q4:** Run the C3 QEMU check in CI? It adds the Zephyr SDK (about 220 MB of downloads) to the job. Recommended:
  yes, as a separate job.

## 8. Rollout / rollback and traceability

Increment 1 adds files that only a `native_sim` build uses. Rollback removes them; the target image does not change.
IDs to change: SYS-037 (amendment, owner approval needed), TC-037 (procedure), one new ADR.
