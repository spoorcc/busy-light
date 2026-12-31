# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(update_flash_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
execute_process(COMMAND ${PYTHON_EXECUTABLE} ${APP}/tests/image_sign/files.py ${ZEPHYR_MCUBOOT_MODULE_DIR}
                        ${CMAKE_CURRENT_BINARY_DIR}/files.h
                COMMAND_ERROR_IS_FATAL ANY)
target_include_directories(app PRIVATE ${APP}/src ${CMAKE_CURRENT_BINARY_DIR})
if(CONFIG_BOOTLOADER_MCUBOOT)
  set(flash ${APP}/src/update/update_flash_mcuboot.c)
else()
  set(flash ${APP}/src/update/update_flash_sim.c)
endif()
target_sources(app PRIVATE src/main.c ${flash} ${APP}/src/update/image_check.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wno-unused-const-variable)
if(CONFIG_BOOTLOADER_MCUBOOT)
  # ERASED_VAL_32 of Zephyr shifts 255 by 24 places in an int: UBSan stops there. Only this check, only this file.
  set_source_files_properties(${ZEPHYR_BASE}/subsys/dfu/img_util/flash_img.c DIRECTORY ${ZEPHYR_BASE}
                              PROPERTIES COMPILE_OPTIONS $<$<BOOL:${CONFIG_UBSAN}>:-fno-sanitize=shift-base>)
endif()
