# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(busy_light)

# Plan 13 S2: gate.c is gone; power_cap and led_out are pure C, the glue is Zephyr code.
# led_driver_stub.c is the app's stand-in until the real driver exists (CONFIG_BUSY_LIGHT_LED_DRIVER_STUB).
target_sources(app PRIVATE
  src/main.c
  src/app_config.c
  src/power_cap.c
  src/led_out.c
  src/led_driver_stub.c
  src/power_cap_hw.c
  src/power_cap_zephyr.c)
# Warnings are errors for project code (docs/standards/coding-sw.md section 3).
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
