#include "example_1_controller/example_1_tier1_node.hpp"

#include <chrono>
#include <cmath>

namespace example_1_controller
{

Example1Tier1Node::Example1Tier1Node(const rclcpp::NodeOptions & options)
: Node("example_1_tier1", options)
{
  topic_name_ = this->declare_parameter<std::string>("topic_name", "/zenbedded/example_1/cmd");
  joint_name_ = this->declare_parameter<std::string>("joint_name", "servo_joint");
  interface_name_ = this->declare_parameter<std::string>("interface_name", "position");
  amplitude_ = this->declare_parameter<double>("amplitude", 1.57079632679);
  frequency_ = this->declare_parameter<double>("frequency", 0.2);
  offset_ = this->declare_parameter<double>("offset", 1.57079632679);
  publish_rate_ = this->declare_parameter<double>("publish_rate", 50.0);

  publisher_ = this->create_publisher<control_msgs::msg::JointCommand>(topic_name_, 10);

  const auto timer_period = std::chrono::duration<double>(1.0 / publish_rate_);
  timer_ = this->create_wall_timer(
    std::chrono::duration_cast<std::chrono::nanoseconds>(timer_period),
    std::bind(&Example1Tier1Node::timer_callback, this));

  RCLCPP_INFO(
    this->get_logger(),
    "Example1Tier1Node: topic='%s' joint='%s' iface='%s' amp=%.3f freq=%.3f offset=%.3f rate=%.1f",
    topic_name_.c_str(), joint_name_.c_str(), interface_name_.c_str(), amplitude_, frequency_,
    offset_, publish_rate_);
}

void Example1Tier1Node::timer_callback()
{
  auto now = this->now();
  if (!start_time_set_)
  {
    start_time_ = now;
    start_time_set_ = true;
  }

  const double t = (now - start_time_).seconds();
  double value = offset_ + amplitude_ * std::sin(2.0 * M_PI * frequency_ * t);
  if (value < 0.0)
  {
    value = 0.0;
  }
  if (value > M_PI)
  {
    value = M_PI;
  }

  control_msgs::msg::JointCommand msg;
  msg.header.stamp = now;
  msg.header.frame_id = joint_name_;
  msg.joint_names = {joint_name_};
  msg.interface_name = interface_name_;
  msg.values = {value};

  publisher_->publish(msg);
}

}  // namespace example_1_controller

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<example_1_controller::Example1Tier1Node>());
  rclcpp::shutdown();
  return 0;
}
