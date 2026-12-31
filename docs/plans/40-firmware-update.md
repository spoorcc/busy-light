# 40 -- Firmware update over the network (design doc)

- **Status:** In Review (revision 2, after four reviews)
- **Date:** 2026-12-31  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-029 (Approved, D129), SW-004 (Draft, amended here); touches SW-007, SW-010, SW-024, SW-033, SW-036, SYS-018, SYS-026
- **Requirement texts to approve with this plan:** [annex](40-annex-requirement-drafts.md)
- **EGM review record:** RV-055
- **Decision records:** ADR-0007 (Accepted, stage 1), ADR-0052 (Accepted, D134)
- **Owner decisions:** D129 to D134

## 1. Problem definition

A new firmware needs a USB cable today. This plan lets a user install a firmware file on the web page. A file that is damaged, not for this product or without a valid signature is refused. A new version that does not work is replaced by the previous one.

**Out of scope:** eFuses, secure boot and flash encryption (stages 2 and 3 of ADR-0007); a download by Lumnal itself; a new bootloader over the network and a post-quantum signature (ADR-0052); a private release key and a release build; an update through the setup network, where `update/*` gives 404.

## 2. Constraints, facts and assumptions

- C1: Never an eFuse. The check of section 6.5 runs before each flash of a board.
- C2: Static RAM: at most 364 000 bytes. The **signed** image: at most 1 376 256 bytes, 75 % of a slot. The firmware refuses a larger file.
- C3: The processor stops while the flash erases. So SW-024 needs an amendment.
- C4: The server handles one connection at a time. A body has at most 4096 bytes, and a connection ends 3 s after its handshake. These limits stay.
- C5: The key is the default one of MCUboot, and everyone has its private part (D132). **The signature then finds only errors, not attacks. The login, the password and the network are the only protection.** The page and the manual say "test version".
- F1 (measured, `docs/verification/reports/update-swap-trial.md`): with 967 516 bytes a swap takes 10.9 s ("offset"), 46 ms for each block of 4096 bytes. A start takes 1.2 s. The bootloader needs 42 560 of 65 536 bytes. The firmware needs 7 744 bytes less static RAM.
- F2 (read in the source): the watchdog driver of Zephyr stops the main watchdog when a firmware starts, before `main`. Our firmware starts it again in `power_cap_zephyr_init`. So the watchdog option of MCUboot does not cover a hang between these two points.
- F3 (measured earlier): a login answer takes about 2 s, from the handshake to the end of the password check.

| Assumption, **not verified** | Limit | If it fails |
|---|---|---|
| A1: longest stop of the processor for one block | 500 ms | Back to the owner: SW-024 text |
| A2: upload of a file of the maximum size | 3 minutes | More pieces for each connection |
| A3: the RTC watchdog, started by the bootloader, restarts a firmware that hangs before its own watchdog runs (4.4) | Restart in 10 s | Fallback in 4.4, then back to the owner |
| A4: lowest free heap during an upload with a push | 25 % of each heap (SYS-026) | Smaller stacks first (4 KB, built as a trial), then back to the owner |
| A5: hash and signature check of a file of the maximum size | 10 s | A longer wait on the page |

Step 1 measures all five before other work.

## 3. Alternatives considered

| Choice | Selected | Refused |
|---|---|---|
| Swap method | "Offset": 10.9 s, no extra area | "Move": 16 s. "Overwrite": no way back, fails SYS-029 |
| Upload | Pieces of 4096 bytes, one request each. No new buffer, and no change of the limits | One long request: needs new limits, and blocks the server for the whole time |
| Light | Steady dim picture (D130) | Dark ring; erase in advance at start |
| Signature check | In the firmware before the restart, and again in the bootloader | Only in the bootloader: the user sees no reason |
| Times | Confirm after 20 s, restart at 25 s | 30 s and 40 s of the first draft: up to 65 s with a hang and a large image |
| Older versions | Allowed when they can read the stored data | Always allowed: an old version can erase settings and the identity |
| Do nothing | | Fails NEED-017 |

## 4. Technical plan

