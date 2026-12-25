// Copyright 2026 Open Source Robotics Foundation, Inc.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#include <chrono>
#include <cmath>
#include <functional>
#include <string>

#include "control_msgs/action/follow_joint_trajectory.hpp"
#include "control_msgs/msg/joint_command.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_action/rclcpp_action.hpp"
#include "trajectory_msgs/msg/joint_trajectory_point.hpp"

using FollowJointTrajectory = control_msgs::action::FollowJointTrajectory;
using GoalHandleFollowJointTrajectory = rclcpp_action::ClientGoalHandle<FollowJointTrajectory>;

namespace example_1_controller
{

class Example1Tier1SweepNode : public rclcpp::Node
{
public:
  explicit Example1Tier1SweepNode(const rclcpp::NodeOptions & options = rclcpp::NodeOptions())
  : Node("example_1_tier1_sweep", options)
  {
    topic_name_ = this->declare_parameter<std::string>("topic_name", "/zenbedded/example_1/cmd");
    joint_name_ = this->declare_parameter<std::string>("joint_name", "servo_joint");
    interface_name_ = this->declare_parameter<std::string>("interface_name", "position");
    min_position_ = this->declare_parameter<double>("min_position", 0.0);
    max_position_ = this->declare_parameter<double>("max_position", 3.141592653589793);
    sweep_period_ = this->declare_parameter<double>("sweep_period", 10.0);
    publish_rate_ = this->declare_parameter<double>("publish_rate", 50.0);
    use_sweep_ = this->declare_parameter<bool>("use_sweep", true);

    publisher_ = this->create_publisher<control_msgs::msg::JointCommand>(topic_name_, 10);

    const auto timer_period = std::chrono::duration<double>(1.0 / publish_rate_);
    timer_ = this->create_wall_timer(
      std::chrono::duration_cast<std::chrono::nanoseconds>(timer_period),
      std::bind(&Example1Tier1SweepNode::timer_callback, this));

    RCLCPP_INFO(
      this->get_logger(),
      "Example1Tier1SweepNode: topic='%s' joint='%s' iface='%s' min=%.3f max=%.3f "
      "period=%.1f rate=%.1f sweep=%d",
      topic_name_.c_str(), joint_name_.c_str(), interface_name_.c_str(), min_position_,
      max_position_, sweep_period_, publish_rate_, use_sweep_ ? 1 : 0);
  }

private:
  void timer_callback()
  {
    if (!use_sweep_)
    {
      return;
    }

    auto now = this->now();
    if (!start_time_set_)
    {
      start_time_ = now;
      start_time_set_ = true;
    }

    const double t = (now - start_time_).seconds();
    const double phase = std::fmod(t, sweep_period_) / sweep_period_;
    const double value = phase < 0.5
      ? min_position_ + 2.0 * phase * (max_position_ - min_position_)
      : max_position_ - 2.0 * (phase - 0.5) * (max_position_ - min_position_);

    control_msgs::msg::JointCommand msg;
    msg.header.stamp = now;
    msg.header.frame_id = joint_name_;
    msg.joint_names = {joint_name_};
    msg.interface_name = interface_name_;
    msg.values = {value};

    publisher_->publish(msg);
  }

  std::string topic_name_;
  std::string joint_name_;
  std::string interface_name_;
  double min_position_;
  double max_position_;
  double sweep_period_;
  double publish_rate_;
  bool use_sweep_;

  rclcpp::Time start_time_;
  bool start_time_set_{false};

  rclcpp::Publisher<control_msgs::msg::JointCommand>::SharedPtr publisher_;
  rclcpp::TimerBase::SharedPtr timer_;
};

class Example1Tier2SweepNode : public rclcpp::Node
{
public:
  explicit Example1Tier2SweepNode(const rclcpp::NodeOptions & options = rclcpp::NodeOptions())
  : Node("example_1_tier2_sweep", options)
  {
    action_name_ = this->declare_parameter<std::string>(
      "action_name", "/servo_position_controller/follow_joint_trajectory");
    joint_name_ = this->declare_parameter<std::string>("joint_name", "servo_joint");
    min_position_ = this->declare_parameter<double>("min_position", 0.0);
    max_position_ = this->declare_parameter<double>("max_position", 3.141592653589793);
    sweep_period_ = this->declare_parameter<double>("sweep_period", 10.0);
    next_send_time_ = this->now();

    client_ = rclcpp_action::create_client<FollowJointTrajectory>(this, action_name_);
    timer_ = this->create_wall_timer(
      std::chrono::milliseconds(100),
      std::bind(&Example1Tier2SweepNode::timer_callback, this));

    RCLCPP_INFO(
      this->get_logger(),
      "Example1Tier2SweepNode: action='%s' joint='%s' min=%.3f max=%.3f period=%.1f",
      action_name_.c_str(), joint_name_.c_str(), min_position_, max_position_, sweep_period_);
  }

