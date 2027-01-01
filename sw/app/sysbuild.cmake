# SPDX-License-Identifier: Apache-2.0
# The watchdog of the bootloader (bootloader/watchdog.c). Only MCUboot gets this module.
list(APPEND mcuboot_EXTRA_ZEPHYR_MODULES ${CMAKE_CURRENT_LIST_DIR}/bootloader)
list(REMOVE_DUPLICATES mcuboot_EXTRA_ZEPHYR_MODULES)
set(mcuboot_EXTRA_ZEPHYR_MODULES "${mcuboot_EXTRA_ZEPHYR_MODULES}" CACHE STRING "Modules of MCUboot" FORCE)

# SYS-029: the bootloader checks the signature at each start. It is also in sysbuild/mcuboot.conf, but
# the board file of the ESP32-C6 kit in Zephyr (common/esp_qemu_sysbuild.cmake) adds the defaults of the
# chip after that file, and they turn the check off. What is set here comes last.
set_config_bool(mcuboot CONFIG_BOOT_VALIDATE_SLOT0 y)
