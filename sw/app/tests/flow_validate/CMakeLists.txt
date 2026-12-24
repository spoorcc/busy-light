# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(flow_validate_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(CORPUS_H ${CMAKE_CURRENT_BINARY_DIR}/flow_corpus.h)
file(GLOB_RECURSE corpus_files CONFIGURE_DEPENDS ${APP}/tests/flow_corpus/*)
add_custom_command(
  OUTPUT ${CORPUS_H}
  COMMAND ${PYTHON_EXECUTABLE} ${APP}/../../scripts/flow_corpus_to_c.py ${APP}/tests/flow_corpus ${CORPUS_H}
  DEPENDS ${corpus_files} ${APP}/../../scripts/flow_corpus_to_c.py)

target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/flow_common ${CMAKE_CURRENT_BINARY_DIR})
target_sources(app PRIVATE src/main.c ${CORPUS_H} ${APP}/src/flow/flow_desc.c ${APP}/src/flow/flow_hosts.c
  ${APP}/src/flow/flow_parse.c ${APP}/src/flow/flow_validate.c ${APP}/src/flow/flow_export.c
  ${APP}/src/crc32.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
