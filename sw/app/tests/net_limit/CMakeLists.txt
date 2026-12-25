# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(net_limit_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
# Without the linker option of the firmware: the test calls the wrapper and is the real function.
target_sources(app PRIVATE src/main.c ${APP}/src/net/net_limit.c)
zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_setsockopt)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
