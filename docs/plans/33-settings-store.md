# 33 -- Settings that survive a power cut (design doc)

- **Status:** Approved, revision 3 (owner, Ben Spoor, 2026-12-24; `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`). A readiness check must give GO before the first code (RV-044)
- **Date:** 2026-12-24  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-019 (Approved 2026-12-24); SW-023, SW-024, SW-025 (Approved 2026-12-24); prepares SYS-015, SYS-041 and SW-017
- **EGM review record:** RV-044. **Decision record:** ADR-0042 (Accepted)

## 1. Problem definition

The device forgets everything at a power cut. Today the only choice of a user is the flow that runs. Later, the Wi-Fi network, the device name, the brightness and the web password follow. All need one store that a power cut cannot damage.

**In scope:** the store, the wipe, and the first stored setting: the name of the predefined flow that runs. The simulation keeps its settings between two starts.

**Out of scope:**
- The page, the Wi-Fi and the login that change settings. Each has its own plan.
- User flows and several enabled flows (SYS-056). They need more room and get their own area (plan 31, not written yet; SW-017). Record 1 of this plan is an interim for one predefined flow.
- The button and the page that ask for a factory reset (SYS-041). This plan gives them the function.
- The unit passphrase, the device key and all certificates (also the client certificate of SYS-036). ADR-0007 item 6 puts them in separate areas.
- Encryption. ADR-0007 stage 3 adds it. Until then, a person with the board can read the store. The first stored setting is not a secret. A plan that stores a secret must address this.

## 2. Constraints and assumptions

- C1: SW-006: the cap goes to DEFAULT within [100] ms after the USB source gets weaker. SW-009: the edge interrupt runs within [1] ms.
- C2: SW-011: the main loop runs at least every [50] ms. SW-010: the watchdog time is [8] s and only the main loop feeds it.
- C3: SYS-057: the light has at most three flashes in one second. A save must not change the light.
- C4: No heap. The limits of `docs/standards/` apply.
- C5: The flash erases in units of 4096 bytes and writes in units of 4 bytes (devicetree of the ESP32-C3). ADR-0007 needs units of 32 bytes later, so an image has a multiple of 32 bytes now.
- A1: An erase of one sector takes at most [600] ms. This is the time limit in the flash driver of Espressif (`SECTOR_ERASE_TIMEOUT_MS`), not a measurement. Measure it on the board, and again with encryption.
- A2: A write of 64 bytes stops the processor for less than [1] ms. **Not verified.** Measure it on the board. If it is longer, make the piece smaller (32 bytes).
- A3: A power cut damages only the sector that is erased or written at that moment. **Not verified.** TC-019 on the board tests it.
- A5: A bit that a power cut left half written can read correctly one time and wrongly later. Rule 12 keeps a second good image for this reason. TC-019 on the board tests it.
- A4: The settings together need less than [2016] bytes. Estimate: Wi-Fi 100, device name 32, token 64, password hash 64, flow name 32, others 100.

## 3. Alternatives considered

ADR-0042 compares the Zephyr settings subsystem, NVS, one copy in each sector, added copies and doing nothing. This plan uses added copies with an erase only at start.

## 4. Technical plan

```mermaid
flowchart LR
  T[Any thread] -->|cfg_service_set| R[Settings in RAM]
  R --> M[Main loop<br/>cfg_service_step]
  M -->|64 bytes in one pass| F[(eight sectors)]
  B[Start, LEDs dark] -->|read, then erase old sectors| F
```

*Figure: the paths to the flash.*

### 4.1 Layout in flash

The area has 8 sectors of 4096 bytes. A sector holds **images** one after the other, from offset 0, each at a multiple of 32. All numbers are little endian.

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | magic `0x314E4D4C` (the text `LMN1`) |
| 4 | 4 | sequence number, from 1 |
| 8 | 2 | length of the payload, a multiple of 4, at most 2016 |
| 10 | 1 | format, 1 |
| 11 | 1 | flags: bit 0 = `WIPE`; other bits 0 |
| 12 | length | payload |
| 12 + length | 0 to 28 | zero bytes, so that the image has a multiple of 32 bytes |
| last 4 | 4 | CRC-32 (IEEE) of all bytes of the image before it |

