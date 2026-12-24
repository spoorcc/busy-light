# 33 -- Settings that survive a power cut (design doc)

- **Status:** Approved, revision 8, implemented (evidence: `docs/verification/reports/sw-settings-unit-tests.md`). The owner (Ben Spoor) approved revision 3 on 2026-12-24 (`docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`), and then the corrections with the build after a GO (`docs/journal/2026-12-24-board-check-and-revision-4.md`). Revisions 5 to 7 correct the findings of the readiness checks on revisions 4 to 6 inside that decision. Revision 8 changes one error code: `-ENOTEMPTY` in the place of `-EUCLEAN`, which the C library of the ESP32-C3 does not have. Readiness: RV-044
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
- A5: Bits that a power cut left between two values can read as 0 at one start and as 1 at the next. This applies to all bytes of the write that was cut, and to the full sector of an erase that was cut. So a piece that was written in part can read as only 0xFF, and a sector can read as blank although its erase did not end. A part that was written completely, before the cut, stays. TC-019 on the board tests it.
- A4: The settings together need less than [1936] bytes. Estimate: Wi-Fi 100, device name 32, token 64, password hash 64, flow name 32, others 100.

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

The area has 8 sectors of 4096 bytes. All numbers are little endian. The first 32 bytes of a sector are its **mark**: the number `0x454E4D4C` (the text `LMNE`), then 28 bytes 0xFF. The start writes the mark after it erased the sector and read it back. After the mark, a sector holds **slots** one after the other, from offset 32. A slot has three parts:

1. The **first part**, 32 bytes: the text `LMNS`, then 28 bytes 0xFF.
2. The **image**, a multiple of 32 bytes (table).
3. The **last part**, 32 bytes: the text `LMNC`, then 28 bytes 0xFF. It is written only after the image was read back and is correct.


| Offset in the image | Size | Field |
|---|---|---|
| 0 | 4 | magic `0x314E4D4C` (the text `LMN1`) |
| 4 | 4 | sequence number, from 1 |
| 8 | 2 | length of the payload, a multiple of 4, at most 1936 |
| 10 | 1 | format, 1 |
| 11 | 1 | flags: bit 0 = `WIPE`; other bits 0 |
| 12 | length | payload |
| 12 + length | 0 to 28 | zero bytes, so that the image has a multiple of 32 bytes |
| last 4 | 4 | CRC-32 (IEEE) of all bytes of the image before it |

The size of an image is `(length + 16)` rounded up to 32, at most 1952 bytes. A slot is 64 bytes larger, so at most 2016 bytes, and a sector holds two slots of the largest size.

The payload is a list of **records**: number (2 bytes), length (2 bytes), data, then zero bytes up to a multiple of 4. A record number occurs at most one time. Record 1 is the name of the flow, 1 to 32 bytes without a zero at the end.

### 4.2 Rules of the core

The header, the flags and the CRC are the same in all formats. Only the payload can change with the format.

1. **Scan of a sector**, from offset 32 in steps of 32 bytes. At each offset: if a **good image** starts here, note it and go on after it. If not, go on 32 bytes further. So a damaged part never hides a good image. Rule 14 prevents that a value in a stopped image looks like an image itself.
2. **Good image:** the magic, a number from 1 to 0xF0000000, a length of at most 1936 (a multiple of 4), an image that fits in the sector with its last part, and a correct CRC. The CRC is calculated over the header bytes that are used, not over a second read of them. If only the CRC is wrong, read the image again, three times in total. An image with a correct last part is **checked**: a cut cannot have stopped it.
3. **State of a sector:** *blank* (a correct mark, then only 0xFF), *clean* (a correct mark, slots with three correct parts from offset 32 without a gap, then only 0xFF), or *damaged* (all else). A sector without a mark is damaged, also if it reads as only 0xFF. A sector that seems damaged is scanned again, three times in total; the images of all scans count. The **end** of a clean sector is the offset after its last slot.
   **Erase** of a sector, in this order: if the mark is correct, write zeros over its 28 bytes 0xFF, and ignore an error; erase; read back, all must be 0xFF; write the mark; read it back. If one of the last four fails, the sector is *stuck*. So it is very improbable that an erase that a cut stopped looks complete.
