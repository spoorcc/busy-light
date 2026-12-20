# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(status_core_tests)

# Plan 31 step 1: the status core and its adapters are pure C with no OS calls; they are tested on the host only.
target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src)
target_sources(app PRIVATE
  src/main.c
  ../../src/adapters/status_json.c
  ../../src/adapters/status_mapper.c
  ../../src/adapters/status_push.c
  ../../src/adapters/status_source.c
  ../../src/core/status_poll.c
  ../../src/app/status_app.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
