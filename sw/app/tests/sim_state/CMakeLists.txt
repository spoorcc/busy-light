# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(sim_state_tests)

target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../src)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_LED_COUNT=36 CONFIG_LUMNAL_POLL=1)
target_sources(app PRIVATE src/main.c ../../src/sim/sim_state.c ../../src/sim/sim_jenkins.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
