# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(web_api_tests)

set(APP ${CMAKE_CURRENT_SOURCE_DIR}/../..)
target_include_directories(app PRIVATE ${APP}/src ${APP}/tests/cfg_common)
target_compile_definitions(app PRIVATE CONFIG_LUMNAL_LED_COUNT=36 CONFIG_LUMNAL_POLL=1 CONFIG_LUMNAL_UPDATE=1)
target_sources(app PRIVATE src/main.c ${APP}/tests/cfg_common/fake_restart.c ${APP}/src/event_log.c ${APP}/src/net/text_out.c
  ${APP}/src/net/http_request.c ${APP}/src/net/push_http.c ${APP}/src/net/push_body.c ${APP}/src/web/jenkins_api.c
  ${APP}/src/web/update_api.c
  ${APP}/src/web/web_answer.c ${APP}/src/web/web_api.c ${APP}/src/web/web_hash.c ${APP}/src/web/web_json.c
  ${APP}/src/web/web_login.c ${APP}/src/wifi/wifi_record.c)
zephyr_link_libraries(-Wl,--wrap=mbedtls_psa_external_get_random)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
