# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(lumnal)

# Plan 13 S2: gate.c is gone; power_cap and led_out are pure C. ADR-0041 (plan 30): the application
# layer app/power_cap_app.c is pure C and reaches the outside only through the role ports in ports/;
# power_cap_zephyr.c and power_cap_hw.c are the Zephyr adapters. src/ is an include root, so that
# "ports/..." and "app/..." resolve in every file.
# led_driver_stub.c is the app's stand-in until the real driver exists (CONFIG_LUMNAL_LED_DRIVER_STUB).
target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_sources(app PRIVATE
  src/main.c
  src/app_config.c
  src/power_cap.c
  src/led_out.c
  src/app/power_cap_app.c
  src/led_driver_stub.c
  src/power_cap_hw.c
  src/power_cap_zephyr.c)
# Warnings are errors for project code (docs/standards/coding-sw.md section 3).
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