The size of an image is `(length + 16)` rounded up to 32, at most 2048 bytes. A payload of 2016 bytes gives 2032, rounded up to 2048.

The payload is a list of **records**: number (2 bytes), length (2 bytes), data, then zero bytes up to a multiple of 4. A record number occurs at most one time. Record 1 is the name of the flow, 1 to 32 bytes without a zero at the end.

### 4.2 Rules of the core

1. **Scan of a sector**, from offset 0: if all bytes from here to the end are 0xFF, stop; this is the **end**. If a header with the magic, a length of at most 2016 (a multiple of 4) and an image that fits in the sector is here, go on after that image, good or not. If not, go on 32 bytes further. An offset of 4096 is also an end.
2. **Good image:** found by the scan, and the CRC is correct.
3. **The next image starts at the end that the scan of rule 1 finds.** So a new image never starts inside the declared length of a damaged one. The trial for ADR-0042 lost settings without this rule.
4. **Load:** take the good image of format 1 with the highest sequence number. None: the settings are empty, and each user of a setting takes its default. After a read error, read the sector up to three times. If it stays unreadable, log it, do not use the sector in this run, and add 1000 to the sequence number. A sector holds at most 128 images, so a hidden image cannot win over a later one.
5. **Sequence number:** one more than the highest number of any good image of any format. An image with a number above 0xF0000000 is not good. **Each attempt uses a new number**, also a failed one. So an older image cannot win over a later one.
6. **Place of a save:** the end of the sector in use, if the image fits there. If not, the next blank sector in the order 0 to 7, 0. One blank sector stays free for a wipe. The store tells after each save if one more image of the largest size has a place. If not, the state is `FULL` and changes are refused until the next start, so no accepted change gets lost.
7. **Check:** after the write, read the image back in pieces and compare. A difference is a failed attempt. The next attempt goes to the next blank sector, because the declared length of a failed image can be wrong and hide what comes after it.
8. **Same content:** settings that are equal to the last saved ones are not written.
9. **Unknown records** stay in the payload. So an older firmware after a rollback (SYS-029) does not delete settings of the newer one.
10. **Newer format:** an older firmware does not read such an image and does not erase the sector of the newest one. This does not apply after a wipe.
11. **Damaged list of records** in an image with a correct CRC: keep the records before the first bad one and log it.
12. **Clean at start:** after the load, erase each sector that is not blank, except the sector of the loaded image, the sector with the newest good image outside that sector, and the sector of rule 10. No erase if a sector is unreadable. An erase error is logged. The device runs, and the next start tries again.
13. **Wipe:** write an image with an empty payload and the flag `WIPE`. After its check, the wipe is **in force**: `cfg_service_state` gives `CFG_WIPED`, and all changes are refused until the next start. The caller starts the device again.
14. **Start after a wipe:** the newest image has the flag. Erase each other sector that is not blank, without an exception, and check that it is blank. Then write an empty image without the flag to a blank sector and check it. Then erase the sector of the wipe image. A cut at any step leaves the flag or an empty image as the newest, so the next start completes the work. If a step fails because of a flash error, stop there: the flag stays the newest, changes are refused, the state is `CFG_WIPED`, the device runs with the defaults, and the next start tries again.

### 4.3 Service

`cfg_service` has the settings in RAM (`now`, with a counter that goes up at each change), a copy for the save (`work`) and one mutex. The mutex protects `now`, the counter and the state. It is held only for a copy in RAM, never during a flash operation. `cfg_service_step` runs one time in each pass of the main loop.

