# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(poll_clock_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/poll/poll_clock.c ${APP}/src/flow/flow_hosts.c)
target_compile_definitions(app PRIVATE LUMNAL_BUILD_TIME=1800000000)
# The time server and the clock of the test.
foreach(call sntp_init sntp_query sntp_close z_impl_sys_clock_settime)
  zephyr_link_libraries(-Wl,--wrap=${call})
endforeach()
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