### 4.1 Flash
| Area | Address | Size |
|---|---|---|
| Bootloader | 0x000000 | 64 KB |
| System (not used) | 0x010000 | 64 KB |
| Slot 0, the firmware that runs | 0x020000 | 1792 KB |
| Slot 1, the new or previous firmware | 0x1e0000 | 1792 KB |
| Reserved for a second bootloader (ADR-0052). It replaces the two unused `lpcore` partitions | 0x3a0000 | 64 KB |
| Settings, identity, connection, flows | 0x3b0000 | as now |

"Offset" starts the new image one block after the start of slot 1. `flash_img` of Zephyr does this, with `IMG_ERASE_PROGRESSIVELY`: it erases an old trailer and then each block before its write. Its init function erases too, so it runs only in the state RECEIVE.

### 4.2 What a firmware file contains
The normal file of MCUboot, with one more protected record (type 0x00A0, 8 bytes, little-endian). The signature covers it.

| Bytes | Content |
|---|---|
| 0 to 3 | The letters `LMNL` |
| 4 to 5 | Hardware: 1 = development kit, 2 = Lumnal board |
| 6 to 7 | Number of the stored-data format. It starts with 1 |

Lumnal refuses a file without this record, for other hardware, or with a lower data format than its own. So a sample program with the public key is refused, and an old version cannot erase settings that it does not know. A build without `LUMNAL_UPDATE` gets no record.

Later, a post-quantum signature goes into a record of type 0x00A1, outside the protected part (ADR-0052). This plan does not build it.

### 4.3 Upload
States: NONE, WAIT_LIGHT, RECEIVE, CHECK, RESTART.

| Request | Permitted in | Effect |
|---|---|---|
| `POST update/begin` {password, size} | NONE | Checks the password (`web_login_again`), size, "confirmed" and "no reset open". Answer 202, state WAIT_LIGHT |
| `GET update` | all | State, next position, last error, versions. The page asks each second |
| `POST update/data?at=N` | RECEIVE | Up to 4096 bytes as `application/octet-stream`. N must be the next position. Answer 200 with the next one. A repeated last piece also gets 200 and is not written again |
| `POST update/end` | RECEIVE | Only with all bytes. Answer 202, state CHECK |
| `POST update/cancel` | WAIT_LIGHT, RECEIVE | State NONE |

- **Permission:** each POST needs session, origin and CSRF token, like all changes. `begin` stores a copy of the session number. Other sessions get 403 for `data`, `end` and `cancel`. In each other state a request gets 409.
- **Light first:** in WAIT_LIGHT the main loop sets the cap to DEFAULT and shows the picture. When the frame is sent, the state becomes RECEIVE. No erase happens before that. After 5 s without this, the upload ends with an error.
- **Check:** the server thread does it between connections, 16 KB in one pass. Order: header and size, hash over the data read back, signature, record of 4.2. Then it writes the update record (4.5), sets the mark for a trial start and goes to RESTART. The restart comes 3 s later, so the page can read the state.
- **End without effect:** 60 s without a piece, 10 minutes in total, an error, a restart, or the end of the session (logout, new password, time). The state becomes NONE. Jenkins polling and the normal light come back. Without the mark, the bootloader ignores slot 1.
- **Other work:** Jenkins polling pauses. Pushes are accepted, but wait for the end of the present connection, up to 3 s. The button does nothing during an update.

### 4.4 First start and the way back
The rule runs only when the bootloader has a way back: `mcuboot_swap_type()` gives REVERT. A firmware from USB has none, and starts normally.

**Healthy** means all of these, without a gap for 20 s:
- the main loop runs, and the flow thread gives its heartbeat;
- the identity is loaded, and the server thread and the Wi-Fi thread have started;
- each of the two gave a sign of life in the last 10 s;
- the port of the server is open, if a network is there. Without Wi-Fi coverage this point does not count.

A gap starts the 20 s again. When they are complete, the version confirms itself. At 25 s after the start without this, the device restarts, and the bootloader swaps back.

| Case, with an image of the maximum size | Time to the old version |
|---|---|
| Not healthy: 25 s, swap 15.5 s, start 1.2 s | 42 s |
| The main loop hangs just before 25 s: 8 s more | 50 s |
| Hang before the watchdog: 10 s, swap, start | 27 s |

The limit is 60 s. The first two leave 10 s or more for old, slow flash.

