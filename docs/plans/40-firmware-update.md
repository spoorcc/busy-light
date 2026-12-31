# 40 -- Firmware update over the network (design doc)

- **Status:** Draft
- **Date:** 2026-12-31  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-029 (Approved, D129); touches SW-010, SW-024, SW-035, SW-036, SYS-018, SYS-026
- **EGM review record:** none yet
- **Decision records:** ADR-0007 (Accepted, stage 1), ADR-0052 (Proposed)
- **Owner decisions:** D129 to D133

## 1. Problem definition

A new firmware needs a USB cable today. This plan lets a user install a firmware file on the web page. A file that is damaged or has no valid signature is refused. A new version that does not work is replaced by the previous one.

**Out of scope:** eFuses, secure boot and flash encryption (stages 2 and 3 of ADR-0007); a download by Lumnal itself; a new bootloader over the network and a post-quantum signature (ADR-0052); a private release key and a release build; the Wi-Fi setup network as a way to update.

## 2. Constraints and assumptions

- C1: Never an eFuse. The check of section 6.4 runs before each flash of a board.
- C2: Static RAM: at most 364 000 bytes (`scripts/check_wifi_image.py`). The signed image: at most 1 376 256 bytes, 75 % of a slot.
- C3: The processor stops while the flash erases. So SW-024 needs an amendment (section 8).
- C4: The server handles one request at a time, a body has at most 4096 bytes, and a connection ends after 3 s. These limits stay.
- C5: The key is the default one of MCUboot, and everyone has its private part (D132). **The signature then finds only errors, not attacks. The login, the password and the network are the only protection.** The page and the manual say "test version".
- F1 (measured, `docs/verification/reports/update-swap-trial.md`): a swap takes 11 s with "offset" and 16 s with "move". The bootloader needs 42 560 of 65 536 bytes. The firmware needs 7 744 bytes less static RAM with the bootloader.
- A1 (**not verified**): one erase and one write of 4096 bytes take about 23 ms. This comes from F1: 237 blocks, two of each.
- A2 (**not verified**): an upload takes less than 2 minutes. The estimate is 100 ms for each of 237 pieces, and a new handshake every 3 s.
- A3 (**not verified**): a firmware that hangs before it starts its watchdog is restarted by a watchdog of the bootloader. If not, SYS-029 fails for that case. Step 1 finds out.
- A4 (**not verified**): the lowest free heap during an upload stays above 25 % (SYS-026). It was about 22 % at worst with a phone on the setup network, without an upload.

## 3. Alternatives considered

| Choice | Selected | Refused |
|---|---|---|
| Swap method | "Offset": 11 s, no extra area | "Move": 16 s. "Overwrite": no way back, fails SYS-029 |
| Upload | Pieces of 4096 bytes, one request each. No new buffer, and pushes get their turn between pieces | One long request: blocks the server, and needs new limits |
| Light | Steady dim picture (D130) | Dark ring; erase in advance at start |
| Signature check | In the firmware before the restart, and again in the bootloader | Only in the bootloader: the user sees no reason |
| Do nothing | | Fails NEED-017 |

## 4. Technical plan

### 4.1 Flash
| Area | Address | Size |
|---|---|---|
| Bootloader | 0x000000 | 64 KB |
| System (not used) | 0x010000 | 64 KB |
| Slot 0, the firmware that runs | 0x020000 | 1792 KB |
| Slot 1, the new or previous firmware | 0x1e0000 | 1792 KB |
| Reserved for a second bootloader (ADR-0052) | 0x3a0000 | 64 KB |
| Settings, identity, connection, flows | 0x3b0000 | as now |

The settings stay where they are. A board with today's firmware needs USB one time, without an erase. "Offset" starts the new image one block (4096 bytes) after the start of slot 1. `flash_img` of Zephyr does this.

### 4.2 Upload
1. The user selects a file and enters the password. The page reads the size.
2. `POST update/begin` with password and size. Lumnal checks the password with `web_login_again`, so the wait after wrong passwords applies.
3. Lumnal stops asking Jenkins, sets the cap to DEFAULT and shows the picture "update". Only when the main loop reports that this frame is out can the first erase start.
4. `POST update/data?at=N` with 4096 bytes, the last piece can be shorter. N must be the number of bytes received. The answer gives the next N, so the page can repeat a lost piece. The first piece must have the header of MCUboot and a size that fits.
5. `POST update/end`. Lumnal reads slot 1 back, checks the hash and the signature, marks it for a trial start, answers, and restarts.