4. **Unreadable sector:** a read error is tried again, three reads in total. If one sector stays unreadable, a wipe can be hidden in it. So the start stops: nothing is erased or written, the settings are the defaults, and the store is **locked** until the next start. A read error that goes away therefore loses nothing.
5. **Number:** each new image has the highest used number plus 1, also after a failed attempt. At the start, the highest used number is the highest one of: all good images of any format; and, in a damaged sector, each header that fulfils rule 2 apart from the CRC and has a number at most 4096 above the highest good one. If a sector is damaged, the start adds 16. This is necessary only for a damaged sector that cannot be erased. At 0xF0000000 there is no room and no place.
6. **Wipe line:** the highest number of a good image with the flag `WIPE`, in any format, or 0. An image below the line is never loaded and never kept.
7. **Load:** the good image of format 1 without the flag with the highest number, if it is above the wipe line. Read its payload and calculate the CRC over the bytes that were read, three times in total if it is wrong. If it stays wrong, take the next lower number. If no candidate reads correctly, or after four wrong ones, lock the store as in rule 4. If there is no candidate, the settings are empty, and each user of a setting takes its default.
8. **Sector in use:** the sector of the last slot that is written or loaded, if it is clean.
9. **Place of a slot:** the end of the sector in use, if the slot fits there. If not, the next blank sector in the order 0 to 7, 0, which then is the sector in use. The search starts after the sector of the last slot, or at sector 0 if there is none. A save never takes the last blank sector; a wipe can.
10. **Room:** there is room if one more slot of the largest size has a place by rule 9. Without room, changes are refused until the next start, so no accepted change gets lost.
11. **Order of a write:** the first part; the image; read back and compare both; the last part; read it back and compare. A difference or an error is a failed attempt. Then there is no sector in use: the next attempt goes to a blank sector.
12. **Copy at start.** A start never erases on the word of an image that a cut can have stopped. So it first writes a new slot with the same settings (or the same flag) and a new number, by rule 11, to a blank sector:
    - If no sector is blank, erase first one sector that has neither the source image nor the checked image with the highest number. This is the checked one of format 1, or with the flag in any format. If the erase fails, take the next such sector. Take the sector with the newest settings of a newer format as the last one.
    - If the attempt fails, use the next blank sector. Do not erase or use the failed one before the next start. It has only the new copy.
    - If there is no place, the copy is not possible.
13. **Start with settings:** if the sector of the loaded image is damaged, or if rule 7 used a lower number, make a copy (rule 12). If the copy is not possible, use the settings, erase nothing more and have no room. Then erase each sector that is not blank, except: the sector in use; the clean sector with the newest settings of format 1 outside that sector; and the sector with the newest settings of a newer format, also if it is damaged. The last two only if they are above the wipe line. A stuck sector is logged and not used in this run; the other sectors are cleaned.
14. **Records.** Unknown records stay in the payload. So an older firmware after a rollback (SYS-029) does not delete settings of the newer one. In a damaged list of records with a correct CRC, keep the records before the first bad one and log it. A value with the text `LMN1` at a multiple of 4 bytes is refused with `-EINVAL`: after a cut, it could look like the start of an image. The data of a record starts at a multiple of 4, so the place of the record has no effect. A newer firmware must keep this rule for format 1.
15. **Wipe:** write a slot with an empty payload and the flag `WIPE`. After rule 11 is complete, the wipe is **in force**: all changes are refused until the next start. The caller starts the device again.
16. **Start after a wipe:** no settings are above the wipe line, and the line is not 0. If the image with the flag is not the first one of its sector, or its sector is damaged, make a copy (rule 12). Then erase all other sectors that are not blank. Now the wipe is complete, the settings are empty, and the sector of the flag is the sector in use. Later saves have no flag.
    If a sector has settings of a newer format above the line, that firmware completed the wipe. Then make no copy, keep that sector and erase the others, the sector of the flag as the last one and only if no other one is stuck.
17. **A wipe that cannot be completed:** if the copy is not possible, stop. If a sector is stuck, erase the other ones and then stop. This applies to both parts of rule 16. The highest number still has the flag, so each next start tries again. Until then the settings are the defaults, changes are refused, and the service reports it. This is the decision of the owner of 2026-12-24: do not store new settings while old ones can still be in the flash.
18. **No settings and no wipe:** erase each sector that is not blank, except the sector with the newest settings of a newer format.

