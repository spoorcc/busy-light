# 33 -- Settings that survive a power cut (design doc)

- **Status:** Approved, revision 5. The owner (Ben Spoor) approved revision 3 on 2026-12-24 (`docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`), and then the corrections with the build after a GO (`docs/journal/2026-12-24-board-check-and-revision-4.md`). Revision 5 corrects the findings of the readiness check on revision 4 inside that decision. Readiness: RV-044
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
- A5: A bit that a power cut left between two values can read as 0 at one start and as 1 at the next. This applies to the bytes of a write and to a full sector of an erase. So a sector can read as blank although its erase did not end. Rules 3, 5, 12 and 16 are made for this. TC-019 on the board tests it.
- A4: The settings together need less than [2000] bytes. Estimate: Wi-Fi 100, device name 32, token 64, password hash 64, flow name 32, others 100.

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

The area has 8 sectors of 4096 bytes. All numbers are little endian. The first 32 bytes of a sector are its **mark**: the number `0x454E4D4C` (the text `LMNE`), then 28 bytes 0xFF. The start writes the mark after it erased the sector and read it back. After the mark, a sector holds **images** one after the other, from offset 32, each at a multiple of 32.

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | magic `0x314E4D4C` (the text `LMN1`) |
| 4 | 4 | sequence number, from 1 |
| 8 | 2 | length of the payload, a multiple of 4, at most 2000 |
| 10 | 1 | format, 1 |
| 11 | 1 | flags: bit 0 = `WIPE`; other bits 0 |
| 12 | length | payload |
| 12 + length | 0 to 28 | zero bytes, so that the image has a multiple of 32 bytes |
| last 4 | 4 | CRC-32 (IEEE) of all bytes of the image before it |

The size of an image is `(length + 16)` rounded up to 32, at most 2016 bytes. So a sector holds two images of the largest size.

The payload is a list of **records**: number (2 bytes), length (2 bytes), data, then zero bytes up to a multiple of 4. A record number occurs at most one time. Record 1 is the name of the flow, 1 to 32 bytes without a zero at the end.

### 4.2 Rules of the core

The header, the flags and the CRC are the same in all formats. Only the payload can change with the format.

1. **Scan of a sector**, from offset 32 in steps of 32 bytes. At each offset: if a **good image** starts here, note it and go on after it. If not, go on 32 bytes further. So a damaged header never hides a good image behind it.
2. **Good image:** the magic, a number from 1 to 0xF0000000, a length of at most 2000 (a multiple of 4), an image that fits in the sector, and a correct CRC. If only the CRC is wrong, read the image again, three times in total.
3. **State of a sector:** *blank* (a correct mark, then only 0xFF), *clean* (a correct mark, good images from offset 32 without a gap, then only 0xFF), or *damaged* (all else). A sector without a mark is damaged, also if it reads as only 0xFF. The **end** of a clean sector is the offset after its last image.
   **Erase** of a sector, in this order: if the mark is correct, write zeros over its 28 bytes 0xFF, and ignore an error; erase; read back, all must be 0xFF; write the mark; read it back. If one of the last four fails, the sector is *stuck*. So an erase that a cut stops never looks complete.
