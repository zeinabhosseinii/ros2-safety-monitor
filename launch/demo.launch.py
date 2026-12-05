from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    geometry = {"wall_x": 3.0, "robot_radius": 0.2}
    scenario = ParameterValue(LaunchConfiguration("scenario"), value_type=str)
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value="brake", choices=["brake", "coast"]),
        Node(
            package="clearance_demo", executable="clearance_monitor",
            parameters=[geometry, {"minimum_clearance": 0.5}], output="screen",
        ),
        Node(
            package="clearance_demo", executable="corridor_sim.py",
            parameters=[geometry, {"scenario": scenario}], output="screen",
        ),
    ])