**Why the three parts:** the first part has always the same bytes. A cut can leave it as 0xFF. Then the next slot writes the same bytes over it, and no bit of the old write stays. If the first part is complete, the sector does not look clean, whatever the image reads. The last part says that the image was correct before a cut could stop anything. If the last part itself was cut, the image is good, and the only effect is one more copy.

**What a cut can do:** the first complete start after a cut decides if a stopped save is there or not. After that start it does not change any more. The settings are always one complete state.

### 4.3 Service

`cfg_service` has the settings in RAM (`now`, with a counter that goes up at each change), a copy for the save (`work`) and one mutex. The mutex protects `now`, the counter, the stored value `room` and the state. It is held only for work in RAM, never during a flash operation. `cfg_service_step` runs one time in each pass of the main loop.

**Begin** of a save is one step under the mutex: copy `now` to `work`, note the counter, call `cfg_store_begin` (RAM only), and store the new `room`. So no change can come between the copy and the reserved place. **Begin** of a wipe is the same with an empty payload.

| State | Event in a step | Action | Next |
|---|---|---|---|
| `IDLE` | A wipe is wanted | Begin of a wipe | `WRITE`; `-ENOSPC`: `FAILED` |
| `IDLE` | A change is open, and [200] ms passed since the last change or [2] s since the first open change. `now` is equal to `work`, and `work` counts as saved | The change is saved without a write | `IDLE` |
| `IDLE` | The same times, and `now` is different from `work`, or `work` does not count as saved | Begin of a save | `WRITE`; `-ENOSPC`: `FAILED` |
| `WRITE`, `CHECK`, `CLOSE`, `RETRY`, `FAILED` | A wipe is wanted and `work` is not a wipe | In `WRITE`, `CHECK` and `CLOSE`: `cfg_store_failed`. Attempts = 0. **This row goes before all others** | `IDLE` |
| `WRITE` | - | First pass: the first part (32 bytes). Then the next 64 bytes of the image, at the end 32 or 64 | `WRITE`; after the image `CHECK` |
| `CHECK` | The next 256 bytes of the first part and the image are equal | - | `CHECK`; at the end `CLOSE` |
| `CLOSE` | - | Write the last part (32 bytes), read it back and compare. If it is equal: attempts = 0; `work` counts as saved | `IDLE`, or `WIPED` for a wipe |
| `WRITE`, `CHECK`, `CLOSE` | Error or difference | `cfg_store_failed`; store the new `room`; count the attempt; `work` does not count as saved | `RETRY`. After three attempts of a save: `FAILED` |
| `RETRY` | [1] s passed | - | `IDLE` (the times of a change count as passed) |
| `FAILED`, `work` is not a wipe | A change after the failure | Attempts = 0 | `IDLE` |
| `FAILED`, `work` is a wipe | - | Nothing until the next start | `FAILED` |
| `WIPED`, `LOCKED`, `UNCLEAN` | - | Nothing until the next start | the same |

- **A change is open** if the counter of `now` is different from the counter of the last successful save. After the start no change is open, also if there were no settings. A failed attempt keeps the change open.
- `LOCKED` comes from rules 4 and 7, or if the flash cannot be opened. `UNCLEAN` comes from rule 17. Both come only from the start.
- A wipe has no limit of three attempts. Each attempt takes a blank sector, so it ends after at most 9.
- A change during `WRITE`, `CHECK` or `CLOSE` changes only `now` and the counter. The next `IDLE` saves it.
- `cfg_service_set` checks in this order: a wipe is wanted, or `WIPED`: `-ESHUTDOWN`. `LOCKED` or `UNCLEAN`: `-EROFS`. The new value is equal to the value in `now`: 0; in the state `FAILED` the counter also goes up, so that the device tries to save again. No `room`: `-EAGAIN`. The payload is too large: `-ENOSPC`. A value of rule 14: `-EINVAL`. It uses the stored `room` in all states, also directly after the start.
- The time of a change is the time of the first step that sees the new counter.
- Before `cfg_service_init`, a step does nothing.
- `cfg_service_init` loads the payload into `work + CFG_HEAD` and copies it to `now`. `work` counts as saved only if the result is 0 and rule 14 removed nothing.
- `cfg_service_wipe` clears `now` at once and returns 0. In `LOCKED` and `UNCLEAN` it returns `-EROFS` and does nothing.
- `cfg_service_state` gives the first that applies: `CFG_LOCKED`; `CFG_UNCLEAN`; `CFG_WIPED`; `CFG_FAILED` (state `FAILED`, and no wipe or change waits for the next step); `CFG_PENDING` (a wipe is wanted, a change is open, or the state is `WRITE`, `CHECK`, `CLOSE` or `RETRY`); `CFG_FULL` (no `room`); `CFG_SAVED`.
- **For the caller of a wipe:** start the device again only at `CFG_WIPED`. At `CFG_FAILED`, tell the user that the reset is not done. At `CFG_UNCLEAN` after a start, tell the user that old settings can still be in the device, and do not start it again by software.
- The supply is not checked. A write that a power cut stops does not damage the last good image.