**Hang before the watchdog (F2).** The bootloader starts the RTC watchdog of the chip with 10 s, and feeds it during a swap. It replaces the two weak functions `mcuboot_watchdog_setup` and `mcuboot_watchdog_feed`. The firmware stops this watchdog in `power_cap_hw_wdt_start`, after its own one runs. An error in the initialisation then also gives a restart. Fallback, if A3 fails: our watchdog starts in a `SYS_INIT` directly after its driver.

If the write of the confirmation fails, the firmware tries again in each second until 25 s.

**Stored data and resets while not confirmed:** the version saves settings in the present format only. The web reset is refused (409), and the button does nothing. `begin` is refused while a reset is open, so no reset continues in a new version.

After a hang, the restart is a watchdog reset. So the old version shows the default flow until the next start, and SW-007 counts it. Three of them in 10 minutes keep the light at the lowest level until the power is off and on. This stays, and the manual says it.

### 4.5 How Lumnal knows the result
A new settings item `CFG_ID_UPDATE`, 20 bytes: state (1), reason (1), two zero bytes, and the first 8 bytes of the hash of the old and of the new image. Written before the mark, with the limits of SW-024.

| At the start | Meaning | Action |
|---|---|---|
| State TRIED, the new image runs and is confirmed | Installed | State OK, event |
| State TRIED, the old image runs | Went back, or the power failed before the swap | State BACK, event |
| State OK or BACK | Known | No event. The page shows the last result |

### 4.6 Version and page
- The version has three parts: `sw/app/VERSION`, `git describe`, and the first 8 digits of the image hash. The log and the page show them. **The hash is the proof in all tests** of which image runs.
- `VERSION` starts with 0.1.0. It changes with each version that the owner publishes.
- Page, part "Device": versions, "test version", file, password, progress, last result. It asks again before an older version. After RESTART it waits up to 90 s for Lumnal.
- Events: started, installed, went back, refused, cancelled. SW-036 needs an amendment.

## 5. Detailed implementation plan

New files, in `sw/app/src/update/`:

| File | Content |
|---|---|
| `image_check.{c,h}` | Reads header, records and the product record. Pure C, untrusted input |
| `image_sign.{c,h}` | Hash, and the list of signature checks. At first ECDSA P-256 with PSA |
| `update_rx.{c,h}` | The states of 4.3. Pure C, flash and time from outside |
| `update_flash.{c,h}` | `flash_img`, reading of slot 1, the mark, the confirmation |
| `update_confirm.{c,h}` | The rule of 4.4. Pure C |
| `update_result.{c,h}` | The record of 4.5. Pure C |
| `update_job.{c,h}` | Connects these to the server thread and the main loop |

```c
struct image_info {
	uint32_t file_size;	/* header, image and records */
	uint32_t hashed_size;	/* what the hash covers */
	uint8_t major, minor;
	uint16_t revision;
	uint32_t build;
	uint16_t hardware, data_format;
	uint8_t hash[32];
};
struct image_read { int (*read)(void *user, uint32_t at, uint8_t *to, size_t len); void *user; };
/* 0, -EINVAL (no image, or damaged records), -ENODEV (other product or hardware),
 * -EPERM (older data format), -EFBIG, -EIO. */
int image_check(const struct image_read *from, uint32_t file_size, struct image_info *to);

/* One pass of at most 16 KB. 1: go on, 0: good, -EBADMSG (hash), -EACCES (signature), -EIO. */
int image_sign_begin(struct image_sign *s, const struct image_read *from, const struct image_info *i);
int image_sign_step(struct image_sign *s);

enum update_state { UPDATE_NONE, UPDATE_WAIT_LIGHT, UPDATE_RECEIVE, UPDATE_CHECK, UPDATE_RESTART };
/* 0, -EBUSY (state), -EPERM (session), -EFBIG, -EINVAL (position or length), -EIO. */
int update_rx_begin(struct update_rx *u, const uint8_t session[16], uint32_t size, int64_t now_ms);
int update_rx_light(struct update_rx *u, int64_t now_ms);
int update_rx_piece(struct update_rx *u, const uint8_t session[16], uint32_t at,
		    const uint8_t *data, size_t len, int64_t now_ms);
int update_rx_end(struct update_rx *u, const uint8_t session[16], int64_t now_ms);
int update_rx_cancel(struct update_rx *u, const uint8_t session[16]);
void update_rx_session_gone(struct update_rx *u, const uint8_t session[16]);
void update_rx_step(struct update_rx *u, int64_t now_ms);

enum confirm_do { CONFIRM_NOTHING, CONFIRM_WAIT, CONFIRM_NOW, CONFIRM_RESTART };
void update_confirm_init(struct update_confirm *c, bool way_back, uint32_t now_ms);
enum confirm_do update_confirm_step(struct update_confirm *c, bool healthy, uint32_t now_ms);
```

