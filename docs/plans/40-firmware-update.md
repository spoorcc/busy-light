# 40 -- Firmware update over the network (design doc)

- **Status:** Approved by the owner on 2026-12-31 (D135, revision 4)
- **Date:** 2026-12-31  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-029 (Approved, D129), SW-004, SW-039 to SW-044; touches SW-006, SW-007, SW-010, SW-024, SW-033, SW-036, SYS-018, SYS-026
- **Requirement texts to approve with this plan:** [annex](40-annex-requirement-drafts.md)
- **EGM review record:** RV-055
- **Decision records:** ADR-0007 (Accepted, stage 1), ADR-0052 (Accepted, D134)
- **Owner decisions:** D129 to D135

## 1. Problem definition

A new firmware needs a USB cable today. This plan lets a user install a firmware file on the web page. A file that is damaged, not for this product or without a valid signature is refused. A new version that does not work is replaced by the previous one.

**Out of scope:** eFuses, secure boot and flash encryption (stages 2 and 3 of ADR-0007); a download by Lumnal itself, for example from the release page of the project (owner question of 2026-12-31; its own plan, on top of this one); a new bootloader over the network and a post-quantum signature (ADR-0052); a private release key and a release build; an update through the setup network, where `update/*` gives 404.

## 2. Constraints, facts and assumptions

- C1: Never an eFuse. The check of section 6.5 runs before each flash of a board.
- C2 (corrected after the approval, by the trials): Static RAM: at most 360 208 bytes, the limit of the linker with the bootloader. The image of today has 354 928. The poll and server stacks get 6144 bytes in step 2, which gives 4096 bytes. The highest use that was measured is 4280 bytes. The **signed** image: at most 1 376 256 bytes, 75 % of a slot. The firmware refuses a larger file.
- C3: The processor stops while the flash erases. So SW-024 needs an amendment.
- C4: The server handles one connection at a time. A body has at most 4096 bytes, and a connection ends 3 s after its handshake. These limits stay.
- C5: The key is the default one of MCUboot, and everyone has its private part (D132). **The signature then finds only errors, not attacks. The login, the password and the network are the only protection.** The page and the manual say "test version".
- F1 (measured, `docs/verification/reports/update-swap-trial.md`): with 967 516 bytes a swap takes 10.9 s ("offset"), 46 ms for each block of 4096 bytes. A start takes 1.2 s. The bootloader needs 42 560 of 65 536 bytes. The firmware needs 7 744 bytes less static RAM, but its limit is 18 432 bytes lower.
- F2 (read in the source): the watchdog driver of Zephyr stops the main watchdog when a firmware starts, before `main`. Our firmware starts it again in `power_cap_zephyr_init`. So the watchdog option of MCUboot does not cover a hang between these two points.
- F3 (measured earlier): a login answer takes about 2 s, from the handshake to the end of the password check.

| Assumption, **not verified** | Pass | If it fails |
|---|---|---|
| A1: longest stop of the processor for one block | 500 ms | Back to the owner: SW-024 text |
| A2: upload of 336 pieces (the maximum size) | 3 minutes | Back to the owner: a longer connection |
| A3: the RTC watchdog, started by the bootloader with 10 s, restarts a firmware that hangs before its own watchdog runs (4.4) | Restart after 8 to 12 s | Fallback in 4.4, then back to the owner |
| A4: lowest free heap during an upload with a push each 5 s | 25 % of each heap (SYS-026) | Smaller stacks first (4 KB, built as a trial), then back to the owner |
| A5: calculation time of hash and signature for the maximum size | 10 s | A longer wait on the page |

**Result of step 1, 2026-12-31: all five passed, and QEMU can run S5.** See `docs/verification/reports/update-trials.md`.

Step 1 measures them on the development kit with trial code that is never merged. The patch is an annex of the report `docs/verification/reports/update-trials.md`.

