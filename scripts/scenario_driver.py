#!/usr/bin/env python3
"""Drive the Gazebo robot to a scenario-specific stopping point."""

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class ScenarioDriver(Node):
    def __init__(self):
        super().__init__("scenario_driver")
        scenario = self.declare_parameter("scenario", "brake").value
        if scenario not in ("brake", "coast"):
            raise ValueError(f"Unknown scenario: {scenario}")
        self.stop_x = 2.10 if scenario == "brake" else 2.60
        self.stopped = False
        self.velocity = self.create_publisher(Twist, "cmd_vel", 10)
        self.odometry = self.create_subscription(Odometry, "odom", self.on_odometry, 10)

    def on_odometry(self, message):
        self.stopped |= message.pose.pose.position.x >= self.stop_x
        command = Twist()
        command.linear.x = 0.5 if not self.stopped else 0.0
        self.velocity.publish(command)


def main():
    rclpy.init()
    driver = None
    try:
        driver = ScenarioDriver()
        rclpy.spin(driver)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if driver is not None:
            driver.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