4. **Unreadable sector:** a read error is tried again, three reads in total. If one sector stays unreadable, a wipe can be hidden in it. So the start stops: nothing is erased or written, the settings are the defaults, and the store is **locked** until the next start. A read error that goes away therefore loses nothing.
5. **Number:** each new image has the highest used number plus 1, also after a failed attempt. A number never occurs two times. At the start, the highest used number is the highest one of: all good images of any format; and, in a damaged sector, each header that fulfils rule 2 apart from the CRC and has a number at most 4096 above the highest good one. If a sector is damaged, the start adds 16. At 0xF0000000 there is no room and no place.
6. **Wipe line:** the highest number of a good image with the flag `WIPE`, in any format, or 0. An image below the line is never loaded and never kept.
7. **Load:** the good image of format 1 with the highest number, if it is above the wipe line. Read its payload one time and calculate the CRC again over the bytes that were read. If it is wrong, take the next lower number, and use no sector in use (rule 8). If no candidate reads correctly, or after four wrong ones, lock the store as in rule 4. If there is no candidate, the settings are empty, and each user of a setting takes its default.
8. **Sector in use:** the sector of the loaded image, if it is clean. If not, there is no sector in use.
9. **Place of a save:** the end of the sector in use, if the image fits there. If not, the next blank sector in the order 0 to 7, 0, which then is the sector in use. The search starts after the sector of the last image, or at sector 0 if there is none. A save never takes the last blank sector; only an image with the flag can.
10. **Room:** there is room if one more image of the largest size has a place by rule 9. Without room, changes are refused until the next start, so no accepted change gets lost.
11. **Check:** after the write, read the image back in pieces and compare. A difference or an error is a failed attempt. Then there is no sector in use: the next attempt goes to a blank sector.
12. **Clean at start** (not after a wipe, see rule 16): erase each sector that is not blank, except: the sector of the loaded image; the sector with the newest good image of format 1 outside that sector, if it is above the wipe line; and the sector of the newest good image of any newer format, if it is above the wipe line. A stuck sector is logged and not used in this run; the other sectors are cleaned.
13. **Unknown records** stay in the payload. So an older firmware after a rollback (SYS-029) does not delete settings of the newer one.
14. **Damaged list of records** in an image with a correct CRC: keep the records before the first bad one and log it.
15. **Wipe:** write an image with an empty payload and the flag `WIPE`. After its check, the wipe is **in force**: all changes are refused until the next start. The caller starts the device again.
16. **Start after a wipe:** the good image with the highest number has the flag.
    1. If this image is at offset 32 of its sector and all other sectors are blank, the wipe is complete. The settings are empty. Its sector is the sector in use, if it is clean. Later saves have no flag.
    2. If not: if no sector is blank, erase one that has neither this image nor the newest good image of format 1.
    3. Write a **new** image with the flag to the next blank sector, never behind an old image, and check it. After a failed check, use the next blank sector.
    4. Erase all other sectors that are not blank. Then the wipe is complete, and the sector of the new image is the sector in use.
17. **A wipe that cannot be completed:** if step 3 finds no place or step 4 leaves a stuck sector, stop. The highest number still has the flag, so each next start tries again. Until then the settings are the defaults, changes are refused, and the service reports it. This is the decision of the owner of 2026-12-24: do not store new settings while old ones can still be in the flash.

**Why rule 16 writes a new image first:** the image that the start finds can be one that a power cut stopped. It reads correctly now and can be wrong at the next start. If the start erases on its word, a second cut can bring old settings back. The new image was written and read back without a cut, so it stays.

**What a cut can do:** the setting of a save that a cut stopped can appear at the next start, or go away at a later one, until the next save. The settings are always one complete state: that one or the last one that was saved.

### 4.3 Service

`cfg_service` has the settings in RAM (`now`, with a counter that goes up at each change), a copy for the save (`work`) and one mutex. The mutex protects `now`, the counter, the stored value `room` and the state. It is held only for work in RAM, never during a flash operation. `cfg_service_step` runs one time in each pass of the main loop.

**Begin** of a save is one step under the mutex: copy `now` to `work`, note the counter, call `cfg_store_begin` (RAM only), and store the new `room`. So no change can come between the copy and the reserved place. **Begin** of a wipe is the same with an empty payload.

