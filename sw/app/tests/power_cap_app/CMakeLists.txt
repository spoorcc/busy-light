# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(power_cap_app_tests)

# ADR-0040: the application layer is tested through a fake platform port; no GPIO, no driver.
target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src
                                       ${CMAKE_CURRENT_SOURCE_DIR}/../led_out/src)
target_sources(app PRIVATE
  src/main.c
  ../led_out/src/led_driver_stub.c
  ../../src/power_cap.c
  ../../src/led_out.c
  ../../src/app/power_cap_app.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