| State | Event in a step | Action | Next |
|---|---|---|---|
| `IDLE` | A wipe is wanted | Build the wipe image in `work` | `WRITE` |
| `IDLE` | The counter differs from the saved one, and [200] ms passed since the last change or [2] s since the first change that is not saved | Build the image in `work`, note the counter | `WRITE` |
| `WRITE` | - | Write the next 64 bytes | `WRITE`, after the last piece `CHECK` |
| `WRITE`, `CHECK` | A wipe is wanted and this is not the wipe image | Stop this attempt (it counts as failed) | `IDLE` |
| `CHECK` | The next 256 bytes are equal | At the end: attempts = 0, saved counter = noted counter, `work` counts as saved | `CHECK`, at the end `IDLE`, `FULL` (rule 6) or `WIPED` |
| `WRITE`, `CHECK` | Error or difference | Count the attempt; `work` does not count as saved | `RETRY`. After three attempts, or without a blank sector, `FAILED` |
| `RETRY` | [1] s passed | - | `IDLE` |
| `FAILED` | A new change or a wipe | Attempts = 0 | `IDLE` |
| `FULL` | A wipe is wanted | As in `IDLE`: the free sector takes it | `WRITE` |
| `WIPED` | - | Nothing until the next start | `WIPED` |

- A change during `WRITE` or `CHECK` changes only `now` and the counter. The next `IDLE` saves it. It is accepted only if the store has a place for it after the running save; if not, `cfg_service_set` returns `-EAGAIN`.
- In `IDLE`, settings that are equal to `work` are not written if `work` counts as saved. The saved counter then becomes equal.
- Before `cfg_service_init`, a step does nothing.
- A wipe clears `now` at once. `cfg_service_set` then returns `-ESHUTDOWN`. A wipe that fails goes on with a new attempt each [1] s, as long as a blank sector exists. If none exists, the state is `CFG_FAILED`, and the caller must tell the user that the reset is not done. The caller shows the reset as done only at `CFG_WIPED`.
- `cfg_service_state` gives `CFG_SAVED`, `CFG_PENDING`, `CFG_FAILED`, `CFG_FULL` or `CFG_WIPED`, so a page can tell the user the truth (SYS-015).
- The supply is not checked. A write that a power cut stops does not damage the last good image.

**Room:** between two starts there is room for at least 10 saves of the largest image (five sectors with two images; one sector is in use, one holds the second good image, one is free for a wipe), and about 60 saves with 300 bytes of settings.

**Wear:** a start erases a sector at most one time, and nothing else erases. So a client that changes settings all the time fills the area one time and cannot wear out the flash.

### 4.4 Start

1. `power_cap_zephyr_init`. The cap is DEFAULT.
2. `flow_thread_init`, then the frame hook, then one `power_cap_zephyr_pass`. It sends a dark frame, so that LEDs that were on before a warm reset go dark.
3. `cfg_service_init`: load, clean, complete a wipe. At most 8 erases, [4.8] s with A1. This is less than the watchdog time. The usual case is no erase, or one.
4. `flow_thread_start(name)`, then a sleep of [40] ms, so that the flow thread runs one time. Without it, the frame mux sees no sign of life since step 2 and shows a false fault. Then the panel of the simulation and the loop.

The cap cannot rise before the loop runs, because it needs [6] counted reads. So a start with an erase gives the higher cap later than the [850] ms of SW-005 (4). This needs an owner decision (Q1). An edge of the supply during the erase is handled after it; the cap is DEFAULT, so SW-007 counts no event.

**Which flow:** the stored name, if a predefined flow has it. If not, `default-status`. After a reset by the watchdog, the start uses `default-status` and does not change the stored name. So a flow that stops the firmware cannot stop it again and again. A power cut and a normal start use the stored name.

**Who applies a change:** the caller first calls `flow_thread_select`. Only if it returns 0, the caller calls `cfg_service_set`. So an unknown name is never stored.

### 4.5 Non-functional

- **Testability:** the core has no Zephyr call. A fake flash cuts the power at each byte. `cfg_service` gets its `struct cfg_flash` as a parameter, so its tests use the same fake.
- **Audit:** log lines for load (sector, number, length), save, failure, full, erase and wipe. Never a value.
- **Security:** the store treats flash content as untrusted: all lengths are checked before use, and a test with random bytes covers the scan and the records. An old image stays in the flash until the next start. SW-025 covers the wipe.
- **Resources (estimate):** RAM 4.3 KiB: `now` 2016 bytes, `work` 2048 bytes, a piece of 256 bytes for the check. Flash about 4 KiB.
- **Regulatory:** the plan supports the CRA rows on data protection and on factory reset. It gives no evidence for encryption.

