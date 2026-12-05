# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(power_cap_tests)

target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src)
target_sources(app PRIVATE src/main.c ../../src/power_cap.c)
# Plan 13 S2: project code builds with warnings as errors (docs/standards/coding-sw.md section 3).
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
