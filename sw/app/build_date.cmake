# SPDX-License-Identifier: Apache-2.0
# LUMNAL_BUILD_TIME: seconds since 1970. The firmware refuses a time before it (SYS-031, plan 38
# section 4.4). It is the date of the last commit, so that a build can be repeated.
if(DEFINED ENV{SOURCE_DATE_EPOCH})
  set(LUMNAL_BUILD_TIME $ENV{SOURCE_DATE_EPOCH})
else()
  execute_process(COMMAND git log -1 --format=%ct
    WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
    OUTPUT_VARIABLE LUMNAL_BUILD_TIME OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
endif()
if(NOT LUMNAL_BUILD_TIME MATCHES "^[1-9][0-9]+$")
  message(FATAL_ERROR "No build date: build in a git checkout, or set SOURCE_DATE_EPOCH")
endif()
