# SPDX-License-Identifier: Apache-2.0
# Plan 40 test B3: a complete image with one fault. Never for a product. See ../README.md.
if(CONFIG_LUMNAL_UPDATE) # the bootloader gets this module also
  zephyr_library()
  zephyr_library_sources(update_faults.c)
  zephyr_include_directories(${CMAKE_CURRENT_LIST_DIR}/../../src)
  if(CONFIG_LUMNAL_FAULT_NOT_HEALTHY)
    zephyr_link_libraries(-Wl,--wrap=supervision_healthy)
  endif()
  if(CONFIG_LUMNAL_FAULT_INIT)
    zephyr_link_libraries(-Wl,--wrap=power_cap_zephyr_init)
  elseif(CONFIG_LUMNAL_FAULT_PORT)
    zephyr_link_libraries(-Wl,--wrap=z_impl_zsock_bind)
  elseif(CONFIG_LUMNAL_FAULT_IDENTITY)
    zephyr_link_libraries(-Wl,--wrap=identity_load)
  endif()
endif()
