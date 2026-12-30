# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(measure_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/measure.c)
target_include_directories(app PRIVATE ${ZEPHYR_BASE}/subsys/net/l2/ethernet) # arp.h
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
