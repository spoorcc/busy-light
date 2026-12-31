# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
set(DTS_ROOT ${CMAKE_CURRENT_LIST_DIR}/../..)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(update_job_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(FLOW ${APP}/src/flow)
execute_process(COMMAND ${PYTHON_EXECUTABLE} ${APP}/tests/image_sign/files.py ${ZEPHYR_MCUBOOT_MODULE_DIR}
                        ${CMAKE_CURRENT_BINARY_DIR}/files.h
                COMMAND_ERROR_IS_FATAL ANY)
execute_process(COMMAND ${PYTHON_EXECUTABLE} -I ${APP}/../../scripts/update_key_to_c.py
                        ${ZEPHYR_MCUBOOT_MODULE_DIR}/root-ec-p256.pem ${CMAKE_CURRENT_BINARY_DIR}/image_key.c
                COMMAND_ERROR_IS_FATAL ANY)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/led_out/src ${APP}/tests/cfg_common
                                       ${APP}/tests/power_cap_zephyr/src ${CMAKE_CURRENT_BINARY_DIR})
# The main loop, light and current limit of the firmware. The slot, the LED driver and the restart are of the test.
target_sources(app PRIVATE src/main.c ${CMAKE_CURRENT_BINARY_DIR}/image_key.c
  ${APP}/tests/led_out/src/led_driver_stub.c ${APP}/tests/cfg_common/fake_flash.c
  ${APP}/tests/power_cap_zephyr/src/fakes.c ${APP}/tests/cfg_common/fake_restart.c
  ${APP}/src/update/update_job.c ${APP}/src/update/update_rx.c ${APP}/src/update/update_confirm.c ${APP}/src/update/update_record.c
  ${APP}/src/update/image_check.c ${APP}/src/update/image_sign.c
  ${APP}/src/button/button.c ${APP}/src/button/button_zephyr.c ${APP}/src/device_pattern.c
  ${APP}/src/event_log.c ${APP}/src/reset.c ${APP}/src/supervision.c
  ${APP}/src/app_start.c ${APP}/src/app_frame.c ${APP}/src/app_config.c
  ${APP}/src/power_cap.c ${APP}/src/led_out.c ${APP}/src/power_cap_zephyr.c
  ${APP}/src/flow_thread.c ${APP}/src/frame_mux.c ${APP}/src/crc32.c
  ${APP}/src/cfg/cfg_store.c ${APP}/src/cfg/cfg_records.c ${APP}/src/cfg/cfg_service.c
  ${FLOW}/flow_desc.c ${FLOW}/flow_hosts.c ${FLOW}/flow_parse.c ${FLOW}/flow_validate.c
  ${FLOW}/flow_nodes_logic.c ${FLOW}/flow_engine.c ${FLOW}/flow_fx.c ${FLOW}/flow_safety.c)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_UPDATE=1) # without the network that it needs
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wno-unused-const-variable)
