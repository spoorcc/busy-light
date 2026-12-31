# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(poll_thread_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/cfg_common)
# The real plan, connection, certificate check and store. The client, the flows and the flash are
# those of the test.
target_sources(app PRIVATE src/main.c ${APP}/tests/cfg_common/fake_flash.c ${APP}/src/crc32.c
  ${APP}/src/cfg/cfg_store.c ${APP}/src/cfg/cfg_records.c ${APP}/src/cfg/cfg_service.c
  ${APP}/src/flow/flow_hosts.c ${APP}/src/poll/connection.c ${APP}/src/poll/poll_cert.c
  ${APP}/src/poll/poll_plan.c ${APP}/src/poll/poll_thread.c)
# The certificates of the poll_cert suite, made by openssl in each build.
set(certs ${ZEPHYR_BINARY_DIR}/include/generated/certs.h)
set(make_certs ${APP}/tests/poll_cert/make_certs.py)
add_custom_command(OUTPUT ${certs} COMMAND ${PYTHON_EXECUTABLE} -I ${make_certs} ${certs}
  DEPENDS ${make_certs} VERBATIM)
add_custom_target(certs DEPENDS ${certs})
add_dependencies(app certs)
# The test looks at the thread that reads the certificate.
zephyr_ld_options(-Wl,--wrap=poll_cert_check)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_UPDATE=1) # the test says when one runs
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