  ~Example1Tier2SweepNode() override
  {
    if (active_goal_)
    {
      try
      {
        client_->async_cancel_goal(active_goal_);
      }
      catch (const std::exception & e)
      {
        RCLCPP_WARN(this->get_logger(), "Failed to cancel sweep goal: %s", e.what());
      }
    }
  }

private:
  void timer_callback()
  {
    if (goal_pending_ || this->now() < next_send_time_)
    {
      return;
    }

    if (!client_->action_server_is_ready())
    {
      RCLCPP_INFO_THROTTLE(
        this->get_logger(), *this->get_clock(), 5000,
        "Waiting for action server '%s'...", action_name_.c_str());
      return;
    }

    send_goal();
  }

  void send_goal()
  {
    FollowJointTrajectory::Goal goal;
    goal.trajectory.joint_names = {joint_name_};

    trajectory_msgs::msg::JointTrajectoryPoint point;
    point.positions = {send_max_ ? max_position_ : min_position_};
    point.time_from_start = rclcpp::Duration::from_seconds(sweep_period_ / 2.0);
    goal.trajectory.points.push_back(point);

    rclcpp_action::Client<FollowJointTrajectory>::SendGoalOptions options;
    options.goal_response_callback =
      std::bind(&Example1Tier2SweepNode::goal_response_callback, this, std::placeholders::_1);
    options.result_callback =
      std::bind(&Example1Tier2SweepNode::result_callback, this, std::placeholders::_1);

    goal_pending_ = true;
    client_->async_send_goal(goal, options);
  }

  void goal_response_callback(GoalHandleFollowJointTrajectory::SharedPtr goal_handle)
  {
    if (!goal_handle)
    {
      RCLCPP_WARN(this->get_logger(), "Sweep goal rejected; retrying");
      goal_pending_ = false;
      next_send_time_ = this->now() + rclcpp::Duration::from_seconds(1.0);
      return;
    }

    active_goal_ = goal_handle;
    RCLCPP_INFO(
      this->get_logger(), "Sweep goal accepted: %.3f rad",
      send_max_ ? max_position_ : min_position_);
  }

  void result_callback(const GoalHandleFollowJointTrajectory::WrappedResult & result)
  {
    const double target = send_max_ ? max_position_ : min_position_;
    goal_pending_ = false;
    active_goal_.reset();

    if (result.code != rclcpp_action::ResultCode::SUCCEEDED || !result.result ||
      result.result->error_code != FollowJointTrajectory::Result::SUCCESSFUL)
    {
      RCLCPP_WARN(this->get_logger(), "Sweep goal to %.3f rad did not succeed; retrying", target);
      next_send_time_ = this->now() + rclcpp::Duration::from_seconds(1.0);
      return;
    }

    send_max_ = !send_max_;
    next_send_time_ = this->now();
  }

  std::string action_name_;
  std::string joint_name_;
  double min_position_;
  double max_position_;
  double sweep_period_;
  bool send_max_{true};
  bool goal_pending_{false};

  rclcpp::Time next_send_time_;
  rclcpp_action::Client<FollowJointTrajectory>::SharedPtr client_;
  GoalHandleFollowJointTrajectory::SharedPtr active_goal_;
  rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace example_1_controller

#if defined(EXAMPLE_1_SWEEP_TIER1)
using SweepNode = example_1_controller::Example1Tier1SweepNode;
#elif defined(EXAMPLE_1_SWEEP_TIER2)
using SweepNode = example_1_controller::Example1Tier2SweepNode;
#else
#error "Define EXAMPLE_1_SWEEP_TIER1 or EXAMPLE_1_SWEEP_TIER2"
#endif

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<SweepNode>());
  rclcpp::shutdown();
  return 0;
}
