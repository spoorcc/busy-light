# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(cfg_records_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/crc32.c ${APP}/src/cfg/cfg_records.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
# The loops of the test itself; the code under test keeps the level of the coverage build.
set_source_files_properties(src/main.c PROPERTIES COMPILE_OPTIONS -O2)