| State | Event in a step | Action | Next |
|---|---|---|---|
| `IDLE` | A wipe is wanted | Begin of a wipe | `WRITE`; `-ENOSPC`: `FAILED` |
| `IDLE` | A change is open, and [200] ms passed since the last change or [2] s since the first open change. `now` is equal to `work`, and `work` counts as saved | The change is saved without a write | `IDLE` |
| `IDLE` | The same times, and `now` is different from `work`, or `work` does not count as saved | Begin of a save | `WRITE`; `-ENOSPC`: `FAILED` |
| `WRITE`, `CHECK`, `RETRY`, `FAILED` | A wipe is wanted and `work` is not a wipe | In `WRITE` and `CHECK`: `cfg_store_failed`. Attempts = 0. **This row goes before all others** | `IDLE` |
| `WRITE` | - | Write the next 64 bytes | `WRITE`; after the last piece `CHECK` |
| `CHECK` | The next 256 bytes are equal | At the end: attempts = 0; `work` counts as saved | `CHECK`; at the end `IDLE`, or `WIPED` for a wipe |
| `WRITE`, `CHECK` | Error or difference | `cfg_store_failed`; store the new `room`; count the attempt; `work` does not count as saved | `RETRY`. After three attempts of a save: `FAILED` |
| `RETRY` | [1] s passed | - | `IDLE` (the times of a change count as passed) |
| `FAILED`, `work` is not a wipe | A change after the failure | Attempts = 0 | `IDLE` |
| `FAILED`, `work` is a wipe | - | Nothing until the next start | `FAILED` |
| `WIPED`, `LOCKED`, `UNCLEAN` | - | Nothing until the next start | the same |

- **A change is open** if the counter of `now` is different from the counter of the last successful save. After the start no change is open, also if there were no settings. A failed attempt keeps the change open.
- `LOCKED` comes from rules 4 and 7, or if the flash cannot be opened. `UNCLEAN` comes from rule 17. Both come only from the start.
- A wipe has no limit of three attempts. Each attempt takes a blank sector, so it ends after at most 9.
- A change during `WRITE` or `CHECK` changes only `now` and the counter. The next `IDLE` saves it.
- `cfg_service_set` checks in this order: a wipe is wanted, or `WIPED`: `-ESHUTDOWN`. `LOCKED` or `UNCLEAN`: `-EROFS`. The new value is equal to the value in `now`: 0; in the state `FAILED` the counter also goes up, so that the device tries to save again. No `room`: `-EAGAIN`. The payload is too large: `-ENOSPC`. It uses the stored `room` in all states, also directly after the start.
- The time of a change is the time of the first step that sees the new counter.
- Before `cfg_service_init`, a step does nothing.
- `cfg_service_init` loads the payload into `work + 12` and copies it to `now`. `work` counts as saved only if the result is 0 and rule 14 removed nothing.
- `cfg_service_wipe` clears `now` at once and returns 0. In `LOCKED` and `UNCLEAN` it returns `-EROFS` and does nothing.
- `cfg_service_state` gives the first that applies: `CFG_LOCKED`; `CFG_UNCLEAN`; `CFG_WIPED`; `CFG_FAILED` (state `FAILED`); `CFG_PENDING` (a wipe is wanted, a change is open, or the state is `WRITE`, `CHECK` or `RETRY`); `CFG_FULL` (no `room`); `CFG_SAVED`.
- **For the caller of a wipe:** start the device again only at `CFG_WIPED`. At `CFG_FAILED`, tell the user that the reset is not done. At `CFG_UNCLEAN` after a start, tell the user that old settings can still be in the device, and do not start it again by software.
- The supply is not checked. A write that a power cut stops does not damage the last good image.

**Room without a flash error:** between two starts there is room for at least 10 saves of the largest image (five sectors with two images; one sector holds the loaded image, one the second good image, one is free for a wipe), and about 60 saves with 300 bytes of settings. After a return from a newer firmware, one more sector is kept: at least 8 and about 48.

**Wear:** a start erases a sector at most one time, and nothing else erases. So a client that changes settings all the time fills the area one time and cannot wear out the flash.

### 4.4 Start

Steps 2 to 4 are the function `app_start` in `app_start.c`, so that a test can run them. `main` calls step 1, `app_start` and the loop.

1. `power_cap_zephyr_init`. The cap is DEFAULT.
2. `flow_thread_init`, then the frame hook, then one `power_cap_zephyr_pass`. It sends a dark frame, so that LEDs that were on before a warm reset go dark.
3. `cfg_service_init`: load, clean, complete a wipe. At most 8 erases, [4.8] s with A1. This is less than the watchdog time. The usual case is no erase, or one. The first start of a new device erases all 8 sectors, because they have no mark.
4. `flow_thread_start(name)`, then a sleep of [40] ms, so that the flow thread runs one time. Without it, the frame mux sees no sign of life since step 2 and shows a false fault. Then the panel of the simulation and the loop.