`update_job` holds the only `struct update_rx`, behind a mutex. The main loop waits for it at most 5 ms.

Changed files (`sw/app/` unless named):

| File | Change |
|---|---|
| `sysbuild.conf`, `sysbuild/mcuboot.conf` (new) | MCUboot, "offset", ECDSA P-256, default key |
| `bootloader/` (new Zephyr module, only for MCUboot) | The two watchdog functions |
| `VERSION` (new), `CMakeLists.txt`, `Kconfig.lumnal` | Version, new files, `LUMNAL_UPDATE`, the product record through `MCUBOOT_EXTRA_IMGTOOL_ARGS`. The public key in C comes from the same key file as that of the bootloader |
| `wifi_check.conf` | `IMG_MANAGER`, `STREAM_FLASH`, `IMG_ERASE_PROGRESSIVELY`, `LUMNAL_UPDATE` |
| `boards/esp32c3_devkitm.overlay` | The reserved area in the place of the `lpcore` partitions |
| `boards/native_sim_native_64.overlay` | Two slots of 128 KB. The limit of a file comes from the slot |
| `src/web/web_api.c`, `web/web.html`, `web/web.js` | The requests, with a check of their own for the binary body; the page |
| `src/web/web_login.{c,h}` | A call when a session ends |
| `src/frame_mux.{c,h}`, `src/flow_thread.{c,h}`, `src/device_pattern.{c,h}` | New first rank "update", also when the light is off. `DP_UPDATE`: 8 LEDs with equal gaps, white, steady |
| `src/power_cap*.{c,h}` | A request for DEFAULT, the report that the frame is sent, and the stop of the RTC watchdog |
| `src/net/net_server.{c,h}`, `src/supervision.{c,h}`, `src/main.c` | The state of the port, the age of the signs of life, one pass of `update_job` |
| `src/poll/poll_thread.{c,h}`, `src/button/button_zephyr.c` | Pause; no action during an update or before the confirmation |
| `src/cfg/cfg_records.h`, `src/event_log.h` | `CFG_ID_UPDATE`; events 12 to 16 |
| `scripts/sim_target.sh`, `scripts/check_wifi_image.py`, `scripts/check_firmware_options.py` | The Wi-Fi image and the measuring image use the bootloader. The QEMU, push and poll images stay as they are. Checks of the signed file, the bootloader size, its options and equal keys |
| `scripts/flash_board.sh` (new) | Check of 6.5, flash, and erase of the last block of both slots |
| `scripts/check_update_key.py` (new) | Refuses each key that MCUboot publishes |
| `docs/` | Test cases TC-029, TC-104, TC-372 and new ones, risk register, key management, compliance matrix, manual `docs/site/how-to/update-the-firmware.md`, troubleshooting, CHANGELOG |

**Why the last block of the slots is erased over USB:** a firmware that was not confirmed leaves its trailer there. The bootloader would then swap the old image back over the one from USB.

Order of work, each step with its tests, a commit and a push:

1. **Trials:** A1 to A5, with limits. Also: does the real bootloader run in the QEMU of `sim_target.sh`? The result goes into a report.
2. Bootloader build, watchdog, version, product record, overlays, checks, CI. A deviation record for the key (ADR-0007 item 2 asks for a key of our own).
3. `image_check`, `image_sign`.
4. `update_rx`, `update_flash`, light, cap, poll, button.
5. `update_confirm`, `update_result`, events.
6. Web requests, page, simulation.
7. Board tests, manual, evidence.

## 6. Test and verification plan

