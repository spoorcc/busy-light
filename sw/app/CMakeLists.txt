# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(lumnal)

# Plan 13 S2: gate.c is gone; power_cap and led_out are pure C, the glue is Zephyr code.
# led_driver_stub.c is the app's stand-in until the real driver exists (CONFIG_LUMNAL_LED_DRIVER_STUB).
target_sources(app PRIVATE
  src/main.c
  src/app_config.c
  src/app_frame.c
  src/app_start.c
  src/crc32.c
  src/cfg/cfg_store.c
  src/cfg/cfg_records.c
  src/cfg/cfg_service.c
  src/cfg/cfg_flash_zephyr.c
  src/power_cap.c
  src/led_out.c
  src/led_driver_stub.c
  src/power_cap_hw.c
  src/power_cap_zephyr.c
  src/frame_mux.c
  src/device_pattern.c
  src/event_log.c
  src/reset.c
  src/restart_hw.c
  src/supervision.c
  src/button/button.c
  src/button/button_zephyr.c
  src/flow_thread.c
  src/flow/flow_desc.c
  src/flow/flow_hosts.c
  src/flow/flow_parse.c
  src/flow/flow_validate.c
  src/flow/flow_nodes_logic.c
  src/flow/flow_engine.c
  src/flow/flow_fx.c
  src/flow/flow_safety.c)

