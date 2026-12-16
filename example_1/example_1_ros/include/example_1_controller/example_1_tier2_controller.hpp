#ifndef EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER2_CONTROLLER_HPP_
#define EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER2_CONTROLLER_HPP_

#include <string>

#include "controller_interface/controller_interface.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_lifecycle/state.hpp"

namespace example_1_controller
{

class ServoPositionController : public controller_interface::ControllerInterface
{
public:
  ServoPositionController();

  controller_interface::CallbackReturn on_init() override;

  controller_interface::InterfaceConfiguration command_interface_configuration() const override;
  controller_interface::InterfaceConfiguration state_interface_configuration() const override;

  controller_interface::CallbackReturn on_configure(
    const rclcpp_lifecycle::State & previous_state) override;
  controller_interface::CallbackReturn on_activate(
    const rclcpp_lifecycle::State & previous_state) override;
  controller_interface::CallbackReturn on_deactivate(
    const rclcpp_lifecycle::State & previous_state) override;

  controller_interface::return_type update(
    const rclcpp::Time & time, const rclcpp::Duration & period) override;

protected:
  std::string component_name_;
  std::string cmd_interface_name_;
  double amplitude_;
  double frequency_;
  double offset_;

  rclcpp::Time start_time_;
  bool start_time_set_ = false;
};

}  // namespace example_1_controller

#endif  // EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER2_CONTROLLER_HPP_