An upload ends without effect after 60 s without a piece, on `update/cancel`, on an error, and on a restart. Lumnal then removes the picture and asks Jenkins again. A new upload starts at 0. Without the mark, the bootloader ignores slot 1.

A second `begin` during an upload is refused (409), except from the same session: it starts again. `begin` is also refused while the running version has not confirmed itself, because slot 1 then holds the way back.

### 4.3 First start and the way back
- The new version confirms itself after 30 s in which the main loop, the server thread and the Wi-Fi thread all gave signs of life. A connection to Wi-Fi is not needed (ADR-0007).
- Without this, it restarts at 40 s, and the bootloader swaps back. Worst time from the first start: 40 s, the swap of 11 s and a start of 1 s, together 52 s. The limit is 60 s.
- A hang of the main loop: the watchdog restarts after 8 s (SW-010). For a hang before the watchdog, see A3.
- A power cut in the first 30 s also gives the old version back. The page says: "The new version did not start correctly", with the advice to try again.
- **Settings:** a version that is not confirmed must not change the format of stored data. Else the previous version cannot read it. A factory reset is refused until the version is confirmed.

### 4.4 Older versions
A signed older version is allowed (ADR-0007). The page shows both versions and asks again when the new one is older. An older version can fail to read newer settings; the page warns about this.

### 4.5 What the user sees
Page, part "Device": the version, "test version" with the default key, a file field, a password field, progress, and the result after the restart. The page waits up to 90 s for Lumnal to come back. Events: update installed, went back to the previous version, file refused.

## 5. Detailed implementation plan

New files, all in `sw/app/src/update/`:

| File | Content |
|---|---|
| `image_check.{c,h}` | Reads header and trailer records of an image. Pure C, untrusted input |
| `image_sign.{c,h}` | The list of signature checks (ADR-0052). At first ECDSA P-256 with PSA |
| `update_rx.{c,h}` | The state of an upload: order, size, time limit. Pure C, flash through function pointers |
| `update_flash.{c,h}` | Erase, write and read of slot 1; the mark for the trial start |
| `update_confirm.{c,h}` | The 30 s and 40 s rule. Pure C, with the time as a parameter |

```c
struct image_info { uint32_t size; uint8_t major, minor; uint16_t revision; uint32_t build; };
/* first: the first piece. 0, -EINVAL (no image) or -EFBIG. */
int image_check_head(const uint8_t *first, size_t len, uint32_t file_size, struct image_info *to);

struct image_read { int (*read)(void *user, uint32_t at, uint8_t *to, size_t len); void *user; };
/* 0, -EBADMSG (hash), -EACCES (signature) or -EIO. */
int image_sign_check(const struct image_read *from, uint32_t file_size);

enum update_state { UPDATE_NONE, UPDATE_WAIT_LIGHT, UPDATE_RECEIVE, UPDATE_READY };
int update_rx_begin(struct update_rx *u, uint32_t size, int64_t now_ms);
int update_rx_piece(struct update_rx *u, uint32_t at, const uint8_t *data, size_t len, int64_t now_ms);
int update_rx_end(struct update_rx *u);
void update_rx_cancel(struct update_rx *u);
bool update_rx_step(struct update_rx *u, int64_t now_ms); /* true: the time is over */

enum confirm_do { CONFIRM_WAIT, CONFIRM_NOW, CONFIRM_RESTART };
enum confirm_do update_confirm_step(struct update_confirm *c, bool healthy, uint32_t now_ms);
```

Changed files:

| File | Change |
|---|---|
| `sw/app/sysbuild.conf` (new) | MCUboot, "offset", ECDSA P-256, the default key |
| `sw/app/sysbuild/mcuboot.conf` (new) | The options that step 1 finds, such as the watchdog |
| `sw/app/VERSION` (new) | The version of the firmware. It starts with 0.1.0 |
| `sw/app/Kconfig.lumnal`, `wifi_check.conf`, `CMakeLists.txt` | `LUMNAL_UPDATE`, the new files, `IMG_MANAGER` |
| `boards/esp32c3_devkitm.overlay`, `boards/native_sim_native_64.overlay` | The reserved area; slots in the simulation |
| `src/web/web_api.c`, `web/web.html`, `web/web.js` | The four requests and the page |
| `src/device_pattern.{c,h}` | `DP_UPDATE`: every second LED on, white, dim, no movement |
| `src/power_cap*.{c,h}` | A request for DEFAULT, and the report that it is in force |
| `src/poll/poll_thread.{c,h}` | `poll_thread_pause(bool)` |
| `src/supervision.{c,h}`, `src/main.c` | The signs of life for `update_confirm` |
| `src/event_log.h` | `EV_UPDATE = 12`, `EV_UPDATE_BACK = 13`, `EV_UPDATE_REFUSED = 14` |
| `scripts/sim_target.sh`, `scripts/check_wifi_image.py` | Build with the bootloader; check both sizes |
| `scripts/check_update_key.py` (new) | Fails when a release build has a key that MCUboot publishes |
| `docs/site/how-to/update-the-firmware.md` (new), `docs/user/troubleshooting.md` | For the user |