| Trial | Code | Measurement | Runs |
|---|---|---|---|
| A1 | A loop that erases and writes slot 1, and a timer of the main loop | The longest gap between two passes, on the console | 400 blocks, two times |
| A2, A4 | One request without a password, which writes 4096 bytes to slot 1. A Python client on the PC | Time on the PC. `measure.conf` gives the lowest free heap. Pieces in one connection of 3 s | 5 uploads |
| A3 | The watchdog functions in the bootloader. Images that hang in PRE_KERNEL_2, POST_KERNEL and at the start of `main` | Time on the serial line from the start to the next start | 3 for each image |
| A5 | The hash over 1 376 256 bytes of slot 1 in parts of 16 KB, and one ECDSA check | `k_uptime_get` | 5 |
| QEMU | The bootloader and two small images in the QEMU of `sim_target.sh` | It swaps and goes back, or not | 1. No pass value: it decides on S5 |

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

The values come from two new options: `LUMNAL_HARDWARE` (default 2; `measure.conf` sets 1) and `LUMNAL_DATA_FORMAT` (default 1). The file and the C code use the same options.

| Bytes | Content |
|---|---|
| 0 to 3 | The letters `LMNL` |
| 4 to 5 | Hardware: 1 = development kit, 2 = Lumnal board |
| 6 to 7 | Number of the stored-data format. It starts with 1 |

Lumnal refuses a file without this record, for other hardware, or with a lower data format than its own. So a sample program with the public key is refused, and an old version cannot erase settings that it does not know. A build without `LUMNAL_UPDATE` gets no record (corrected in step 7: the build gave it one, so Lumnal would have taken a firmware that no later update can replace).

Later, a post-quantum signature goes into a record of type 0x00A1, outside the protected part (ADR-0052). This plan does not build it. But the bootloader of this plan must accept such a file: `MCUBOOT_USE_TLV_ALLOW_LIST=n`. Else each device needs USB for the change. `image_check` skips unknown records outside the protected part. It refuses an unknown record in the protected part: a later version can use this for a rule that old firmware must not ignore.

A file with the hash of the running firmware is refused too: there is nothing to do.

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
- **Light first:** in WAIT_LIGHT the main loop sets the cap to DEFAULT (`power_cap_zephyr_hold`) and shows the picture. When the frame is sent, the state becomes RECEIVE. No erase happens before that. After 5 s without this, the upload ends with an error.
- **Check:** the server thread does it between connections, 16 KB in one pass. In this state it does not wait for clients between two passes. Order: header and size, hash over the data read back, signature, record of 4.2. Then it stores the update record (4.5) and waits until the settings service has saved it, at most 5 s: CFG_SAVED, or CFG_FULL when the record took the last room of the store. Only then it sets the mark for a trial start and goes to RESTART. Each other result of the service is the error `store`. The restart comes 3 s later, so the page can read the state.
- **End without effect:** 60 s without a piece, 10 minutes in total, an error, a restart, or the end of the session (logout, new password, time, or a new login that takes its place). The state becomes NONE. This does not apply in RESTART: the mark is set, so only the restart follows. An error after the update record was stored puts the previous record back. Jenkins polling and the normal light come back. Without the mark, the bootloader ignores slot 1.
- **Other work:** Jenkins polling pauses. Pushes are accepted, but wait for the end of the present connection, up to 3 s. The button does nothing during an update.

**Answers and errors.** `GET update` gives this JSON:
`{"state":"receive","next":8192,"size":967516,"error":"","confirmed":true,"running":{"version":"0.1.0","build":"...","hash":"1a2b3c4d"},"last":{"result":"none","reason":"","hash":""}}`. The states are `none`, `light`, `receive`, `check`, `restart`. The results are `none`, `tried`, `ok`, `back`.

| Cause | C value | HTTP code of a request | `error` | Event |
|---|---|---|---|---|
| Wrong state, not confirmed, or a reset is open | -EBUSY | 409 | not changed | none |
| Other session | -EPERM | 403 | not changed | none |
| File too large | -EFBIG | 413 | `size` | refused |
| Wrong position or length | -EINVAL | 409, with the next position | not changed | none |
| No firmware file, or damaged records | -ENOEXEC | in CHECK, or 400 for the first piece | `file` | refused |
| Other product | -ENODEV | in CHECK | `product` | refused |
| Other hardware | -ENXIO | in CHECK | `hardware` | refused |
| Older data format | -EPROTO | in CHECK | `older` | refused |
| The same firmware | -EALREADY | in CHECK | `same` | refused |
| Wrong hash | -EBADMSG | in CHECK | `damaged` | refused |
| Wrong or missing signature | -EACCES | in CHECK | `signature` | refused |
| Flash fault | -EIO | 500, or in CHECK | `flash` | refused |
| Record not stored | -ENOSPC | in CHECK | `store` | refused |
| Light not ready in 5 s | -ETIME | in WAIT_LIGHT | `light` | refused |
| Time over, session over, or cancelled | -ETIMEDOUT, -ECONNRESET, -ECANCELED | none | `time`, `session`, `cancelled` | cancelled |