**Room without a flash error:** between two starts there is room for at least 10 saves of the largest slot (five sectors with two slots; one sector holds the loaded image, one the second good image, one is free for a wipe), and about 50 saves with 300 bytes of settings (five sectors with ten slots of 384 bytes). After a return from a newer firmware, one more sector is kept: at least 8 and about 40.

**Wear:** a start erases a sector at most one time, and nothing else erases. So a client that changes settings all the time fills the area one time and cannot wear out the flash.

### 4.4 Start

Steps 2 to 4 are the function `app_start` in `app_start.c`, so that a test can run them. `main` calls step 1, `app_start` and the loop.

1. `power_cap_zephyr_init`. The cap is DEFAULT.
2. `flow_thread_init`, then the frame hook, then one `power_cap_zephyr_pass`. It sends a dark frame, so that LEDs that were on before a warm reset go dark.
3. `cfg_service_init`: load, clean, complete a wipe. At most 8 erases, also with errors of the flash: a start erases each sector at most one time. This is [4.8] s with A1. This is less than the watchdog time. The usual case is no erase, or one. The first start of a new device erases all 8 sectors, because they have no mark. A copy (rule 12) adds at most 2016 bytes to write.
4. `flow_thread_start(name)`, then a sleep of [40] ms, so that the flow thread runs one time. Without it, the frame mux sees no sign of life since step 2 and shows a false fault. Then the panel of the simulation and the loop.

The cap cannot rise before the loop runs, because it needs [6] counted reads. So a start with an erase gives the higher cap later than the [850] ms of SW-005 (4). This needs an owner decision (Q1). An edge of the supply during the erase is handled after it; the cap is DEFAULT, so SW-007 counts no event.

**Which flow:** the stored name, if a predefined flow has it. If not, `default-status`. After a reset by the watchdog, the start uses `default-status` and does not change the stored name. So a flow that stops the firmware cannot stop it again and again. A power cut and a normal start use the stored name.

**Who applies a change:** the caller first calls `flow_thread_select`. Only if it returns 0, the caller calls `cfg_service_set`. So an unknown name is never stored. If the light changes but the store refuses the name, the answer of the simulation page is HTTP 200, and the page shows from the state that the choice is not saved. HTTP 400 is only for an unknown name.

### 4.5 Non-functional

- **Testability:** the core has no Zephyr call. A fake flash cuts the power at each byte. `cfg_service` gets its `struct cfg_flash` as a parameter, so its tests use the same fake.
- **Audit:** log lines for load (sector, number, length), save, failure, full, erase and wipe. Never a value.
- **Security:** the store treats flash content as untrusted: all lengths are checked before use, and a test with random bytes covers the scan and the records. An old image stays in the flash until the next start. SW-025 covers the wipe.
- **Resources (estimate):** RAM 4.3 KiB: `now` 1936 bytes, `work` 2016 bytes, a piece of 256 bytes for the check. Flash about 4 KiB.
- **Regulatory:** the plan supports the CRA rows on data protection and on factory reset. It gives no evidence for encryption.

### 4.6 Trial of the rules

The figures are those of revision 6. The suite in the repository repeats the trial with the rules of revision 7.

A draft of the core and its suite ran on the PC on 2026-12-24. They are not in the repository yet. The fake flash has the bits of A5, for one byte or for the full piece, and it also fills the area.

