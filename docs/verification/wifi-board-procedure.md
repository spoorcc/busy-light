# Wi-Fi on a development board: procedure and results

- **Status:** Draft (assistant, 2026-12-26). Section 1, M1 to M5, M8, T1, T2 and T4 were run on 2026-12-30 and 2026-12-31, after corrections: [report](reports/wifi-board-2026-12-30.md). All other steps are not run.
- **Traces:** plan 39 section 6.4, SYS-012, SYS-013, SYS-026 (Draft), SYS-034, SYS-042, SW-002, SW-032, SW-033, RISK-072, ADR-0002.
- **Board:** ESP32-C3-DEVKITM-1-N4X. It has no 36 LEDs, no button of ours and no supply detection. It answers questions about memory, radio and network only.
- Values in square brackets are working values of the assistant.

Write each result as observed. An empty result field means "not run". Do section 2 first: it decides if the chip is enough.

## 1. Put the image on the board

**Tools:** Linux computer, micro-USB cable for data, the workspace of [the simulation guide](../contributing/simulation.md)

1. Get the Wi-Fi libraries of Espressif: `west blobs fetch hal_espressif`.
2. Build the image:

   ```sh
   west build --sysbuild -b esp32c3_devkitm -d build-c3-measure sw/app -- \
     -Dapp_EXTRA_DTC_OVERLAY_FILE=dev_board.overlay \
     "-Dapp_EXTRA_CONF_FILE=push_check.conf;poll_check.conf;wifi_check.conf;measure.conf"
   ```

3. Connect the board to the computer.

   > **NOTICE:** Do not write eFuses on the development board (owner, 2026-12-30). They cannot be changed back.

4. For a board with old data, erase the flash: `esptool --port /dev/ttyUSB0 erase-flash`.
5. Flash the bootloader and the firmware: `scripts/flash_board.sh build-c3-measure /dev/ttyUSB0`.

   The script stops before the flash if an image can write an eFuse.

6. Open the console: `west espressif monitor`. The speed is 115200.

   Expected result: a line `label: Lumnal-XXXXXX` with a password, and each 10 seconds a line `measure:`.

> **NOTE:** The console shows the password of the setup network. Remove it before you share a log.

> **NOTE:** The board can restart when a program opens or closes the serial port. Open the console one time, before M1.
> Keep it open until the last step. A restart clears the lowest values.
> The setup network closes 10 min after a start. A restart opens it again.

**If the console stays empty:** make sure that the cable is for data. Press the button RST on the board.

The line `measure:` has the lowest free memory since the start, in bytes, for two heaps: `system` (Wi-Fi library) and `tls`. The line `measure: free now` has the free memory at this moment. When it goes down after each load and does not come back, memory leaks.
Each 30 seconds the console also shows the used part of each stack.

The RGB LED of the board shows the first LED of the ring, at 1/8 of the brightness. The current limit of the ring is out of use in this image.

## 2. Memory (RISK-072, first)

Do each step without a restart, so that the lowest value stays. After each step, write the last line `measure:`.

| # | Step | System, lowest free | TLS, lowest free | Works? |
|---|---|---|---|---|
| M1 | Start, setup network on, no phone | 19 600 of 55 264 (35 %) | 59 216 of 60 000 (99 %) | Yes, 2026-12-30 |
| M2 | Setup from a phone until **Lumnal is connected** | 20 816 of 63 168 (33 %); before the last changes 12 180 of 55 204 (22 %) | 50 776 of 52 000 (98 %) | Yes, 2026-12-30, Android, two images |
| M3 | Log in to the web interface | 12 208 of 55 232 (22 %), after M4 | 45 588 of 60 000 (76 %), after M4 | Yes, 2026-12-30, with a script |
| M4 | 100 push messages, one after the other, with the page open | 12 208 of 55 232 (22 %) | 45 588 of 60 000 (76 %) | Yes, 2026-12-30, with a script |
| M5 | A poll of Jenkins each 10 s and 10 push messages at the same time, for 10 min | 17 224 of 55 316 (31 %) | 29 828 of 60 000 (50 %) | In part, 2026-12-30: single messages yes, groups of ten no; see the report |
| M6 | A change to another network, and back | | | |
| M7 | The router off for 5 min, then on | | | |
| M8 | M4 and M5 for 12 hours | 18 684 of 63 252 (29 %) | 21 896 of 52 000 (42 %) | Yes, 2026-12-31, with a script; groups of ten in part, polls each 30 s |

