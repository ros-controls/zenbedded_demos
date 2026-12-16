from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    main_launch = (
        PathSubstitution(FindPackageShare("zenbedded_example_1"))
        / "launch"
        / "example_1.launch.py"
    )
    return LaunchDescription(
        [
            DeclareLaunchArgument("use_rqt_plot", default_value="true"),
            DeclareLaunchArgument(
                "introspection_topic",
                default_value="/controller_manager/introspection_data/values",
            ),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(main_launch),
                launch_arguments={
                    "tier": "2",
                    "use_rqt_plot": LaunchConfiguration("use_rqt_plot"),
                    "introspection_topic": LaunchConfiguration("introspection_topic"),
                }.items(),
            ),
        ]
    )