## 5. Detailed implementation plan

### 5.1 Files

| File | Change |
|---|---|
| `sw/app/src/crc32.[ch]` | `flow_crc32` moves here from `flow/flow_export.[ch]` as `crc32_ieee_of`. The name must not collide with `crc32_ieee` of Zephyr |
| `sw/app/src/cfg/cfg_store.[ch]` | Core: scan, load, place, clean, wipe. Pure C |
| `sw/app/src/cfg/cfg_records.[ch]` | Records in a payload. Pure C |
| `sw/app/src/cfg/cfg_service.[ch]` | States of 4.3 |
| `sw/app/src/cfg/cfg_flash_zephyr.[ch]` | `int cfg_flash_zephyr_open(struct cfg_flash *to)` on `flash_area` of `cfg_partition`. Tested in the suite `cfg_flash` on the simulated flash |
| `sw/app/src/flow_thread.[ch]` | `flow_thread_init` and `flow_thread_start(name)` instead of `flow_thread_start(void)` |
| `sw/app/src/app_frame.[ch]` | `app_frame_pass(user, now_ms)`: `flow_thread_show`, then `cfg_service_step`. The hook of `main.c` and `on_pass` of `sim_panel.c` both call it. Tested by the simulation tests: without it, no save happens |
| `sw/app/src/power_cap_zephyr.[ch]` | `bool power_cap_zephyr_watchdog_reset(void)`: the cause that the start read. Tested in the suite `power_cap_zephyr` with its fake of the reset cause |
| `sw/app/src/main.c`, `CMakeLists.txt`, `prj.conf` | Start order of 4.4; `CONFIG_FLASH`, `CONFIG_FLASH_MAP` |
| `sw/app/src/sim/sim_panel.c`, `panel.html` | A choice of a flow is saved; the page shows the state of the store (new field in `sim_state.[ch]` and its suite) |
| `sw/app/boards/esp32c3_devkitm.overlay`, `native_sim_native_64.overlay` | Partition (5.3) |
| `sw/app/tests/cfg_store/`, `cfg_records/`, `cfg_service/`, `cfg_flash/` | New suites; the fake flash is in `sw/app/tests/cfg_common/fake_flash.[ch]` |
| `sw/app/tests/flow_thread/`, `flow_parse/`, `flow_validate/`, `scripts/build_flow_tools.sh`, `sw/app/tests/mutants/flow-crc-ignored.patch` | Follow the changed names and files |
| `sw/app/tests/mutants/mutants.json` and patches | New mutants (section 6) |
| `sw/app/sim_tests/test_sim.py`, `scripts/sim_run.sh`, `scripts/sim_target.sh` | A flash file for each test; the new cases of section 6 |
| `scripts/ci_sw.sh` | `cfg_store` and `cfg_records` in `PURE_C` (host compile, clang-tidy) and in the list with 100 % |

### 5.2 Signatures

