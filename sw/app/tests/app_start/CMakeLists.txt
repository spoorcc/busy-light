# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
set(DTS_ROOT ${CMAKE_CURRENT_LIST_DIR}/../..)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(app_start_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(FLOW ${APP}/src/flow)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/led_out/src ${APP}/tests/cfg_common
                                       ${APP}/tests/power_cap_zephyr/src)
# The modules of the firmware with a fake flash, a recording LED driver and the fakes of
# power_cap_hw.c.
target_sources(app PRIVATE src/main.c
  ${APP}/tests/led_out/src/led_driver_stub.c ${APP}/tests/cfg_common/fake_flash.c
  ${APP}/tests/power_cap_zephyr/src/fakes.c ${APP}/tests/cfg_common/fake_restart.c
  ${APP}/src/button/button.c ${APP}/src/button/button_zephyr.c ${APP}/src/device_pattern.c
  ${APP}/src/event_log.c ${APP}/src/reset.c ${APP}/src/supervision.c
  ${APP}/src/app_start.c ${APP}/src/app_frame.c ${APP}/src/app_config.c
  ${APP}/src/power_cap.c ${APP}/src/led_out.c ${APP}/src/power_cap_zephyr.c
  ${APP}/src/flow_thread.c ${APP}/src/frame_mux.c ${APP}/src/crc32.c
  ${APP}/src/cfg/cfg_store.c ${APP}/src/cfg/cfg_records.c ${APP}/src/cfg/cfg_service.c
  ${FLOW}/flow_desc.c ${FLOW}/flow_hosts.c ${FLOW}/flow_parse.c ${FLOW}/flow_validate.c
  ${FLOW}/flow_nodes_logic.c ${FLOW}/flow_engine.c ${FLOW}/flow_fx.c ${FLOW}/flow_safety.c)
if(CONFIG_LUMNAL_PUSH)
  target_sources(app PRIVATE ${APP}/src/net/identity.c)
endif()
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