The password gives the same codes as in `POST password`.

### 4.4 First start and the way back
The rule runs only when the bootloader has a way back: `mcuboot_swap_type()` gives REVERT. A firmware from USB has none, and starts normally.

**Healthy** means all of these, without a gap for 20 s:
- the main loop runs, and the flow thread gives its heartbeat;
- the identity is loaded, and the server thread and the Wi-Fi thread have started;
- each of the two gave a sign of life in the last 10 s.

A gap starts the 20 s again. After the 20 s, the version confirms itself in the first moment in which the port of the server is open or no network is there. The time that the port needs after a join is no gap. So a slow join does not send a good version back.
**Limit of this rule:** when the network comes only after the confirmation, a port that does not open is not found.

At 25 s after the start without a confirmation, the device shows the update picture, restarts, and the bootloader swaps back.

**Light until the confirmation:** the cap stays at DEFAULT, because the LEDs keep their last frame during a swap and no limit logic runs then. `update_job_main_pass` calls `power_cap_zephyr_hold` in each pass, because the start also releases it (`app_start.c`). After a hang, the ring keeps its last status for up to 25 s (8 s and the swap). RISK-002 leaves this open for the owner.

| Case, with an image of the maximum size | Time to the old version |
|---|---|
| Not healthy: 25 s, swap 15.5 s, start 1.2 s | 42 s |
| The main loop hangs just before 25 s: 8 s more | 50 s |
| Hang before the watchdog: 10 s, swap, start | 27 s |

The limit is 60 s. The first two leave 10 s or more for old, slow flash.

**Hang before the watchdog (F2).** The bootloader starts the RTC watchdog of the chip with 10 s, and feeds it during a swap. It replaces the two weak functions `mcuboot_watchdog_setup` and `mcuboot_watchdog_feed`. The firmware stops this watchdog in `power_cap_hw_wdt_start`, after its own one runs. An error in the initialisation then also gives a restart. Its action is a reset of the system. The store of SW-007 must survive it, and the cause must read as a watchdog reset; A3 checks both. Fallback, if A3 fails: our watchdog starts in a `SYS_INIT` directly after its driver.

If the write of the confirmation fails, the firmware tries again in each second until 25 s.

**Stored data and resets while not confirmed:** the version saves settings in the present format only. The web reset is refused (409), and the button does nothing. `begin` is refused while a reset is open, so no reset continues in a new version.

After a hang, the restart is a watchdog reset. So the old version shows the default flow until the next start, and SW-007 counts it. Three of them in 10 minutes keep the light at the lowest level until the power is off and on. This stays, and the manual says it.

### 4.5 How Lumnal knows the result
A new settings item `CFG_ID_UPDATE` = 10, 20 bytes: state (1 = TRIED, 2 = OK, 3 = BACK), reason (0 = not known, 1 = not healthy after 25 s), two zero bytes, and the first 8 bytes of the hash of the old and of the new image. Written before the mark, with the limits of SW-024. The new version writes the reason 1 before its restart, when there is time; a missing one is not a fault. Refused files change nothing here: they are in the event list.

| When | Meaning | Action |
|---|---|---|
| State TRIED, the new image runs, not confirmed | On trial | None. The page shows `tried` |
| State TRIED, the new image confirms itself, or runs and is confirmed at a start | Installed | State OK, event |
| State TRIED, the old image runs at a start | Went back, or the power failed before the swap | State BACK, event |
| State TRIED, another image runs | Flashed over USB | State NONE, no event |
| State OK or BACK | Known | No event. The page shows the last result |