- 972 000 starts with random saves, wipes and cuts: no lost settings, no lost wipe, no old bytes after a wipe, no false lock. After each complete start only one result was permitted. Of these starts, 216 000 were in runs with flash errors and 216 000 in runs with one wrong bit in one read. In the runs with flash errors, a stopped save could also appear later.
- An earlier run found one loss with two faults at the same time (section 7). The fake flash does not make this pair any more.
- 31 changed programs, each with one rule removed: the suite found all of them. The random runs alone did not, so section 6 needs the directed tests.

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
#define CFG_HEAD 44U        /* the payload starts here in a slot */
#define CFG_PAYLOAD_MAX 1936U
#define CFG_SLOT_MAX 2016U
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
	uint8_t sector;                /* sector of the last slot; the search for a blank one starts after it */
	uint16_t end;                  /* next free offset in it; CFG_SECTOR_SIZE: no sector in use */
	uint8_t blank;                 /* one bit for each blank sector */
	uint8_t stuck;                 /* one bit for each stuck sector (rule 3), for the log */
	uint8_t refused;               /* one bit for each sector where a copy failed (rule 12) */
	bool closed;                   /* the start gave -EIO or -ENOTEMPTY: cfg_store_begin gives -EROFS */
};
/* Load, clean, and complete a wipe (rules 1 to 18). payload has CFG_PAYLOAD_MAX bytes.
 * 0: loaded. In all other cases *len is 0. -ENOENT: no settings. -EIO: locked (rules 4 and 7).
 * -ENOTEMPTY: a wipe is not complete (rule 17). */
int cfg_store_start(struct cfg_store *s, const struct cfg_flash *flash, uint8_t *payload,
		    size_t *len);
/* Makes the slot in place: the payload is already at slot + CFG_HEAD. Uses a new number and reserves
 * the place. Gives the offset in the area and the size.
 * wipe: len must be 0. 0, -EINVAL (len), -ENOSPC (rule 9), -EROFS (closed). */
int cfg_store_begin(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len, bool wipe,
		    uint32_t *offset, size_t *size);
void cfg_store_failed(struct cfg_store *s); /* rule 11: the next slot goes to a blank sector */
bool cfg_store_room(const struct cfg_store *s); /* a place for one more largest slot */

/* cfg_records.h */
enum cfg_id { CFG_ID_FLOW = 1 };
/* Length of the data, or -ENOENT, or -EMSGSIZE if it does not fit in cap. */
int cfg_records_get(const uint8_t *p, size_t len, uint16_t id, void *to, size_t cap);
/* Replaces or adds a record. New length of the payload. n = 0 deletes.
 * Without a change: -ENOSPC, -EINVAL (rule 14). */
int cfg_records_set(uint8_t p[CFG_PAYLOAD_MAX], size_t len, uint16_t id, const void *from, size_t n);
/* True: the record has these n bytes, or n = 0 and there is no record. */
bool cfg_records_same(const uint8_t *p, size_t len, uint16_t id, const void *with, size_t n);
/* Length of the part with correct records (rule 14). */
size_t cfg_records_check(const uint8_t *p, size_t len);

/* cfg_service.h */
enum cfg_service_state { CFG_SAVED, CFG_PENDING, CFG_FAILED, CFG_FULL, CFG_WIPED, CFG_LOCKED,
			 CFG_UNCLEAN };
