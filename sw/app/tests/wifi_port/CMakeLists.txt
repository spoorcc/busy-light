# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(wifi_port_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src)
# The real network stack, DHCP server and DHCP client. The driver of the radio and wifi_radio.h are
# those of the test.
target_sources(app PRIVATE src/main.c src/fake_driver.c ${APP}/src/net/setup_net.c
  ${APP}/src/wifi/captive_dns.c ${APP}/src/wifi/wifi_port_zephyr.c
  ${APP}/src/wifi/radio_limit.c)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
