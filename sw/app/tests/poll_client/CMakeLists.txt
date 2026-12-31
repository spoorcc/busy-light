# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(poll_client_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/poll/poll_client.c ${APP}/src/poll/poll_cert.c
  ${APP}/src/poll/poll_http.c ${APP}/src/poll/jenkins_body.c ${APP}/src/poll/connection.c
  ${APP}/src/flow/flow_hosts.c)
# The sockets of the test, which can fail and can be slow. Real servers: sw/app/sim_tests.
foreach(call socket close connect setsockopt recvfrom sendto)
  zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_${call})
endforeach()
zephyr_link_libraries(-Wl,--wrap=poll_cert_rsa_bits)
zephyr_link_libraries(-Wl,--wrap=tls_credential_add -Wl,--wrap=tls_credential_delete)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
