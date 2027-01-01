# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
# The application binding lumnal,pins lives in sw/app/dts/bindings.
set(DTS_ROOT ${CMAKE_CURRENT_LIST_DIR}/../..)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(power_cap_zephyr_tests)

target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src
                                       ${CMAKE_CURRENT_SOURCE_DIR}/../led_out/src
                                       ${CMAKE_CURRENT_SOURCE_DIR}/../cfg_common)
# fakes.c replaces power_cap_hw.c (link-time seam); led_driver_stub.c is the recording driver stub
# of the led_out suite.
target_sources(app PRIVATE
  src/main.c
  src/fakes.c
  ../cfg_common/fake_restart.c
  ../led_out/src/led_driver_stub.c
  ../../src/app_config.c
  ../../src/power_cap.c
  ../../src/led_out.c
  ../../src/power_cap_zephyr.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
