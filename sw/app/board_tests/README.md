# Tests on a development board

These tests need an ESP32-C3 board on USB. CI does not run them. Read the console at 115 200 baud.
Do not write an image with secure boot, flash encryption or another eFuse option.

## Stack guard (TC-399, SW-037)

1. Build and write the test. It keeps the settings of a Lumnal image:

   ```sh
   west build -p always -b esp32c3_devkitm -d build-stack-guard sw/app/board_tests/stack_guard
   west flash -d build-stack-guard
   ```

2. Read the console. The board restarts after each case. The last line must be `stack guard test: 6 of 6 cases good`.
3. Build the image of `measure.conf` ([procedure](../../../docs/verification/wifi-board-procedure.md)) with
   `-DZEPHYR_EXTRA_MODULES=$PWD/sw/app/board_tests/overflow`, and write it.
4. Wait for `overflow now`, after 25 s. The next lines must be a stack overflow and, in 10 s, a new start.
5. Do steps 3 and 4 again with `-DCONFIG_LUMNAL_TEST_HANG=y` also (TC-110). Wait for `hang now`. The start must come in 10 s.
6. Write the image without the overflow again.

## Update with a bad firmware (TC-029, TC-104, SYS-029)

1. Build an image with one fault of `update_faults/Kconfig`, for example `PORT`. Use the options of `measure.conf`, as in the
   [procedure](../../../docs/verification/wifi-board-procedure.md), and add:

   ```sh
   "-Dapp_EXTRA_ZEPHYR_MODULES=$PWD/sw/app/board_tests/update_faults" -Dapp_CONFIG_LUMNAL_FAULT_PORT=y
   ```

2. Install it with `scripts/board_update.py --expect back --change`. The script changes the settings, waits for the old
   firmware and compares them.
3. `LUMNAL_FAULT_PADDING` makes the file larger: 1 376 256 bytes is the limit for the signed file.

An image that hangs later than 20 s after its start needs `LUMNAL_FAULT_NOT_HEALTHY` also. Without it, the image
confirms itself first, and only USB brings the board back.
