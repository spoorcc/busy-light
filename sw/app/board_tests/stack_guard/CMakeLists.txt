# SPDX-License-Identifier: Apache-2.0
# TC-399 on a board: see ../README.md. It has the options and the code of the device.
cmake_minimum_required(VERSION 3.20.0)
set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
if(BOARD MATCHES "esp32c6")
  set(EXTRA_CONF_FILE ${APP}/boards/esp32c6_devkitc_esp32c6_hpcore.conf)
else()
  set(EXTRA_CONF_FILE ${APP}/boards/esp32c3_devkitm.conf)
endif()
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(stack_guard_board_test)

target_sources(app PRIVATE src/main.c ${APP}/src/stack_guard.c)
target_include_directories(app PRIVATE ${ZEPHYR_BASE}/kernel/include ${ZEPHYR_BASE}/arch/riscv/include)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
