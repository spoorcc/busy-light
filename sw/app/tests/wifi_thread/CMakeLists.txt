# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(wifi_thread_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/cfg_common)
# The real plan, records and settings. The radio, the flash, the identity, the poll and the flows
# are those of the test.
target_sources(app PRIVATE src/main.c ${APP}/tests/cfg_common/fake_flash.c
  ${APP}/tests/cfg_common/fake_restart.c ${APP}/src/supervision.c ${APP}/src/crc32.c
  ${APP}/src/cfg/cfg_store.c ${APP}/src/cfg/cfg_records.c ${APP}/src/cfg/cfg_service.c
  ${APP}/src/event_log.c ${APP}/src/web/web_hash.c ${APP}/src/wifi/wifi_plan.c ${APP}/src/wifi/wifi_record.c
  ${APP}/src/wifi/wifi_store.c ${APP}/src/wifi/wifi_thread.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
zephyr_link_libraries(-Wl,--wrap=mbedtls_psa_external_get_random)
