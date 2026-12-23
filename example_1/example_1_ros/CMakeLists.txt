cmake_minimum_required(VERSION 3.16)
project(zenbedded_example_1)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(control_msgs REQUIRED)
find_package(trajectory_msgs REQUIRED)

add_executable(example_1_tier1_sweep src/example_1_sweep.cpp)
target_compile_definitions(example_1_tier1_sweep PRIVATE EXAMPLE_1_SWEEP_TIER1)
target_link_libraries(example_1_tier1_sweep
  PRIVATE
  rclcpp::rclcpp
  rclcpp_action::rclcpp_action
  ${control_msgs_TARGETS}
  ${trajectory_msgs_TARGETS}
)

add_executable(example_1_tier2_sweep src/example_1_sweep.cpp)
target_compile_definitions(example_1_tier2_sweep PRIVATE EXAMPLE_1_SWEEP_TIER2)
target_link_libraries(example_1_tier2_sweep
  PRIVATE
  rclcpp::rclcpp
  rclcpp_action::rclcpp_action
  ${control_msgs_TARGETS}
  ${trajectory_msgs_TARGETS}
)

install(TARGETS example_1_tier1_sweep example_1_tier2_sweep
  RUNTIME DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY urdf config launch DESTINATION share/${PROJECT_NAME})

ament_package()