### 4.6 Version and page
- The version has three parts: `sw/app/VERSION`, `git describe`, and the first 8 digits of the image hash. The log and the page show them. **The hash is the proof in all tests** of which image runs.
- `VERSION` starts with 0.1.0. It changes with each version that the owner publishes.
- Page, part "Device": versions, "test version", file, password, progress, last result. It asks again before an older version. After RESTART it asks for Lumnal for 120 s. Sessions end at a restart, so it then shows the login. After the login it shows "on trial", and then the result. After 120 s it says: Lumnal is not in the network yet, look again later.
- Events: started, installed, went back, refused, cancelled. SW-036 needs an amendment.

## 5. Detailed implementation plan

New files, in `sw/app/src/update/`:

| File | Content |
|---|---|
| `image_check.{c,h}` | Reads header, records and the product record. Pure C, untrusted input |
| `image_sign.{c,h}` | Hash, and the list of signature checks. At first ECDSA P-256 with PSA |
| `update_rx.{c,h}` | The states of 4.3. Pure C, flash and time from outside |
| `update_flash.h`, `update_flash_mcuboot.c`, `update_flash_sim.c` | Slot 1, the mark, the confirmation |
| `update_confirm.{c,h}` | The rule of 4.4. Pure C |
| `update_record.{c,h}` | The record of 4.5. Pure C |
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
	uint16_t signature_len;	/* 0: no signature (added in step 3) */
	uint8_t signature[72];
};
struct image_read { int (*read)(void *user, uint32_t at, uint8_t *to, size_t len); void *user; };
struct image_want { uint32_t max; uint16_t hardware, data_format; uint8_t hash[32]; }; /* of the running firmware */
/* 0, or -ENOEXEC, -ENODEV, -ENXIO, -EPROTO, -EALREADY, -EFBIG, -EIO (table in 4.3). */
int image_check(const struct image_read *from, uint32_t file_size, const struct image_want *want,
		struct image_info *to);

/* One pass of at most 16 KB. 1: go on, 0: good, -EBADMSG, -EACCES, -EIO. */
int image_sign_begin(struct image_sign *s, const struct image_read *from, const struct image_info *i);
int image_sign_step(struct image_sign *s);

/* update_flash_mcuboot.c with flash_img on the chip, update_flash_sim.c in the simulation. */
struct update_flash {
	int (*open)(void *user);	/* the first erase is here */
	int (*write)(void *user, const uint8_t *data, size_t len, bool last);
	int (*read)(void *user, uint32_t at, uint8_t *to, size_t len); /* 0 is the header */
	int (*mark)(void *user);	/* trial start */
	int (*confirm)(void *user);
	bool (*way_back)(void *user);
	int (*running_hash)(void *user, uint8_t to[32]);
	uint32_t max;			/* of a file */
	void *user;
};

enum update_state { UPDATE_NONE, UPDATE_WAIT_LIGHT, UPDATE_RECEIVE, UPDATE_CHECK, UPDATE_RESTART };
struct update_info { enum update_state state; uint32_t next, size; int error; };
void update_rx_init(struct update_rx *u, const struct update_flash *flash);
/* 0, -EBUSY, -EPERM, -EFBIG, -EINVAL, -ENOEXEC, -EIO. */
int update_rx_begin(struct update_rx *u, int64_t now_ms, const uint8_t session[16], uint32_t size);
int update_rx_light(struct update_rx *u, int64_t now_ms); /* the frame is sent: opens the flash */
int update_rx_piece(struct update_rx *u, int64_t now_ms, const uint8_t session[16], uint32_t at,
		    const uint8_t *data, size_t len);
int update_rx_end(struct update_rx *u, const uint8_t session[16]);
int update_rx_checked(struct update_rx *u, int result); /* RESTART or NONE */
void update_rx_stop(struct update_rx *u, int error);
int update_rx_cancel(struct update_rx *u, const uint8_t session[16]);
void update_rx_session_gone(struct update_rx *u, const uint8_t session[16]);
void update_rx_step(struct update_rx *u, int64_t now_ms); /* the time limits */
void update_rx_info(const struct update_rx *u, struct update_info *to);

struct confirm_seen { bool healthy, network, port_open; };
enum confirm_do { CONFIRM_NOTHING, CONFIRM_WAIT, CONFIRM_NOW, CONFIRM_RESTART };
void update_confirm_init(struct update_confirm *c, bool way_back, uint32_t now_ms);
enum confirm_do update_confirm_step(struct update_confirm *c, const struct confirm_seen *seen,
				    uint32_t now_ms);
