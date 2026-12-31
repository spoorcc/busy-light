# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(net_server_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/cfg_common)
target_sources(app PRIVATE src/main.c ${APP}/tests/cfg_common/fake_restart.c ${APP}/src/supervision.c
  ${APP}/src/net/net_server.c ${APP}/src/net/push_http.c
  ${APP}/src/net/push_body.c ${APP}/src/net/http_request.c ${APP}/src/net/text_out.c
  ${APP}/src/net/setup_net.c ${APP}/src/wifi/captive_dns.c)
# The sockets of the test, which can fail and can be slow. The real ones run in sw/app/sim_tests.
foreach(call socket close bind listen accept setsockopt fcntl_impl recvfrom sendto)
  zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_${call})
endforeach()
zephyr_link_libraries(-Wl,--wrap=z_impl_zvfs_poll)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_UPDATE=1) # the test has the pass
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
