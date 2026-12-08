#!/usr/bin/env python3
"""Drive the Gazebo robot to a scenario-specific stopping point."""

from math import isfinite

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
        delay = self.declare_parameter("brake_delay", 0.0).value
        if not isfinite(delay) or delay < 0:
            raise ValueError("brake_delay must be finite and nonnegative")
        # Use the simulation timestamp carried by Gazebo odometry.
        self.delay_ns = round(delay * 1_000_000_000)
        self.brake_requested_ns = None
        self.stopped = False
        self.velocity = self.create_publisher(Twist, "cmd_vel", 10)
        self.odometry = self.create_subscription(Odometry, "odom", self.on_odometry, 10)

    def on_odometry(self, message):
        stamp = message.header.stamp
        now_ns = stamp.sec * 1_000_000_000 + stamp.nanosec
        if self.brake_requested_ns is None and message.pose.pose.position.x >= self.stop_x:
            self.brake_requested_ns = now_ns
        if self.brake_requested_ns is not None:
            self.stopped |= now_ns - self.brake_requested_ns >= self.delay_ns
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