# The product record in the signed file (SW-040, SW-041). See MCUBOOT_EXTRA_IMGTOOL_ARGS in Kconfig.lumnal.
if(CONFIG_BOOTLOADER_MCUBOOT AND CONFIG_LUMNAL_UPDATE)
  execute_process(COMMAND ${PYTHON_EXECUTABLE} -I ${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/product_record.py
                          ${KCONFIG_BINARY_DIR}/product_record.bin ${CONFIG_LUMNAL_HARDWARE}
                          ${CONFIG_LUMNAL_DATA_FORMAT}
                  COMMAND_ERROR_IS_FATAL ANY)
endif()
if(CONFIG_LUMNAL_UPDATE)
  if(CONFIG_BOOTLOADER_MCUBOOT) # the key of the bootloader
    set(update_key ${CONFIG_MCUBOOT_SIGNATURE_KEY_FILE})
  else()
    set(update_key ${ZEPHYR_MCUBOOT_MODULE_DIR}/root-ec-p256.pem)
  endif()
  set(image_key_c ${CMAKE_CURRENT_BINARY_DIR}/image_key.c)
  set(image_key_py ${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/update_key_to_c.py)
  add_custom_command(
    OUTPUT ${image_key_c}
    COMMAND ${PYTHON_EXECUTABLE} -I ${image_key_py} ${update_key} ${image_key_c}
    DEPENDS ${update_key} ${image_key_py}
    VERBATIM)
  target_sources(app PRIVATE src/update/image_check.c src/update/image_sign.c src/update/update_rx.c
                             src/update/update_confirm.c src/update/update_record.c src/update/update_job.c
                             src/web/update_api.c ${image_key_c})
  if(CONFIG_BOOTLOADER_MCUBOOT)
    target_sources(app PRIVATE src/update/update_flash_mcuboot.c)
  else()
    target_sources(app PRIVATE src/update/update_flash_sim.c)
  endif()
endif()
if(CONFIG_LUMNAL_RELEASE) # SW-044
  if(NOT CONFIG_BOOTLOADER_MCUBOOT)
    message(FATAL_ERROR "LUMNAL_RELEASE needs the bootloader (west build --sysbuild)")
  endif()
  execute_process(COMMAND ${PYTHON_EXECUTABLE} -I ${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/check_update_key.py
                          ${CONFIG_MCUBOOT_SIGNATURE_KEY_FILE} ${ZEPHYR_MCUBOOT_MODULE_DIR}
                  COMMAND_ERROR_IS_FATAL ANY)
endif()

# SW-037: the names of the kernel are in its own folders.
if(CONFIG_LUMNAL_STACK_GUARD)
  target_sources(app PRIVATE src/stack_guard.c)
  target_include_directories(app PRIVATE ${ZEPHYR_BASE}/kernel/include ${ZEPHYR_BASE}/arch/riscv/include)
endif()

# The push receiver (plan 36).
if(CONFIG_LUMNAL_PUSH)
  target_sources(app PRIVATE src/net/http_request.c src/net/push_body.c src/net/push_http.c
                             src/net/setup_net.c src/net/text_out.c src/wifi/captive_dns.c
                             src/net/identity.c src/net/net_limit.c src/net/net_server.c
                             src/net/tls/tls_lock.c src/net/tls/tls_policy.c)
  # SW-038: see src/net/tls/tls_policy.h
  target_include_directories(app SYSTEM PRIVATE ${ZEPHYR_MBEDTLS_MODULE_DIR}/library
                             ${ZEPHYR_TF_PSA_CRYPTO_MODULE_DIR}/core
                             ${ZEPHYR_TF_PSA_CRYPTO_MODULE_DIR}/drivers/builtin/src
                             ${ZEPHYR_TF_PSA_CRYPTO_MODULE_DIR}/extras
                             ${ZEPHYR_TF_PSA_CRYPTO_MODULE_DIR}/utilities)
  zephyr_link_libraries(-Wl,--wrap=mbedtls_ssl_derive_keys)
  zephyr_include_directories(src/net/tls) # the TLS library includes its files
  # see src/net/net_limit.h
  zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_recvfrom -Wl,--wrap=z_impl_zvfs_poll)
endif()

if(CONFIG_LUMNAL_MEASURE)
  target_sources(app PRIVATE src/measure.c)
  target_include_directories(app PRIVATE ${ZEPHYR_BASE}/subsys/net/l2/ethernet) # arp.h
endif()
target_sources_ifdef(CONFIG_LUMNAL_DEVKIT_LED app PRIVATE src/led_driver_devkit.c
                                                          src/led_driver_devkit_ws2812.c)

# The poll of Jenkins (plan 38).
if(CONFIG_LUMNAL_POLL)
  include(${CMAKE_CURRENT_SOURCE_DIR}/build_date.cmake)
  target_sources(app PRIVATE src/poll/connection.c src/poll/jenkins_body.c src/poll/poll_cert.c
                             src/poll/poll_client.c src/poll/poll_clock.c src/poll/poll_http.c
                             src/poll/poll_lookup.c src/poll/poll_plan.c
                             src/poll/poll_thread.c)
  target_compile_definitions(app PRIVATE LUMNAL_BUILD_TIME=${LUMNAL_BUILD_TIME})
  zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_connect) # see src/net/net_limit.h
endif()

# Wi-Fi and the setup (plan 39).
if(CONFIG_LUMNAL_WIFI)
  target_sources(app PRIVATE src/web/jenkins_api.c src/web/web_answer.c
                             src/web/web_api.c src/web/web_hash.c src/web/web_json.c
                             src/web/web_login.c src/web/web_setup.c
                             src/wifi/wifi_plan.c src/wifi/wifi_record.c src/wifi/wifi_store.c
                             src/wifi/wifi_thread.c)
  if(NOT CONFIG_ARCH_POSIX) # the simulation has src/wifi/wifi_port_sim.c
    target_sources(app PRIVATE src/wifi/radio_limit.c src/wifi/wifi_port_zephyr.c src/wifi/wifi_radio_esp.c)
  endif()
  # The pages: one compressed file each, with its security policy.
  set(page_py ${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/web_page.py)
  set(tokens ${CMAKE_CURRENT_SOURCE_DIR}/../../docs/site/_static/tokens.css)
  set(pages_c ${CMAKE_CURRENT_BINARY_DIR}/web_pages.c)
  file(GLOB pages CONFIGURE_DEPENDS web/*)
  add_custom_command(
    OUTPUT ${pages_c}
    COMMAND ${PYTHON_EXECUTABLE} -I ${page_py} ${pages_c}
            setup=${CMAKE_CURRENT_SOURCE_DIR}/web/setup.html web=${CMAKE_CURRENT_SOURCE_DIR}/web/web.html
    DEPENDS ${pages} ${page_py} ${tokens}
    VERBATIM)
  target_sources(app PRIVATE ${pages_c})
endif()

# The flows that ship with the firmware (SYS-061).
set(presets_c ${CMAKE_CURRENT_BINARY_DIR}/flow_presets_data.c)
set(presets_py ${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/flow_presets_to_c.py)
file(GLOB presets CONFIGURE_DEPENDS src/flow/presets/*.json)
add_custom_command(
  OUTPUT ${presets_c}
  COMMAND ${PYTHON_EXECUTABLE} ${presets_py} ${CMAKE_CURRENT_SOURCE_DIR}/src/flow/presets ${presets_c}
  DEPENDS ${presets} ${presets_py}
  VERBATIM)
target_sources(app PRIVATE ${presets_c})
target_include_directories(app PRIVATE src)

# Plan 32 (SYS-037): the simulation panel, native_sim only (LUMNAL_SIM_PANEL depends on ARCH_POSIX).
# The LED layout is made from the board file, so a changed board gives a new layout.
if(CONFIG_LUMNAL_SIM_PANEL)
  set(repo ${CMAKE_CURRENT_SOURCE_DIR}/../..)
  set(board_file ${repo}/hw/kicad/board/lumnal.kicad_pcb)
  set(layout ${CMAKE_CURRENT_BINARY_DIR}/led_layout.json)
  set(gen_dir ${ZEPHYR_BINARY_DIR}/include/generated)
  add_custom_command(
    OUTPUT ${layout}
    COMMAND ${PYTHON_EXECUTABLE} -I ${repo}/scripts/sim_led_layout.py ${board_file} ${layout}
            --count ${CONFIG_LUMNAL_LED_COUNT}
    DEPENDS ${board_file} ${repo}/scripts/sim_led_layout.py ${repo}/scripts/docs_circuits.py
    VERBATIM)
  generate_inc_file_for_target(app ${layout} ${gen_dir}/led_layout.json.inc)
  generate_inc_file_for_target(app src/sim/panel.html ${gen_dir}/panel.html.inc)
  zephyr_linker_sources(SECTIONS src/sim/sections-rom.ld)
  target_include_directories(app PRIVATE src)
  target_sources(app PRIVATE src/led_driver_sim.c src/sim/sim_panel.c
                             src/sim/sim_state.c src/sim/sim_wifi.c
                             src/wifi/wifi_port_sim.c)
  # A restart starts the program again; its sockets must not stay open.
  target_sources(native_simulator INTERFACE ${CMAKE_CURRENT_SOURCE_DIR}/src/sim/sim_restart_bottom.c)
endif()
# Warnings are errors for project code (docs/standards/coding-sw.md section 3).
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
