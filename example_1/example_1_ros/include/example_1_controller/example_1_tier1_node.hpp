#ifndef EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER1_NODE_HPP_
#define EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER1_NODE_HPP_

#include <string>

#include "control_msgs/msg/joint_command.hpp"
#include "rclcpp/rclcpp.hpp"

namespace example_1_controller
{

class Example1Tier1Node : public rclcpp::Node
{
public:
  explicit Example1Tier1Node(const rclcpp::NodeOptions & options = rclcpp::NodeOptions());
  ~Example1Tier1Node() override = default;

private:
  void timer_callback();

  std::string topic_name_;
  std::string joint_name_;
  std::string interface_name_;
  double amplitude_;
  double frequency_;
  double offset_;
  double publish_rate_;

  rclcpp::Time start_time_;
  bool start_time_set_{false};

  rclcpp::Publisher<control_msgs::msg::JointCommand>::SharedPtr publisher_;
  rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace example_1_controller

#endif  // EXAMPLE_1_CONTROLLER__EXAMPLE_1_TIER1_NODE_HPP_