The cap cannot rise before the loop runs, because it needs [6] counted reads. So a start with an erase gives the higher cap later than the [850] ms of SW-005 (4). This needs an owner decision (Q1). An edge of the supply during the erase is handled after it; the cap is DEFAULT, so SW-007 counts no event.

**Which flow:** the stored name, if a predefined flow has it. If not, `default-status`. After a reset by the watchdog, the start uses `default-status` and does not change the stored name. So a flow that stops the firmware cannot stop it again and again. A power cut and a normal start use the stored name.

**Who applies a change:** the caller first calls `flow_thread_select`. Only if it returns 0, the caller calls `cfg_service_set`. So an unknown name is never stored. If the light changes but the store refuses the name, the answer of the simulation page is HTTP 200, and the page shows from the state that the choice is not saved. HTTP 400 is only for an unknown name.

### 4.5 Non-functional

- **Testability:** the core has no Zephyr call. A fake flash cuts the power at each byte. `cfg_service` gets its `struct cfg_flash` as a parameter, so its tests use the same fake.
- **Audit:** log lines for load (sector, number, length), save, failure, full, erase and wipe. Never a value.
- **Security:** the store treats flash content as untrusted: all lengths are checked before use, and a test with random bytes covers the scan and the records. An old image stays in the flash until the next start. SW-025 covers the wipe.
- **Resources (estimate):** RAM 4.3 KiB: `now` 2000 bytes, `work` 2016 bytes, a piece of 256 bytes for the check. Flash about 4 KiB.
- **Regulatory:** the plan supports the CRA rows on data protection and on factory reset. It gives no evidence for encryption.

### 4.6 Trial of the rules

A draft of the core ran on the PC with a fake flash with the bits of A5 (2026-12-24, throwaway program, not in the repository). 208 000 starts with about 130 000 power cuts, and 40 000 more starts with flash errors: no lost setting, no lost wipe, no old bytes after a wipe, no false lock. The same trial found the error in each of these changed programs: numbers of damaged images ignored, no mark, the mark not made invalid, no lock after a read error, no second image kept. It did not find: rule 16 without the new image, and no free sector for a wipe. These two need the directed tests of section 6.

## 5. Detailed implementation plan

### 5.1 Files

| File | Change |
|---|---|
| `sw/app/src/crc32.[ch]` | `flow_crc32` moves here from `flow/flow_export.[ch]` as `crc32_of(p, len)`, with `crc32_add(crc, p, len)` for pieces: start with 0, give the last result back in. `crc32_of(p, len)` is `crc32_add(0, p, len)`. The names must not collide with those of Zephyr |
| `sw/app/src/cfg/cfg_store.[ch]` | Core: scan, load, place, clean, wipe. Pure C |
| `sw/app/src/cfg/cfg_records.[ch]` | Records in a payload. Pure C |
| `sw/app/src/cfg/cfg_service.[ch]` | States of 4.3 |
| `sw/app/src/cfg/cfg_flash_zephyr.[ch]` | `int cfg_flash_zephyr_open(struct cfg_flash *to)` on `flash_area` of `cfg_partition`. Tested in the suite `cfg_flash` on the simulated flash |
| `sw/app/src/flow_thread.[ch]` | `flow_thread_init` and `flow_thread_start(name)` instead of `flow_thread_start(void)` |
| `sw/app/src/app_frame.[ch]` | `app_frame_pass(user, now_ms)`: `flow_thread_show`, then `cfg_service_step`. The hook of `main.c` and `on_pass` of `sim_panel.c` both call it. Tested by the simulation tests: without it, no save happens |
| `sw/app/src/app_start.[ch]` | `int app_start(const struct cfg_flash *flash, bool watchdog)`: steps 2 to 4 of 4.4 without the panel. Suite `app_start` with the fake flash, a stub of the LED driver that records the frames, and the real `cfg_service`, `flow_thread` and `power_cap_zephyr` |
| `sw/app/src/power_cap_zephyr.[ch]` | `bool power_cap_zephyr_watchdog_reset(void)`: the cause that the start read. Tested in the suite `power_cap_zephyr` with its fake of the reset cause |
| `sw/app/src/main.c`, `CMakeLists.txt`, `prj.conf` | Start order of 4.4; `CONFIG_FLASH`, `CONFIG_FLASH_MAP` |
| `sw/app/src/sim/sim_panel.c`, `panel.html` | A choice of a flow is saved; the page shows the state of the store (new field in `sim_state.[ch]` and its suite) |
| `sw/app/boards/esp32c3_devkitm.overlay`, `native_sim_native_64.overlay` | Partition (5.3) |
| `sw/app/tests/cfg_store/`, `cfg_records/`, `cfg_service/`, `cfg_flash/`, `app_start/` | New suites; the fake flash is in `sw/app/tests/cfg_common/fake_flash.[ch]` |
| `sw/app/tests/flow_thread/`, `flow_parse/`, `flow_validate/`, `scripts/build_flow_tools.sh`, `sw/app/tests/mutants/flow-crc-ignored.patch` | Follow the changed names and files |
| `sw/app/tests/mutants/mutants.json` and patches | New mutants (section 6) |
| `sw/app/sim_tests/test_sim.py`, `scripts/sim_run.sh`, `scripts/sim_target.sh` | A flash file for each test; the new cases of section 6 |
| `scripts/ci_sw.sh` | `cfg_store` and `cfg_records` in `PURE_C` (host compile, clang-tidy) and in the list with 100 % |

