cmake_minimum_required(VERSION 3.16)
project(zenbedded_example_1)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()

find_package(ament_cmake REQUIRED)
find_package(controller_interface REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(control_msgs REQUIRED)

add_library(zenbedded_example_1 SHARED src/example_1_tier2.cpp)
target_include_directories(zenbedded_example_1 PRIVATE include)
target_link_libraries(zenbedded_example_1
  PUBLIC
  controller_interface::controller_interface
  pluginlib::pluginlib
  rclcpp::rclcpp
  rclcpp_lifecycle::rclcpp_lifecycle
)
pluginlib_export_plugin_description_file(controller_interface example_1_controller.xml)

add_executable(example_1_tier1 src/example_1_tier1.cpp)
target_include_directories(example_1_tier1 PRIVATE include)
target_link_libraries(example_1_tier1
  PRIVATE
  rclcpp::rclcpp
  ${control_msgs_TARGETS}
)

install(DIRECTORY include/ DESTINATION include)
install(TARGETS zenbedded_example_1
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
)
install(TARGETS example_1_tier1
  RUNTIME DESTINATION lib/${PROJECT_NAME}
)
install(FILES example_1_controller.xml DESTINATION share/${PROJECT_NAME})
install(DIRECTORY urdf config launch DESTINATION share/${PROJECT_NAME})

ament_package()
