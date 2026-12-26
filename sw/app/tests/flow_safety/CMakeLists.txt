# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(flow_safety_tests)

set(FLOW ${CMAKE_CURRENT_SOURCE_DIR}/../../src/flow)
target_include_directories(app PRIVATE ${FLOW}/.. ${CMAKE_CURRENT_SOURCE_DIR}/../flow_common)
target_sources(app PRIVATE src/main.c
  ${FLOW}/flow_desc.c ${FLOW}/flow_hosts.c ${FLOW}/flow_parse.c ${FLOW}/flow_validate.c
  ${FLOW}/flow_nodes_logic.c ${FLOW}/flow_engine.c ${FLOW}/flow_fx.c ${FLOW}/flow_safety.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
