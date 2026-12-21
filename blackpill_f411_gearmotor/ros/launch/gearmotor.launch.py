# Copyright 2026 ros-controls
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
    PythonExpression,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare("zenbedded_blackpill_gearmotor")
    tier = LaunchConfiguration("tier")
    mock = LaunchConfiguration("mock")
    robot_description = ParameterValue(
        Command(
            [
                FindExecutable(name="xacro"),
                " ",
                PathJoinSubstitution([share, "urdf", "gearmotor.urdf.xacro"]),
                " tier:=",
                tier,
                " mock:=",
                mock,
                " zenoh_endpoint:=",
                LaunchConfiguration("zenoh_endpoint"),
            ]
        ),
        value_type=str,
    )
    controllers = PathJoinSubstitution([share, "config", "controllers.yaml"])
    tier1 = PythonExpression(["'", tier, "' == '1' and '", mock, "' != 'true'"])

    return LaunchDescription(
        [
            DeclareLaunchArgument("tier", default_value="2"),
            DeclareLaunchArgument("mock", default_value="false"),
            DeclareLaunchArgument("zenoh_endpoint", default_value="tcp/127.0.0.1:7447"),
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[{"robot_description": robot_description}],
            ),
            Node(
                package="controller_manager",
                executable="ros2_control_node",
                parameters=[controllers],
                output="screen",
            ),
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=[
                    "joint_state_broadcaster",
                    "diff_drive_controller",
                    "imu_sensor_broadcaster",
                    "range_sensor_broadcaster",
                    "--param-file",
                    controllers,
                ],
                condition=UnlessCondition(tier1),
            ),
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=["joint_state_broadcaster", "diff_drive_controller", "--param-file", controllers],
                condition=IfCondition(tier1),
            ),
        ]
    )
