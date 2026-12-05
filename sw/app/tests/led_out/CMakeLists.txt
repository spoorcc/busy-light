# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(led_out_tests)

target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src)
# led_driver_stub.c is the recording stub of led_driver_send; power_cap.c is linked for the chain case.
target_sources(app PRIVATE src/main.c src/led_driver_stub.c ../../src/led_out.c ../../src/power_cap.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
