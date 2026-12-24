# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(flow_presets_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(PRESETS_C ${CMAKE_CURRENT_BINARY_DIR}/flow_presets_data.c)
file(GLOB presets CONFIGURE_DEPENDS ${APP}/src/flow/presets/*.json)
add_custom_command(
  OUTPUT ${PRESETS_C}
  COMMAND ${PYTHON_EXECUTABLE} ${APP}/../../scripts/flow_presets_to_c.py ${APP}/src/flow/presets ${PRESETS_C}
  DEPENDS ${presets} ${APP}/../../scripts/flow_presets_to_c.py)

target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/flow_common)
target_sources(app PRIVATE src/main.c src/golden.c ${PRESETS_C}
  ${APP}/src/flow/flow_desc.c ${APP}/src/flow/flow_hosts.c ${APP}/src/flow/flow_parse.c
  ${APP}/src/flow/flow_validate.c ${APP}/src/flow/flow_nodes_logic.c ${APP}/src/flow/flow_engine.c
  ${APP}/src/flow/flow_fx.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
