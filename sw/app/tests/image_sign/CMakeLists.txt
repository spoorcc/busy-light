# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(image_sign_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
execute_process(COMMAND ${PYTHON_EXECUTABLE} files.py ${ZEPHYR_MCUBOOT_MODULE_DIR} ${CMAKE_CURRENT_BINARY_DIR}/files.h
                WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
                COMMAND_ERROR_IS_FATAL ANY)
# as the build of the firmware does it
execute_process(COMMAND ${PYTHON_EXECUTABLE} -I ${APP}/../../scripts/update_key_to_c.py
                        ${ZEPHYR_MCUBOOT_MODULE_DIR}/root-ec-p256.pem ${CMAKE_CURRENT_BINARY_DIR}/image_key.c
                COMMAND_ERROR_IS_FATAL ANY)
target_include_directories(app PRIVATE ${APP}/src ${CMAKE_CURRENT_BINARY_DIR})
target_sources(app PRIVATE src/main.c ${APP}/src/update/image_check.c ${APP}/src/update/image_sign.c
                           ${CMAKE_CURRENT_BINARY_DIR}/image_key.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wno-unused-const-variable)
