#include "example_1_controller/example_1_tier2_controller.hpp"

#include <cmath>

namespace example_1_controller
{

ServoPositionController::ServoPositionController() : controller_interface::ControllerInterface() {}

controller_interface::CallbackReturn ServoPositionController::on_init()
{
  try
  {
    auto_declare<std::string>("component_name", "servo_joint");
    auto_declare<std::string>("cmd_interface_name", "position");
    auto_declare<double>("amplitude", 1.57079632679);
    auto_declare<double>("frequency", 0.2);
    auto_declare<double>("offset", 1.57079632679);
  }
  catch (const std::exception & e)
  {
    RCLCPP_ERROR(get_node()->get_logger(), "Exception during on_init: %s", e.what());
    return controller_interface::CallbackReturn::ERROR;
  }
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::InterfaceConfiguration
ServoPositionController::command_interface_configuration() const
{
  controller_interface::InterfaceConfiguration config;
  config.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  config.names.push_back(component_name_ + "/" + cmd_interface_name_);
  return config;
}

controller_interface::InterfaceConfiguration
ServoPositionController::state_interface_configuration() const
{
  controller_interface::InterfaceConfiguration config;
  config.type = controller_interface::interface_configuration_type::NONE;
  return config;
}

controller_interface::CallbackReturn ServoPositionController::on_configure(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  component_name_ = get_node()->get_parameter("component_name").as_string();
  cmd_interface_name_ = get_node()->get_parameter("cmd_interface_name").as_string();
  amplitude_ = get_node()->get_parameter("amplitude").as_double();
  frequency_ = get_node()->get_parameter("frequency").as_double();
  offset_ = get_node()->get_parameter("offset").as_double();

  RCLCPP_INFO(
    get_node()->get_logger(),
    "Configured servo command on '%s/%s': amp=%.3f freq=%.3f offset=%.3f",
    component_name_.c_str(), cmd_interface_name_.c_str(), amplitude_, frequency_, offset_);

  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::CallbackReturn ServoPositionController::on_activate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  start_time_set_ = false;
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::CallbackReturn ServoPositionController::on_deactivate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::return_type ServoPositionController::update(
  const rclcpp::Time & time, const rclcpp::Duration & /*period*/)
{
  if (!start_time_set_)
  {
    start_time_ = time;
    start_time_set_ = true;
  }

  const double t = (time - start_time_).seconds();
  double value = offset_ + amplitude_ * std::sin(2.0 * M_PI * frequency_ * t);
  if (value < 0.0)
  {
    value = 0.0;
  }
  if (value > M_PI)
  {
    value = M_PI;
  }

  if (!command_interfaces_[0].set_value(value))
  {
    RCLCPP_ERROR_THROTTLE(
      get_node()->get_logger(), *get_node()->get_clock(), 1000,
      "Failed to set command interface value!");
    return controller_interface::return_type::ERROR;
  }

  return controller_interface::return_type::OK;
}

}  // namespace example_1_controller

#include "pluginlib/class_list_macros.hpp"

PLUGINLIB_EXPORT_CLASS(
  example_1_controller::ServoPositionController, controller_interface::ControllerInterface)
