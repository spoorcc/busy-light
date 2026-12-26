# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(flow_engine_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/flow_common)
target_sources(app PRIVATE src/main.c src/random_graphs.c src/reference.c
  ${APP}/src/flow/flow_desc.c ${APP}/src/flow/flow_hosts.c ${APP}/src/flow/flow_parse.c
  ${APP}/src/flow/flow_validate.c ${APP}/src/flow/flow_nodes_logic.c ${APP}/src/flow/flow_engine.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
