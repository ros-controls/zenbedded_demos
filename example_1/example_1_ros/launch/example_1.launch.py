from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessStart
from launch.substitutions import Command, LaunchConfiguration, PathSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = PathSubstitution(FindPackageShare("zenbedded_example_1"))
    controllers_yaml = pkg_share / "config" / "controllers.yaml"
    urdf_path = pkg_share / "urdf" / "example_1.urdf"

    is_tier1 = PythonExpression(["'", LaunchConfiguration("tier"), "' == '1'"])
    is_plot = PythonExpression(["'", LaunchConfiguration("use_rqt_plot"), "' == 'true'"])

    robot_description = {
        "robot_description": ParameterValue(
            Command(["xacro", " ", urdf_path]),
            value_type=str,
        )
    }

    control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=[robot_description, controllers_yaml],
        output="screen",
        condition=UnlessCondition(is_tier1),
    )
    spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "servo_position_controller",
            "joint_state_broadcaster",
            "--param-file",
            controllers_yaml,
        ],
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "tier",
                default_value="1",
                choices=["1", "2"],
                description="Demo tier: '1' for ROS 2 CDR topics, '2' for ros2_control hardware interface",
            ),
            DeclareLaunchArgument(
                "use_rqt_plot",
                default_value="true",
                description="Launch rqt_plot for real-time visualization",
            ),
            DeclareLaunchArgument(
                "introspection_topic",
                default_value="/controller_manager/introspection_data/values",
                description="Base introspection topic used for Tier 2 rqt_plot",
            ),
            Node(
                package="zenbedded_example_1",
                executable="example_1_tier1",
                output="screen",
                parameters=[controllers_yaml],
                condition=IfCondition(is_tier1),
            ),
            Node(
                package="rqt_plot",
                executable="rqt_plot",
                name="rqt_plot_tier1",
                arguments=[
                    "/zenbedded/example_1/state/position[0]",
                    "/zenbedded/example_1/cmd/values[0]",
                ],
                output="screen",
                condition=IfCondition(PythonExpression([is_tier1, " and ", is_plot])),
            ),
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                output="screen",
                parameters=[robot_description],
                condition=UnlessCondition(is_tier1),
            ),
            control_node,
            RegisterEventHandler(
                OnProcessStart(target_action=control_node, on_start=[spawner]),
                condition=UnlessCondition(is_tier1),
            ),
            Node(
                package="rqt_plot",
                executable="rqt_plot",
                name="rqt_plot_tier2",
                arguments=[
                    "/joint_states/position[0]",
                    # Command index depends on pal_statistics/controller_manager layout.
                    PythonExpression(
                        ["'", LaunchConfiguration("introspection_topic"), "/values[5]'"]
                    ),
                ],
                output="screen",
                condition=IfCondition(PythonExpression(["not ", is_tier1, " and ", is_plot])),
            ),
        ]
    )
