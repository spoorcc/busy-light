# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(jenkins_api_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_LED_COUNT=36 CONFIG_LUMNAL_POLL=1)
target_sources(app PRIVATE src/main.c ${APP}/src/web/jenkins_api.c ${APP}/src/web/web_json.c ${APP}/src/net/text_out.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
