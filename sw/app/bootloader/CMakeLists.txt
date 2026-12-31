# SPDX-License-Identifier: Apache-2.0
if(CONFIG_MCUBOOT)
  zephyr_library()
  zephyr_library_sources(watchdog.c)
  zephyr_library_compile_options(-Wall -Wextra -Werror)
endif()
