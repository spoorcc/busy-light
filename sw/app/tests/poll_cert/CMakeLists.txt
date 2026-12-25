# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(poll_cert_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
target_sources(app PRIVATE src/main.c ${APP}/src/poll/poll_cert.c)
# The certificates are made by openssl in each build.
set(certs ${ZEPHYR_BINARY_DIR}/include/generated/certs.h)
add_custom_command(OUTPUT ${certs} COMMAND ${PYTHON_EXECUTABLE} -I ${CMAKE_CURRENT_SOURCE_DIR}/make_certs.py ${certs}
  DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/make_certs.py VERBATIM)
add_custom_target(certs DEPENDS ${certs})
add_dependencies(app certs)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