/* After CONFIRM_NOW. ok: finished. Else CONFIRM_NOW comes again after 1 s, until 25 s. */
void update_confirm_done(struct update_confirm *c, bool ok, uint32_t now_ms);

#define UPDATE_RECORD_LEN 20U
enum update_result { RESULT_NONE = 0, RESULT_TRIED = 1, RESULT_OK = 2, RESULT_BACK = 3 };
struct update_record { uint8_t result, reason, from[8], to[8]; };
int update_record_read(const uint8_t *data, size_t len, struct update_record *to); /* -EBADMSG */
void update_record_write(const struct update_record *r, uint8_t to[UPDATE_RECORD_LEN]);
/* True: the record changed; store it and add the event. */
bool update_record_look(struct update_record *r, const uint8_t running[32], bool confirmed);

int update_job_init(const struct update_flash *flash); /* before the threads */
void update_job_main_pass(uint32_t now_ms);	/* main loop: light, cap, confirmation, restart */
bool update_job_server_pass(void);		/* server thread; true: call again at once */
/* server thread (added in step 4): update_job_begin, _piece, _end, _cancel, _session_gone, _info */
bool update_job_busy(void);			/* button, poll: an update runs, or not confirmed */
```

`update_job` holds the only `struct update_rx`. (Corrected in step 4: there is no mutex.) Only the server thread uses it. The main loop reads one word with the number and the state of the upload, and answers with the same word when the ring shows the update. So it never waits for an erase, and an old answer does not count. `web_login` gets `void web_login_on_end(void (*gone)(const uint8_t id[WEB_ID_LEN]))`. It is called from `web_login_end`, the time check in `web_login_find`, `web_login_init` and `place`.

Changed files (`sw/app/` unless named):

| File | Change |
|---|---|
| `sysbuild.conf`, `sysbuild/mcuboot.conf` (new) | MCUboot, "offset", ECDSA P-256, default key, `MCUBOOT_USE_TLV_ALLOW_LIST=n` |
| `bootloader/` (new Zephyr module, only for MCUboot) | The two watchdog functions |
| `VERSION` (new), `CMakeLists.txt`, `Kconfig.lumnal` | Version, new files, `LUMNAL_UPDATE`, `LUMNAL_HARDWARE`, `LUMNAL_DATA_FORMAT`, `LUMNAL_RELEASE` (runs `check_update_key.py` in the build), the product record: a file from the two options, given to `imgtool` with `--custom-tlv-file` in `MCUBOOT_EXTRA_IMGTOOL_ARGS`. The public key in C comes from the same key file as that of the bootloader |
| `wifi_check.conf` | `IMG_MANAGER`, `STREAM_FLASH`, `IMG_ERASE_PROGRESSIVELY`, `LUMNAL_UPDATE` |
| `boards/esp32c3_devkitm.overlay` | The reserved area in the place of the `lpcore` partitions |
| `boards/native_sim_native_64.conf` | `LUMNAL_UPDATE=y`. No `BOOTLOADER_MCUBOOT`. The two slots of the board file stay: 420 KB each, at 0xc000 and 0x75000. So the largest file is 322 560 bytes. `update_flash_sim.c` starts one block later, like "offset". Hash, confirmation and way back of the running image come from the environment, like the reset words |
| `src/web/web_api.c`, `web/web.html`, `web/web.js` | The requests, with a check of their own for the binary body; the page |
| `src/web/update_api.{c,h}` (new) | The JSON of the update and the codes of its answers |
| `src/web/web_json.{c,h}` | Numbers of 7 digits. Today 6 is the limit, and the maximum size has 7 |
| `src/app_start.c`, `src/app_frame.c` | The pass of `update_job`, and the hold of the cap |
| `src/web/web_login.{c,h}` | A call when a session ends |
| `src/frame_mux.{c,h}`, `src/flow_thread.{c,h}`, `src/device_pattern.{c,h}` | New first rank "update", also when the light is off. `DP_UPDATE`: 8 LEDs with equal gaps, white, steady |
| `src/led_out.{c,h}`, `src/power_cap_hw.c` | The report that a frame is sent; the stop of the RTC watchdog. The cap uses `power_cap_zephyr_hold`, which exists |
| `src/net/net_server.{c,h}`, `src/supervision.{c,h}`, `src/main.c` | The state of the port, the age of the signs of life, one pass of `update_job` |
| `src/poll/poll_thread.{c,h}`, `src/button/button_zephyr.c` | Pause; no action during an update or before the confirmation |
| `src/cfg/cfg_records.h`, `src/event_log.h` | `CFG_ID_UPDATE`; events 12 to 16 |
| `scripts/sim_target.sh`, `scripts/check_wifi_image.py`, `scripts/check_firmware_options.py` | The Wi-Fi image and the measuring image use the bootloader. The QEMU, push and poll images stay as they are. Checks of the signed file, its product record, the bootloader size, its options and equal keys |
| `scripts/ci_sw.sh` | The new files in the lists for strict compile and 100 % coverage |
| `scripts/flash_board.sh`, `scripts/tests/test_flash_board.py` (new) | Check of 6.5, flash, and erase of the last block of both slots |
| `scripts/check_update_key.py`, `scripts/tests/test_check_update_key.py` (new) | Refuses each key that MCUboot publishes |
| `scripts/mcuboot_sim.sh`, `scripts/mcuboot-sim-lumnal.patch` (new), `.github/workflows/ci.yml` | S4: a copy of MCUboot, a device with our slots (448 blocks of 4096 bytes, so its limit of 128 blocks changes too) and write size 4, `cargo test --features sig-ecdsa,swap-offset,validate-primary-slot` (corrected in step 2: the bootloader uses TinyCrypt). A new CI job |
| `board_tests/update_faults/` (new) | One image with a choice of the fault: the list of B3, and padding to the maximum size |
| `scripts/board_update.py`, `scripts/tests/test_board_update.py` (new) | Upload client and random resets for B1, B2 and B5 |
| `tests/{image_check,image_sign,update_rx,update_confirm,update_record,update_job}/` , `sim_tests/test_update.py` (new) | Section 6 |
| `docs/` | Test cases TC-029, TC-104, TC-372 and new ones, risk register, key management, compliance matrix, manual `docs/site/how-to/update-the-firmware.md`, troubleshooting, CHANGELOG |

**Why the last block of the slots is erased over USB:** a firmware that was not confirmed leaves its trailer there. The bootloader would then swap the old image back over the one from USB.

Order of work, each step with its tests, a commit and a push:

1. **Trials:** A1 to A5, with limits. Also: does the real bootloader run in the QEMU of `sim_target.sh`? The result goes into a report.
2. Bootloader build, watchdog, version, product record, overlays, checks, CI. A deviation record for the key (ADR-0007 item 2 asks for a key of our own).
3. `image_check`, `image_sign`.
4. `update_rx`, `update_flash`, light, cap, poll, button. (Step 4 sets the mark directly after the checks. The update record before it, and the button and the poll before the confirmation, come with step 5.)
5. `update_confirm`, `update_record`, events.
6. Web requests, page, simulation. (Corrected in step 6: `image_sign` also compares the record with the hash of the key, because the bootloader refuses a file that names another key. In the simulation, a start with a mark changes only the name of the firmware, so tests can see the trial and the way back.)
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
- U1 `image_check`: each error, records that point outside the file, a missing product record, an unknown record, the same firmware, other hardware, an older data format; a fuzz test.
- U2 `image_sign`: changed header, record, signature and last byte; another key; no signature.
- U3 `update_rx`: each request in each state, another session, a session that ends, positions, sizes 0, 1, 4095, 4096, 4097 and the maximum, all time limits. Session end, cancel and time in RESTART change nothing. The false flash records each erase: none before RECEIVE. Slot 1 starts with a good, a bad and a half trailer.
- U4 `update_confirm`: 19.9 s, 20 s, 24.9 s, 25 s, a gap, a thread that never starts, no way back, a failed write. The network comes at 1, 5, 10, 19 and 24 s, with the port open 1 s later or never; it is lost and comes back; it never comes.
- U5 `update_record`: each row of 4.5; the event comes one time only; a record of a wrong length.
- U6 `update_job`: the cap is DEFAULT until the confirmation. The mark comes only after the save (CFG_SAVED or CFG_FULL), and never after another result. The web reset (409) and the button do nothing before the confirmation; `begin` gives 409 with an open reset (text D). Each setting that is saved before the confirmation has the present format (text C).
- U7 `web_login`: each of the four ways in which a session ends, also a third login.
- U8 `check_update_key.py`: each published key fails, a new key passes (text F).
- U9 `flash_board.sh`: a file with an eFuse write function, or with an option for secure boot, stops it before the flash. This test comes first, because it guards a step that nobody can undo.
- Present suites: `web_api` gets the requests, `flow_mux` the rank "update", `web_json` the numbers of 7 digits.
- `DP_UPDATE` is not dark at the DEFAULT cap, with the light off and at the lowest brightness.
- Mutants: hash, signature, product, data format, session, erase before RECEIVE, "confirmed" before `begin`, 20 s, 25 s, port, cap before the confirmation, CFG_SAVED.

### 6.3 Simulation on the PC
- S1: upload with the page. Files of up to 322 560 bytes, because the simulated slots are small. No session, wrong origin, no CSRF token, wrong type, wrong password, two sessions, a push during the upload.
- S2: 200 files with one changed byte. The seed is fixed and in the log.
- S3: a stop at each erase and write of an upload, at the record and at the mark. After each: valid settings. A tool that uses the rules of MCUboot reads the flash file and says which image would start. **The simulation has no bootloader, and `flash_img` runs only on the board and in S5.**
- S4: the simulator of MCUboot with "offset", our slot size and write size: a stop at each flash step, in both directions. It runs in CI, because it needs Rust.
- S5, if step 1 shows that it works: the real bootloader with two small images in QEMU, stopped at random times.

### 6.4 On the board
| Test | Pass |
|---|---|
| B1: 20 updates over Wi-Fi, two of them with the maximum size, with a push each 5 s | 20 of 20, the right hash each time. "Healthy" begins at most 3 s after the start, because only 5 s are free; more goes back to the owner. Heap at least 25 % and stacks at least 20 % free. Each push answered in 10 s. Settings the same |
| B2: a changed, an unsigned and a cut file, a signed sample program, an image without Wi-Fi | All refused, the firmware goes on |
| B3: maximum-size images that hang: before the drivers, after them, at the start of `main`, at 10 s and at 24 s (corrected in step 7: the last one also never says that it is healthy, because a firmware that worked for 20 s is confirmed and stays). Also: an error in the initialisation, a port that does not open, a failed identity | The old hash is back within 60 s, each time. Where the image runs long enough (10 s, 24 s, port, 25 s), it changes every setting first; the old version reads all of them (text C). The log shows no cap above DEFAULT before the restart |
| B4: today's firmware, new, today's, new, each over USB. Then USB over a version that is not confirmed | The firmware from USB runs. Settings the same |
| B5: 100 resets at random times over the serial line: upload, swap, first start | A firmware runs, settings the same. **A reset is not a power cut** |
| B6: 100 real power cuts, later, with a power switch (D133) | The same. **SYS-029 stays "not verified" until then** |

Two more runs in B1: a good version confirms itself without Wi-Fi coverage, and with a router that starts 15 s later. For this the PC opens a second Wi-Fi network, or the owner switches the router.

### 6.5 Safety check before each flash of a board
No eFuse write function in the bootloader or the firmware, searched by address, and no option for secure boot or flash encryption.

## 7. Risks and open questions

| Risk | Answer |
|---|---|
| Foreign firmware, because the key is public. It could also raise the current limit (RISK-057) | Login and password. No unit leaves the owner with this key. This is a rule for people. A build with `LUMNAL_RELEASE` fails with this key, but no release process uses it yet |
| A bad bootloader | It is written only over USB, and USB repairs it |
| A hang before the watchdog | A3 in step 1, with a fallback |
| The ring keeps its last picture during a swap, with no limit logic (RISK-002) | The cap is DEFAULT before each swap. The update picture shows, except after a hang: then an old status can stay for up to 25 s |
| RAM during an upload | A4 in step 1, with a limit and a fallback |
| "Settings are kept" with an older version | Refused when its data format is older |

Closed with D135: the texts of the annex, and the old status that can stay for up to 25 s after a hang (RISK-002).

## 8. Rollout and rollback

**Rollout:** the first change over USB with `flash_board.sh`; the settings stay. **Rollback:** today's firmware over USB, also without an erase of the settings.