### 5.2 Signatures

```c
/* crc32.h: CRC-32 (IEEE), as zlib. crc32_add(crc32_add(0, a, n), b, m) is the CRC of a and then b. */
uint32_t crc32_add(uint32_t crc, const uint8_t *p, size_t len);
uint32_t crc32_of(const uint8_t *p, size_t len);

/* cfg_store.h */
#define CFG_SECTORS 8U
#define CFG_SECTOR_SIZE 4096U
#define CFG_ALIGN 32U
#define CFG_MARK 32U
#define CFG_HEAD 12U
#define CFG_PAYLOAD_MAX 2000U
#define CFG_IMAGE_MAX 2016U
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
	uint8_t sector;                /* sector of the last image; the search for a blank one starts after it */
	uint16_t end;                  /* next free offset in it; CFG_SECTOR_SIZE: no sector in use */
	uint8_t blank;                 /* one bit for each blank sector */
	uint8_t stuck;                 /* one bit for each stuck sector (rule 3), for the log */
	bool closed;                   /* the start gave -EIO or -EUCLEAN: cfg_store_begin gives -EROFS */
};
/* Load, clean, and complete a wipe (rules 4 to 8, 12, 16). payload has CFG_PAYLOAD_MAX bytes.
 * 0: loaded. In all other cases *len is 0. -ENOENT: no settings. -EIO: locked (rules 4 and 7).
 * -EUCLEAN: a wipe is not complete (rule 17). */
int cfg_store_start(struct cfg_store *s, const struct cfg_flash *flash, uint8_t *payload,
		    size_t *len);
/* Makes the image in place: the payload is already at image + 12. Uses a new number and reserves
 * the place. Gives the offset in the area and the size.
 * wipe: len must be 0. 0, -EINVAL (len), -ENOSPC (rule 9), -EROFS (closed). */
int cfg_store_begin(struct cfg_store *s, uint8_t image[CFG_IMAGE_MAX], size_t len, bool wipe,
		    uint32_t *offset, size_t *size);
void cfg_store_failed(struct cfg_store *s); /* rule 11: the next image goes to a blank sector */
bool cfg_store_room(const struct cfg_store *s); /* a place for one more largest image */

/* cfg_records.h */
enum cfg_id { CFG_ID_FLOW = 1 };
/* Length of the data, or -ENOENT, or -EMSGSIZE if it does not fit in cap. */
int cfg_records_get(const uint8_t *p, size_t len, uint16_t id, void *to, size_t cap);
/* Replaces or adds a record. New length of the payload, or -ENOSPC without a change. n = 0 deletes. */
int cfg_records_set(uint8_t p[CFG_PAYLOAD_MAX], size_t len, uint16_t id, const void *from, size_t n);
/* Length of the part with correct records (rule 14). */
size_t cfg_records_check(const uint8_t *p, size_t len);

/* cfg_service.h */
enum cfg_service_state { CFG_SAVED, CFG_PENDING, CFG_FAILED, CFG_FULL, CFG_WIPED, CFG_LOCKED,
			 CFG_UNCLEAN };
/* Before the loop. Result of cfg_store_start. NULL: the flash cannot be opened, -EIO. */
int cfg_service_init(const struct cfg_flash *flash);
int cfg_service_get(uint16_t id, void *to, size_t cap); /* any thread; as cfg_records_get */
/* Any thread. 0, -ENOSPC (settings too large), -EAGAIN (no room), -ESHUTDOWN (after a wipe), or
 * -EROFS (locked or not clean). */
int cfg_service_set(uint16_t id, const void *from, size_t n);
int cfg_service_wipe(void);                           /* any thread; 0 or -EROFS */
void cfg_service_step(uint32_t now_ms);               /* main loop only */
enum cfg_service_state cfg_service_state(void);       /* any thread */

/* flow_thread.h */
int flow_thread_init(void);
int flow_thread_start(const char *preset); /* NULL or an unknown name: default-status */
```

