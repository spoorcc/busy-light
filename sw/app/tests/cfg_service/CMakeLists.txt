# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(cfg_service_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/cfg_common)
target_sources(app PRIVATE src/main.c ${APP}/tests/cfg_common/fake_flash.c ${APP}/src/crc32.c
  ${APP}/src/cfg/cfg_store.c ${APP}/src/cfg/cfg_records.c ${APP}/src/cfg/cfg_service.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_POLL=1) # both areas
