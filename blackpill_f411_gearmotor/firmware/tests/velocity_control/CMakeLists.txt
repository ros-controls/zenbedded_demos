cmake_minimum_required(VERSION 3.20.0)

# The zenbedded module does not build on native_sim and is not needed here.
set(ZEPHYR_MODULES $ENV{ZEPHYR_BASE}/../modules/hal/cmsis_6)

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(velocity_control_test)

target_sources(app PRIVATE src/main.cpp ../../src/velocity_control.cpp)
target_include_directories(app PRIVATE ../../src)