`cfg_store_start` reads an image in pieces of 64 bytes for the CRC, on the stack. It writes to `payload` only the image of its choice.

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
| TC-371 | 100 000 random cuts with fixed seeds, payloads of 0 to 2000 bytes, bits as in A5 after a cut write and a cut erase; the same with errors of the flash | The rule "What a cut can do". Zero losses, zero locks without an error |
| TC-371 | Rule 8: a cut leaves a damaged image; a save; then each bit of the damaged header changes from 0 to 1 and from 1 to 0; a start | The later save is there |
| TC-371 | Rule 11: a failed write leaves a wrong but valid length; other settings are saved; a start | The later settings are there |
| TC-371 | Rule 5: a cut image reads as damaged in two starts, a save after each, and then as good; a start | The last save is there |
| TC-371 | Rule 3: a cut erase leaves a sector that reads as only 0xFF, with and without the old mark | The start erases it again |
| TC-371 | Rule 4: each sector in turn is unreadable in one start; a save and a wipe are refused; a normal start | No erase and no write in the first start. All settings are there after the second |
| TC-371 | Rule 7: the chosen image reads wrongly only at the second read | The next lower image, or a locked store after four |
| TC-371 | Rule 12: one sector never becomes blank | The others are cleaned; saves work |
| TC-371 | Rule 12: the newest image becomes bad after a start | The image before it |
| TC-371 | Rule 5: a write is complete, the check fails one time, other settings are saved | The later settings are there after a start |
| TC-371 | A flash error at each call; a sector that never erases; all sectors damaged; a newer format; the area full | Rules 4 to 14 |
| TC-371 | Golden bytes of one image | Equal to a table that is written by hand |
| TC-372, `cfg_service`, `main` on `native_sim` | The flash callbacks of the simulated flash record all calls during start, saves, `FULL` and a wipe | No erase after the first pass of the loop. At most one write of 64 bytes in a pass |
| TC-372 | Frames before, during and after a save | Equal to the frames of a run without a save |
| TC-373, `cfg_store` | Wipe with a cut at each byte, and at 64 points of each erase and each byte of each write of the next start, then one more start | SW-025: no byte of the old settings |
| TC-373 | The wipe image is in the sector of the old settings, and in its own sector; the old settings are also in other sectors, and in a newer format | The same |
| TC-373 | One write or one read of the start after a wipe fails, each in turn | The start completes the wipe: no byte of the old settings |
| TC-373 | One erase fails, or the errors stay; then a start without a fault | First: defaults, changes refused, `-EUCLEAN` or `-EIO`. Then: no byte of the old settings |
| TC-373 | Rule 16: the image with the flag is one that a cut stopped, with old settings in several sectors. A start with a cut at each unit of work; then the image reads as damaged; a start | The last settings, or none. Never older ones |
| TC-373 | A sector that never erases after a wipe, 5 starts | Defaults and `-EUCLEAN` at each start |
| TC-373 | A wipe image with format 2, as after a rollback | As with format 1 |
| TC-373 | The sector of the wipe image is unreadable in one start; then a normal start | First: defaults, locked. Then: no byte of the old settings |
| `cfg_service` | One case for each row of the table in 4.3; a change during `WRITE`; changes each 100 ms for 10 s | As the table. A save at the latest [2] s after the first change |
| `cfg_service` | A save fails one time without a new change; the same value again in `FAILED` | It is saved at the next attempt |
| `cfg_service` | A change between two steps at the last place of the area, in each state | It is refused, or it is saved |
| `cfg_records` | Limits, unknown records, damaged lists; 1 000 000 random payloads with ASan and UBSan | No crash; rules 9 and 11 |
| Simulation | Choose a flow, kill the process, start again with the same file; an unknown flow name | The flow is there; HTTP 400 and the old name stays stored |
| `app_start`, with the fake reset cause of `power_cap_zephyr` | A slow erase of 500 ms at the start | The first light is the flow and not a fault |
| `app_start` | A watchdog reset with a stored flow | `default-status`; the stored name does not change |
| QEMU | Start with an empty partition, and with a flash image that has an image of settings (made by a script from the golden bytes) | One start, no reset; the log names the stored flow |
| Mutants | At least 15: scan jumps over a damaged image, no new number for a failed attempt, a save after a damaged image in the same sector, no lock after a read error, no check, no CRC, erase of the sector in use, wipe without the flag, rule 16 without the new image, a sector without a mark counts as blank, an erase that keeps the mark, numbers of damaged images ignored, no second read after an erase, no free sector for a wipe, erase in the loop | All killed |
| Board, TC-019 | 1000 cuts with a switched supply | **Cannot run without the board.** SYS-019 stays not verified until then |
| Board, TC-372 | Time of an erase and of a write; loop period and interrupt time during a write | **Cannot run without the board** |