/* Before the loop. Result of cfg_store_start. NULL: the flash cannot be opened, -EIO. */
int cfg_service_init(const struct cfg_flash *flash);
int cfg_service_get(uint16_t id, void *to, size_t cap); /* any thread; as cfg_records_get */
/* Any thread. 0, -EINVAL (rule 14), -ENOSPC (settings too large), -EAGAIN (no room), -ESHUTDOWN (after a wipe), or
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
| TC-371, `cfg_store` | Cut at **each** byte of a save, in a sector with room and at a change of the sector. Cut at 64 points of each erase of a start. The bits of A5 change at each start. A second and a third cut in the next starts | Always the old or the new settings, complete |
| TC-371 | At least 100 000 random cuts (counted) with fixed seeds, payloads of 0 to 1936 bytes, bits as in A5 after a cut write (one byte, or the full piece) and a cut erase; also with the area full. After a wipe, the full area is compared. Two shorter runs: with errors of the flash, and with one wrong bit in one read | The rule "What a cut can do": after a complete start, only one result is possible. Zero losses, zero locks without an error |
| TC-371 | Rule 2: each bit of the header of the image before the last one is wrong; a start | The last settings are there, in a new slot. The damaged sector is blank again |
| TC-371 | Rule 3: the first part or the last part of the newest slot is damaged; two starts | The same settings. The first start makes a copy, the second erases nothing |
| TC-371 | Rule 11: a failed write leaves a wrong but valid length; other settings are saved; a start | The later settings are there |
| TC-371 | Rule 5: a sector that never erases has a cut image. It reads as damaged, also without a readable number, or with a number above the 16; a save; then it reads as good; a start | The last save is there |
| TC-371 | Rule 3: a cut erase leaves a sector that reads as only 0xFF, with and without the old mark | The start erases it again |
| TC-371 | Rule 4: each sector in turn is unreadable in one start; a save and a wipe are refused; a normal start | No erase and no write in the first start. All settings are there after the second |
| TC-371 | Rule 7: the chosen image reads wrongly at each second read | The next lower image, or a locked store if there is none |
| TC-371 | One wrong bit in one read, for each byte of the slots and each of the first five reads | No effect |
| TC-371 | Rule 13: one sector never becomes blank | The others are cleaned; saves work |
| TC-371 | Rule 12: no copy is possible, with the newest image in the first and in a later sector; a normal start | The settings are used, no room. All settings are there after the second start |
| TC-371 | Rule 12: one bit of the copy is not written | The copy goes to the next blank sector |
| TC-371 | Rule 13: the newest image becomes bad after a start | The image before it |
| TC-371 | Rule 5: a write is complete, the check fails one time, other settings are saved | The later settings are there after a start |
| TC-371 | Rule 13: the newest settings of a newer format are in a damaged sector, with and without settings of format 1 | They stay |
| TC-371 | Rule 12: no blank sector, and settings of a newer format in the first sector | They stay |
| TC-371, TC-373 | Each combination of sectors that do not erase, with and without errors of each write | At most 8 erases in a start |
| TC-371 | A flash error at each call; a sector that never erases; all sectors damaged; a newer format; the area full | Rules 4 to 14 and 18 |
| TC-371 | Golden bytes of the mark and of one slot | Equal to a table that is written by hand |
| TC-372, `cfg_service`, `main` on `native_sim` | The flash callbacks of the simulated flash record all calls during start, saves, `FULL` and a wipe | No erase after the first pass of the loop. At most one write of 64 bytes in a pass |
| TC-372 | Frames before, during and after a save | Equal to the frames of a run without a save |
| TC-373, `cfg_store` | Wipe with a cut at each byte, and at 64 points of each erase and each byte of each write of the next start, then one more start | SW-025: no byte of the old settings |
| TC-373 | The wipe image is in the sector of the old settings, and in its own sector; the old settings are also in other sectors, and in a newer format | The same |
| TC-373 | One write or one read of the start after a wipe fails, each in turn | The start completes the wipe: no byte of the old settings |
| TC-373 | One erase fails, or the errors stay; then a start without a fault | First: defaults, changes refused, `-ENOTEMPTY` or `-EIO`. Then: no byte of the old settings |
| TC-373 | Rule 12: the image with the flag is one that a cut stopped before its last part. Old settings are in several sectors, or in all others, with the newest in each sector in turn. A start with a cut at each unit of work; then the image reads as damaged; a start | The newest settings, or none. Never older ones |
| TC-373 | Rule 12: a checked image with the flag, a second one that a cut stopped, and no blank sector. The same steps | Never old settings |
| TC-373 | Rule 16: old settings, a flag, and settings of a newer format above it. A cut at each unit of the start; one more start | The settings of the newer format are there, the old ones are not |
| TC-373 | A sector that never erases after a wipe, 5 starts; also with settings of a newer format above the flag | Defaults and `-ENOTEMPTY` at each start |
| TC-373 | A wipe image with format 2, as after a rollback | As with format 1 |
| TC-373 | The sector of the wipe image is unreadable in one start; then a normal start | First: defaults, locked. Then: no byte of the old settings |
| `cfg_service` | One case for each row of the table in 4.3; a change during `WRITE`; changes each 100 ms for 10 s | As the table. A save at the latest [2] s after the first change |
| `cfg_service` | A wipe directly after a failed save | `CFG_PENDING` and then `CFG_WIPED`, never `CFG_FAILED` |
| `cfg_service` | A save fails one time without a new change; the same value again in `FAILED` | It is saved at the next attempt |
| `cfg_service` | A change between two steps at the last place of the area, in each state | It is refused, or it is saved |
| `cfg_records` | Rule 14: a value with the text `LMN1` at each place | Refused only at a multiple of 4, without a change |
| `cfg_records` | Limits, unknown records, damaged lists; 1 000 000 random payloads with ASan and UBSan | No crash; rule 14 |
| Simulation | Choose a flow, kill the process, start again with the same file; an unknown flow name | The flow is there; HTTP 400 and the old name stays stored |
| `app_start`, with the fake reset cause of `power_cap_zephyr` | A slow erase of 500 ms at the start | The first light is the flow and not a fault |
| `app_start` | A watchdog reset with a stored flow | `default-status`; the stored name does not change |
| QEMU | Start with an empty partition, and with a flash image that has an image of settings (made by a script from the golden bytes) | One start, no reset; the log names the stored flow |
| Mutants | At least 20 for `cfg_store` and `cfg_records`: each part of a slot ignored, a gap permitted, no CRC, a sector without a mark counts as blank, an erase that keeps the mark, no check of an erase, no copy of settings, no copy of a wipe, a copy without a check, rule 12 without the checked image, rule 5 without the headers and without the 16, no lock after a read error, a scan and a load without a second read, no blank sector for a wipe, rule 13 without the second image, rule 16 with the flag first, rule 17 that stops at the first stuck sector. For the others at least 4: a wipe that a save replaces, a failed save that is not repeated, the last part before the check, an erase in the loop | All killed |
| Board, TC-019 | 1000 cuts with a switched supply | **Cannot run without the board.** SYS-019 stays not verified until then |
| Board, TC-372 | Time of an erase and of a write; loop period and interrupt time during a write | **Cannot run without the board** |

Coverage: 100 % statements and branches for `cfg_store` and `cfg_records`; 90 % and 80 % for `cfg_service`, `cfg_flash_zephyr` and `app_start`.

## 7. Risks and open questions

- RISK-017: settings lost by a power cut. RISK-067 (new): a flash operation stops the processor.
- **One bit error in a complete image** of a wipe, after the device reported it and before the next start completes it, brings the old settings back. The time is short, because the caller starts the device at once. Accepted by the author; not asked to the owner.
- **Two faults at the same time** are not covered: a cut leaves a sector erased in part, and later the flash reports an erase of this sector as good but does nothing. All its bits can then read as 1, and no software can see it. A save in this sector can be lost. The same applies to a sector that cannot be erased, together with two cuts: the number of a stopped copy in it can be unreadable, and then occur two times.
- An older image can come back if the newest one loses bits later. The log then shows a lower number. This is accepted; the other choice is no settings at all.
- A device that runs for months can become `FULL`. It then refuses changes, and the page must ask the user to start the device again. No page exists yet, so the plan of the page must do this.
- A sector that is unreadable or cannot be erased after a wipe stops the storage of settings for ever. The light works with the defaults. The owner chose this on 2026-12-24 (rule 17). The flash of the module gives read errors for the full chip, not for one sector, so this case is not probable. That is a judgement.
- **Encryption (C5):** the mark and the first and last part have 32 bytes with a fixed content, so they fit units of 32 bytes. The step that makes a mark invalid writes only 28 bytes now. With encryption, it must write all 32.
- **The owner accepted the recommendations of Q1 to Q3 on 2026-12-24.**
- **Q1:** Is a longer start acceptable after settings changed? At most [4.8] s, probably far less, with dark LEDs. This needs an exception in SW-005 (4): "[850] ms, or [850] ms after the end of the erase of SW-024 at a start". Recommended: yes.
- **Q2:** ADR-0042: own store or Zephyr NVS? Recommended: own store, because NVS erases while the device runs, and that breaks SW-011.
- **Q3:** Is it acceptable that the device needs a new start after at least 10, and usually about 60 (revision 6: 50), saves? Recommended: yes. The other choice is an erase while the ring is dark for up to [0.6] s, with exceptions in SW-005, SW-006 and SW-011.

## 8. Rollout / rollback and traceability

New: ADR-0042, SW-023, SW-024, SW-025, RISK-067, TC-371, TC-372, TC-373. No code starts before the owner approves these and this plan. No device is in use, so there is no old data. If the plan fails, remove `sw/app/src/cfg/`; the device starts with `default-status` as today.
