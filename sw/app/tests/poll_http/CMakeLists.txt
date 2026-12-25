# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(poll_http_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/poll/poll_http.c ${APP}/src/poll/connection.c
                           ${APP}/src/poll/jenkins_body.c ${APP}/src/flow/flow_hosts.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