### 6.1 Which test shows what
| Part of SYS-029 | Unit | Simulation | Board | Test case |
|---|---|---|---|---|
| A correct image installs and runs | | S1 | B1 | TC-029 |
| Wrong signature or a changed byte is refused | U1, U2 | S2 | B2 | TC-029 |
| Power loss at any point | U3 | S3, S4 | B5, B6 | TC-029 |
| Back within 60 s | U4 | S4 | B3 | TC-029, TC-104 |
| Settings are kept | U5 | S3 | B1, B3, B4 | TC-029 |
| Light and flash (SW-024, SYS-018) | U3 | S1 | B1 | TC-372 |

The texts of the annex get their own test cases with their numbers.

### 6.2 Unit tests on the PC
- U1 `image_check`: each error, records that point outside the file, a missing product record, other hardware, an older data format; a fuzz test.
- U2 `image_sign`: changed header, record, signature and last byte; another key; no signature.
- U3 `update_rx`: each request in each state, another session, a session that ends, positions, sizes 0, 1, 4095, 4096, 4097 and the maximum, all time limits. The false flash records each erase: none before RECEIVE. Slot 1 starts with a good, a bad and a half trailer.
- U4 `update_confirm`: 19.9 s, 20 s, 24.9 s, 25 s, a gap, a thread that never starts, a closed port, no Wi-Fi, no way back, a failed write.
- U5 `update_result`: each row of 4.5; the event comes one time only.
- `DP_UPDATE` is not dark at the DEFAULT cap, with the light off and at the lowest brightness.
- Mutants: hash, signature, product, data format, session, erase before RECEIVE, "confirmed" before `begin`, 20 s, 25 s.

### 6.3 Simulation on the PC
- S1: upload with the page. Files of up to 96 KB, because the simulated slots are small. No session, wrong origin, no CSRF token, wrong type, wrong password, two sessions, a push during the upload.
- S2: 200 files with one changed byte. The seed is fixed and in the log.
- S3: a stop at each erase and write of an upload, at the record and at the mark. After each: valid settings. A tool that uses the rules of MCUboot reads the flash file and says which image would start. **The simulation has no bootloader.**
- S4: the simulator of MCUboot with "offset", our slot size and write size: a stop at each flash step, in both directions. It runs in CI, because it needs Rust.
- S5, if step 1 shows that it works: the real bootloader with two small images in QEMU, stopped at random times.

### 6.4 On the board
| Test | Pass |
|---|---|
| B1: 20 updates over Wi-Fi, two of them with the maximum size, with a push each 5 s | 20 of 20, the right hash each time. Heap at least 25 % and stacks at least 20 % free. Each push answered in 10 s. Settings the same |
| B2: a changed, an unsigned and a cut file, a signed sample program, an image without Wi-Fi | All refused, the firmware goes on |
| B3: maximum-size images that hang: before the drivers, after them, at the start of `main`, at 10 s and at 24 s. Also: an error in the initialisation, a port that does not open, a failed identity | The old hash is back within 60 s, each time. Settings the same |
| B4: today's firmware, new, today's, new, each over USB. Then USB over a version that is not confirmed | The firmware from USB runs. Settings the same |
| B5: 100 resets at random times over the serial line: upload, swap, first start | A firmware runs, settings the same. **A reset is not a power cut** |
| B6: 100 real power cuts, later, with a power switch (D133) | The same. **SYS-029 stays "not verified" until then** |

Without Wi-Fi coverage, a good version must confirm itself. This is one more run in B1.

### 6.5 Safety check before each flash of a board
No eFuse write function in the bootloader or the firmware, searched by address, and no option for secure boot or flash encryption.

## 7. Risks and open questions

| Risk | Answer |
|---|---|
| Foreign firmware, because the key is public. It could also raise the current limit (RISK-057) | Login and password. No unit leaves the owner with this key. This is a rule for people: no release build exists yet that could enforce it. `check_update_key.py` is ready for it |
| A bad bootloader | It is written only over USB, and USB repairs it |
| A hang before the watchdog | A3 in step 1, with a fallback |
| The ring keeps its last picture during the swap, with no limit logic | The last picture is the update picture at the lowest cap |
| RAM during an upload | A4 in step 1, with a limit and a fallback |
| "Settings are kept" with an older version | Refused when its data format is older |

Open for the owner: the texts of the annex.

## 8. Rollout and rollback

**Rollout:** the first change over USB with `flash_board.sh`; the settings stay. **Rollback:** today's firmware over USB, also without an erase of the settings.
