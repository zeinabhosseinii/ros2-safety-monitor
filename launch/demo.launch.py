from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import EqualsSubstitution, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    geometry = {"wall_x": 3.0, "robot_radius": 0.2}
    scenario = ParameterValue(LaunchConfiguration("scenario"), value_type=str)
    minimum = ParameterValue(LaunchConfiguration("minimum_clearance"), value_type=float)
    delay = ParameterValue(LaunchConfiguration("brake_delay"), value_type=float)
    gazebo = EqualsSubstitution(LaunchConfiguration("backend"), "gazebo")
    package_share = FindPackageShare("clearance_demo")
    world = PathJoinSubstitution([package_share, "worlds", "corridor.sdf"])
    bridge_config = PathJoinSubstitution([package_share, "config", "bridge.yaml"])
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value="brake", choices=["brake", "coast"]),
        DeclareLaunchArgument("backend", default_value="python", choices=["python", "gazebo"]),
        DeclareLaunchArgument("minimum_clearance", default_value="0.5"),
        DeclareLaunchArgument("brake_delay", default_value="0.0",
                              description="Seconds of simulated time before sending zero velocity in Gazebo"),
        ExecuteProcess(cmd=["gz", "sim", "-s", "-r", world],
                       condition=IfCondition(gazebo), output="screen"),
        Node(package="ros_gz_bridge", executable="parameter_bridge",
             parameters=[{"config_file": bridge_config}], condition=IfCondition(gazebo)),
        Node(package="clearance_demo", executable="scenario_driver.py",
             parameters=[{"scenario": scenario, "brake_delay": delay}],
             condition=IfCondition(gazebo)),
        Node(
            package="clearance_demo", executable="clearance_monitor",
            parameters=[geometry, {"minimum_clearance": minimum}], output="screen",
        ),
        Node(
            package="clearance_demo", executable="corridor_sim.py",
            parameters=[geometry, {"scenario": scenario}], output="screen",
            condition=UnlessCondition(gazebo),
        ),
    ])