```c
/* cfg_store.h */
#define CFG_SECTORS 8U
#define CFG_SECTOR_SIZE 4096U
#define CFG_ALIGN 32U
#define CFG_PAYLOAD_MAX 2016U
#define CFG_IMAGE_MAX 2048U
#define CFG_PIECE 64U

struct cfg_flash {                     /* each returns 0 or a negative errno */
	int (*read)(void *user, uint32_t offset, void *to, size_t len);
	int (*write)(void *user, uint32_t offset, const void *from, size_t len);
	int (*erase)(void *user, uint32_t offset, size_t len);
	void *user;
};
struct cfg_store {
	const struct cfg_flash *flash;
	uint32_t sequence;             /* the highest number used */
	uint8_t sector;                /* sector in use */
	uint16_t end;                  /* next free offset in it */
	uint8_t blank;                 /* one bit for each blank sector */
	uint8_t bad;                   /* one bit for each sector with a flash error */
	bool wiping;                   /* rule 14 is not complete: no save */
};
/* Load, clean, and complete a wipe (rules 4, 12, 14). payload has CFG_PAYLOAD_MAX bytes.
 * 0: loaded. -ENOENT: no settings, *len is 0. -EIO: no sector can be read, *len is 0. */
int cfg_store_start(struct cfg_store *s, const struct cfg_flash *flash, uint8_t *payload,
		    size_t *len);
/* Makes the image in place: the payload is already at image + 12. Uses a new number and reserves
 * the place. Gives the offset in the area and the size.
 * 0, -EINVAL (len), -ENOSPC (rule 6). */
int cfg_store_begin(struct cfg_store *s, uint8_t image[CFG_IMAGE_MAX], size_t len, bool wipe,
		    uint32_t *offset, size_t *size);
void cfg_store_failed(struct cfg_store *s); /* rule 7: the next image goes to a blank sector */
bool cfg_store_room(const struct cfg_store *s); /* a place for one more largest image */

/* cfg_records.h */
enum cfg_id { CFG_ID_FLOW = 1 };
/* Length of the data, or -ENOENT, or -EMSGSIZE if it does not fit in cap. */
int cfg_records_get(const uint8_t *p, size_t len, uint16_t id, void *to, size_t cap);
/* Replaces or adds a record. New length of the payload, or -ENOSPC without a change. n = 0 deletes. */
int cfg_records_set(uint8_t *p, size_t len, size_t cap, uint16_t id, const void *from, size_t n);
/* Length of the part with correct records (rule 11). */
size_t cfg_records_check(const uint8_t *p, size_t len);

/* cfg_service.h */
enum cfg_service_state { CFG_SAVED, CFG_PENDING, CFG_FAILED, CFG_FULL, CFG_WIPED };
int cfg_service_init(const struct cfg_flash *flash);  /* before the loop; result of cfg_store_start */
int cfg_service_get(uint16_t id, void *to, size_t cap); /* any thread; as cfg_records_get */
/* Any thread. 0, -ENOSPC (settings too large), -EAGAIN (FULL), or -ESHUTDOWN after a wipe. */
int cfg_service_set(uint16_t id, const void *from, size_t n);
void cfg_service_wipe(void);                          /* any thread */
void cfg_service_step(uint32_t now_ms);               /* main loop only */
enum cfg_service_state cfg_service_state(void);       /* any thread */

/* flow_thread.h */
int flow_thread_init(void);
int flow_thread_start(const char *preset); /* NULL or an unknown name: default-status */
```

An error of `cfg_service_init` does not stop the start: the device runs with the defaults and the log has the error.

### 5.3 Partition

- ESP32-C3: `/delete-node/ &storage_partition;` in the overlay, then `cfg_partition: partition@3b0000` with 32 KiB and `flow_partition: partition@3b8000` with 160 KiB (reserved for plan 31), both `compatible = "zephyr,mapped-partition"`. The image slots do not move.
- `native_sim`: `cfg_partition` with 32 KiB at `0x100000`, behind the last partition of the board (the simulated flash has 2 MiB), and `write-block-size = <4>` as on the target. Zephyr keeps this flash in a file, by default `flash.bin` in the current folder. `scripts/sim_run.sh` gives `--flash=build-sim/flash.bin`. Two simulations must not share a file: the trial for ADR-0042 gave wrong results for this reason. So each test gives its own file.

### 5.4 Order of work

1. `crc32`, `cfg_store`, `cfg_records`, their suites, mutants and the CI list.
2. `cfg_service` with its suite.
3. Partitions, `flow_thread`, `app_frame`, `main`, the simulation page and its tests.
4. Checks on the ESP32-C3 image in QEMU, documents, changelog.

## 6. Test and verification plan