| Result | Decision for the owner |
|---|---|
| No failed allocation and no restart, and at least [25] % free in both heaps | The ESP32-C3 is enough. Turn Wi-Fi on in the image of the device |
| It works, with less than [25] % free | Reduce buffers in the order of plan 39 section 4.10 and measure again. The owner decides about the margin (SYS-026 is a draft) |
| Failed allocation or restart | Try a smaller TLS heap. If it fails again, the chip changes (ADR-0002), before the board is ordered |

Stacks: write `main`, `sysworkq` and the three that are fullest. Each must have at least [20] % free.

## 3. Time

| # | Measure | Limit | Result |
|---|---|---|---|
| T1 | TLS handshake of a push with `curl -w '%{time_appconnect}'`, 20 times | [2] s | 0.49 s, at most 0.91 s (n = 100, with a script) |
| T2 | Answer of a login (the hash), 10 times | [2] s | 2.03 to 2.05 s: just over the limit |
| T3 | Join from the start to the address, 10 times | [30] s | 5.6 to 5.7 s from the reset to an open port 443 (n = 33, 2026-12-31) |
| T4 | 10 pushes at the same time: slowest answer (SW-002) | not known, the 5 s are for the PC | 3.72 s, but 7 of 10 had no answer |

## 4. Radio and network

| # | Step | Expected result | Result |
|---|---|---|---|
| R1 | Setup with an iPhone, and with an Android phone | The page opens by itself, or at `192.168.4.1` | |
| R2 | A second phone joins the setup network while the first is in it | Lumnal sends it away. The first one goes on | |
| R3 | The first phone leaves, then the second one joins | It gets an address and the page | |
| R4 | A capture of the setup network with a second computer (SYS-013) | WPA2 or WPA3, no open network | |
| R5 | A wrong Wi-Fi password, with WPA2 and with WPA3. Then the router off during the join | The page gives the correct reason; write the codes of the log (RV-054, T6) | |
| R6 | A network with WPA3 only | Joins | |
| R7 | A network with a strange name: spaces, emoji, 32 bytes | Joins | |
| R8 | From the home network, open `192.168.4.1` during setup | No answer | |
| R9 | `lumnal-xxxxxx.local` from a computer, also after a new address (SYS-042) | Opens within 5 s | In part, 2026-12-31: 5.7 s on a Linux computer that asks for IPv6 too, below 0.1 s for IPv4 only. A new address was not tried |
| R10 | The router gives another address | Web interface and push work on the new one | |
| R11 | The board behind two walls | Write the signal strength and if it joins | |
| R12 | Setup: press **Search again** while the board joins | The join and the search end; write what the log shows (RV-054, T11) | |

## 5. Security and robustness

| # | Step | Expected result | Result |
|---|---|---|---|
| S1 | Search the complete log for the Wi-Fi password, the Lumnal password and the push token | Not found | |
| S2 | Read the flash after "set up again" and after a factory reset, and search it for the same | Not found. Include the area of the Wi-Fi library | |
| S3 | Connect GPIO5 to GND for 6 s and for 12 s | Set up again, and factory reset: the request in RAM lives over the restart | |
| S4 | Power off 20 times at different moments of setup and reset | Each start works | |
| S5 | A flood of TLS alerts and of half requests for 10 min | No restart. Other clients get an answer after it | |
| S6 | Two boards that are erased: compare the label lines and the certificates | Different (random numbers) | |

> **CAUTION:** Connect only GPIO5 and GND in step S3. A wrong pin can damage the board.

## 6. Not possible on this board

Frames of the 36 LEDs during a handshake and a flash write (SW-002), the current limit, the real button, and the light patterns with people.
These steps need our own board.