Coverage: 100 % statements and branches for `cfg_store` and `cfg_records`; 90 % and 80 % for `cfg_service`, `cfg_flash_zephyr` and `app_start`.

## 7. Risks and open questions

- RISK-017: settings lost by a power cut. RISK-067 (new): a flash operation stops the processor.
- **One bit error in a complete image** of a wipe, after the device reported it and before the next start completes it, brings the old settings back. The time is short, because the caller starts the device at once. Accepted by the author; not asked to the owner.
- An older image can come back if the newest one loses bits later. The log then shows a lower number. This is accepted; the other choice is no settings at all.
- A device that runs for months can become `FULL`. It then refuses changes, and the page must ask the user to start the device again. No page exists yet, so the plan of the page must do this.
- A sector that is unreadable or cannot be erased after a wipe stops the storage of settings for ever. The light works with the defaults. The owner chose this on 2026-12-24 (rule 17). The flash of the module gives read errors for the full chip, not for one sector, so this case is not probable. That is a judgement.
- **The owner accepted the recommendations of Q1 to Q3 on 2026-12-24.**
- **Q1:** Is a longer start acceptable after settings changed? At most [4.8] s, probably far less, with dark LEDs. This needs an exception in SW-005 (4): "[850] ms, or [850] ms after the end of the erase of SW-024 at a start". Recommended: yes.
- **Q2:** ADR-0042: own store or Zephyr NVS? Recommended: own store, because NVS erases while the device runs, and that breaks SW-011.
- **Q3:** Is it acceptable that the device needs a new start after at least 10, and usually about 60, saves? Recommended: yes. The other choice is an erase while the ring is dark for up to [0.6] s, with exceptions in SW-005, SW-006 and SW-011.

## 8. Rollout / rollback and traceability

New: ADR-0042, SW-023, SW-024, SW-025, RISK-067, TC-371, TC-372, TC-373. No code starts before the owner approves these and this plan. No device is in use, so there is no old data. If the plan fails, remove `sw/app/src/cfg/`; the device starts with `default-status` as today.
