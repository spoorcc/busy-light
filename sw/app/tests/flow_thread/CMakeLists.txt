# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(flow_thread_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(FLOW ${APP}/src/flow)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/led_out/src)
target_sources(app PRIVATE src/main.c ${APP}/tests/led_out/src/led_driver_stub.c
  ${APP}/src/flow_thread.c ${APP}/src/frame_mux.c ${APP}/src/device_pattern.c ${APP}/src/led_out.c
  ${FLOW}/flow_desc.c ${FLOW}/flow_hosts.c ${FLOW}/flow_parse.c ${FLOW}/flow_validate.c
  ${FLOW}/flow_nodes_logic.c ${FLOW}/flow_engine.c ${FLOW}/flow_fx.c ${FLOW}/flow_safety.c)
# A load takes no time in the simulation: the test makes it slow in flow_validate.
zephyr_link_libraries(-Wl,--wrap=flow_validate)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
