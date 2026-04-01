from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    sensor_num = LaunchConfiguration("sensor_num")
    scan_rate = LaunchConfiguration("scan_rate")
    topic = LaunchConfiguration("topic")
    node_name = LaunchConfiguration("node_name")

    return LaunchDescription(
        [
            DeclareLaunchArgument("sensor_num", default_value="44298"),
            DeclareLaunchArgument("scan_rate", default_value="500"),
            DeclareLaunchArgument("topic", default_value="ati_data"),
            DeclareLaunchArgument("node_name", default_value="ati_node"),
            Node(
                package="labjack_ati",
                executable="ati_publisher",
                name=node_name,
                output="screen",
                arguments=["--num", sensor_num, "--rate", scan_rate, "--topic", topic],
            ),
        ]
    )