| Test | What | Pass |
|---|---|---|
| TC-371, `cfg_store` | Cut at **each** byte of a save, in a sector with room and at a change of the sector. Cut at 64 points of each erase of a start. The last byte and the sector are damaged in part. A second and a third cut in the next starts | Always the old or the new settings, complete |
| TC-371 | 100 000 random cuts with fixed seeds, payloads of 0 to 2016 bytes | The same. Zero losses |
| TC-371 | Rule 3: a cut in a long image, then a short save, then a start | The short save is there |
| TC-371 | Rule 7: a failed write leaves a wrong but valid length; other settings are saved; a start | The later settings are there |
| TC-371 | Rule 4: a sector is unreadable in one start only; a save, or a wipe; a normal start | The later settings, or the wipe |
| TC-371 | Rule 12: the newest image becomes bad after a start | The image before it |
| TC-371 | Rule 5: a write is complete, the check fails one time, other settings are saved | The later settings are there after a start |
| TC-371 | A flash error at each call; a sector that never erases; all sectors damaged; a newer format; the area full | Rules 4 to 12 |
| TC-371 | Golden bytes of one image | Equal to a table that is written by hand |
| TC-372, `cfg_service`, `main` on `native_sim` | The flash callbacks of the simulated flash record all calls during start, saves, `FULL` and a wipe | No erase after the first pass of the loop. At most one write of 64 bytes in a pass |
| TC-372 | Frames before, during and after a save | Equal to the frames of a run without a save |
| TC-373, `cfg_store` | Wipe with a cut at each byte and at each step of the next start; an erase or a write that fails in the start after it; a sector of a newer format | SW-025 |
| `cfg_service` | One case for each row of the table in 4.3; a change during `WRITE`; changes each 100 ms for 10 s | As the table. A save at the latest [2] s after the first change |
| `cfg_records` | Limits, unknown records, damaged lists; 1 000 000 random payloads with ASan and UBSan | No crash; rules 9 and 11 |
| Simulation | Choose a flow, kill the process, start again with the same file; an unknown flow name | The flow is there; HTTP 400 and the old name stays stored |
| Start, on `native_sim` with the fake reset cause of `power_cap_zephyr` | A slow erase of 500 ms at the start | The first light is the flow and not a fault |
| Start, the same | A watchdog reset with a stored flow | `default-status`; the stored name does not change |
| QEMU | Start with an empty partition, and with a flash image that has an image of settings (made by a script from the golden bytes) | One start, no reset; the log names the stored flow |
| Mutants | At least 10: rule 3, rule 5, rule 7, the number after a read error, no check, no CRC, erase of the sector in use, wipe without the flag, no free sector for a wipe, erase in the loop | All killed |
| Board, TC-019 | 1000 cuts with a switched supply | **Cannot run without the board.** SYS-019 stays not verified until then |
| Board, TC-372 | Time of an erase and of a write; loop period and interrupt time during a write | **Cannot run without the board** |

Coverage: 100 % statements and branches for `cfg_store` and `cfg_records`; 90 % and 80 % for `cfg_service` and `cfg_flash_zephyr`.

## 7. Risks and open questions

- RISK-017: settings lost by a power cut. RISK-067 (new): a flash operation stops the processor.
- An older image can come back if the newest one loses bits later. The log then shows a lower number. This is accepted; the other choice is no settings at all.
- A device that runs for months can become `FULL`. It then refuses changes, and the page must ask the user to start the device again. No page exists yet, so the plan of the page must do this.
- **The owner accepted the recommendations of Q1 to Q3 on 2026-12-24.**
- **Q1:** Is a longer start acceptable after settings changed? At most [4.8] s, probably far less, with dark LEDs. This needs an exception in SW-005 (4): "[850] ms, or [850] ms after the end of the erase of SW-024 at a start". Recommended: yes.
- **Q2:** ADR-0042: own store or Zephyr NVS? Recommended: own store, because NVS erases while the device runs, and that breaks SW-011.
- **Q3:** Is it acceptable that the device needs a new start after at least 10, and usually about 60, saves? Recommended: yes. The other choice is an erase while the ring is dark for up to [0.6] s, with exceptions in SW-005, SW-006 and SW-011.

## 8. Rollout / rollback and traceability

New: ADR-0042, SW-023, SW-024, SW-025, RISK-067, TC-371, TC-372, TC-373. No code starts before the owner approves these and this plan. No device is in use, so there is no old data. If the plan fails, remove `sw/app/src/cfg/`; the device starts with `default-status` as today.
