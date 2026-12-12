cmake_minimum_required(VERSION 3.20.0)

set(ZENBEDDED_ROOT $ENV{ZEPHYR_BASE}/../modules/lib/zenbedded)
list(APPEND SNIPPET_ROOT ${ZENBEDDED_ROOT}/zenbedded_common)
list(APPEND EXTRA_CONF_FILE ${ZENBEDDED_ROOT}/zenbedded_common/prj_common.conf)
if(NOT DEFINED SNIPPET OR "${SNIPPET}" STREQUAL "")
  set(SNIPPET cdc-ecm CACHE STRING "Transport snippet")
endif()

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(blackpill_f411_gearmotor)

if(CONFIG_ZENBEDDED_TIER_1)
  target_sources(app PRIVATE src/transport_tier1.cpp)
else()
  target_sources(app PRIVATE src/transport_tier2.cpp)
endif()
target_sources(app PRIVATE src/imu.cpp src/range.cpp src/velocity_control.cpp src/main.cpp)
target_compile_definitions(app PRIVATE _GNU_SOURCE _USE_MATH_DEFINES)
