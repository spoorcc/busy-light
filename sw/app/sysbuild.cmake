# SPDX-License-Identifier: Apache-2.0
# The watchdog of the bootloader (bootloader/watchdog.c). Only MCUboot gets this module.
list(APPEND mcuboot_EXTRA_ZEPHYR_MODULES ${CMAKE_CURRENT_LIST_DIR}/bootloader)
list(REMOVE_DUPLICATES mcuboot_EXTRA_ZEPHYR_MODULES)
set(mcuboot_EXTRA_ZEPHYR_MODULES "${mcuboot_EXTRA_ZEPHYR_MODULES}" CACHE STRING "Modules of MCUboot" FORCE)