Order of work, each step with its tests, a commit and a push:

1. **Trials, before the rest:** the bootloader watchdog with a firmware that hangs at once (A3), erase time (A1), RAM with the options on. A bad result comes back to the owner.
2. Bootloader build, version, overlays, size checks, CI.
3. `image_check`, `image_sign`, with fuzz tests for the reader of the records.
4. `update_rx`, `update_flash`, light, cap and poll.
5. `update_confirm`, events, the settings rule.
6. Web requests, page, simulation.
7. Board tests, manual, compliance matrix, key-management document, report.

## 6. Test and verification plan

### 6.1 Unit tests on the PC
Each pure C module gets its own suite: every error code, sizes 0, 1, 4095, 4096, 4097 and the maximum, a wrong order, a repeated piece, records that point outside the file. A mutant for each safety check: signature, hash, order, `begin` while not confirmed, erase before the light is ready.

### 6.2 Simulation on the PC
- Upload of a good file; of one with each of 200 random changed bytes; with a signature of another key; without one; too large.
- A power cut at each erase and write of an upload, and at the mark. After each: the old firmware runs and the settings are the same.
- The simulator of MCUboot with "offset": a cut at each flash step of a swap, in both directions. It needs Rust, which this PC does not have. CI runs it.
- A push during an upload is answered. Two sessions. A wrong password.

### 6.3 On the board
- 20 updates in a row over Wi-Fi. Time, lowest free heap, stack use.
- Files that are changed, unsigned or cut.
- A firmware that hangs at once, one that hangs after 10 s, and one that never confirms: each time the old version is back within 60 s.
- 100 resets at random times over the serial line: during upload, swap and first start. **A reset is not a power cut.**
- 100 real power cuts, later, with a power switch (D133). **SYS-029 stays "not verified" until then.**

### 6.4 Safety check before each flash of a board
No eFuse write function in the bootloader or the firmware, searched by address, and no option for secure boot or flash encryption.

## 7. Risks and open questions

| Risk | Answer |
|---|---|
| Foreign firmware, because the key is public. It could also raise the current limit (RISK-057) | Login and password. No unit leaves the owner with this key. `check_update_key.py` blocks a release |
| A bad bootloader | It is written only over USB, and USB repairs it |
| A hang before the watchdog | Step 1, before the rest |
| An erase takes much longer on old flash | The light is steady and at the lowest cap, so a long stop is harmless up to the watchdog limit of 8 s |
| RAM during an upload | Jenkins polling stops, and step 1 measures. The smaller stacks (4 KB) are a separate small change |
| New settings with an old version | Section 4.3 and 4.4 |

Open for the owner: ADR-0052, and the requirement texts of section 8.

## 8. Rollout, rollback and traceability

**Requirement texts to approve with this plan** (they get an ID after approval):

- **Amendment of SW-024:** "During a firmware update the firmware can erase the slot of the new image. Before the first erase, the cap shall be DEFAULT and the ring shall show the steady update picture. Both shall stay until the update ends."
- **Amendment of SYS-018:** put "update in progress" back in the list of patterns.
- **New, upload:** "The firmware shall start an update only after a user with a session entered the web password again. It shall mark a new image for its start only after the hash and all required signatures are correct."
- **New, confirmation:** "A new image shall confirm itself after 30 s in which the main loop, the server thread and the Wi-Fi thread run. If it is not confirmed 40 s after its start, it shall restart the device."
- **New, stored data:** "An image that is not confirmed shall not change the format of stored data and shall refuse a factory reset."
- **New, key:** "The release build shall fail if the update key is a key that MCUboot publishes."

**Rollout:** the first change over USB, settings stay. **Rollback:** today's firmware over USB, also without an erase.
