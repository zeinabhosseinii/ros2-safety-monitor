#!/usr/bin/env python3
"""Fixed-step longitudinal simulation of a robot approaching a wall."""

from dataclasses import dataclass


@dataclass
class Corridor:
    wall_x: float = 3.0
    robot_radius: float = 0.2
    position: float = 0.0
    speed: float = 1.0

    def step(self, dt: float, brake: bool) -> None:
        remaining = self.wall_x - self.robot_radius - self.position
        deceleration = 1.0 if brake and remaining <= 1.2 else 0.0
        next_speed = max(0.0, self.speed - deceleration * dt)
        travel = (self.speed + next_speed) * dt / 2.0
        if travel >= remaining:
            self.position = self.wall_x - self.robot_radius
            self.speed = 0.0
        else:
            self.position += travel
            self.speed = next_speed


def main() -> None:
    import rclpy
    from nav_msgs.msg import Odometry
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node

    class CorridorSimulator(Node):
        def __init__(self):
            super().__init__("corridor_sim")
            self.scenario = self.declare_parameter("scenario", "brake").value
            if self.scenario not in ("brake", "coast"):
                raise ValueError("scenario must be brake or coast")
            self.robot = Corridor(
                wall_x=self.declare_parameter("wall_x", 3.0).value,
                robot_radius=self.declare_parameter("robot_radius", 0.2).value,
            )
            self.period = 0.05
            self.odom = self.create_publisher(Odometry, "odom", 10)
            self.timer = self.create_timer(self.period, self.tick)
            self.get_logger().info(f"Scenario: {self.scenario}")

        def tick(self):
            # Start the scenario once the monitor has discovered the publisher.
            if self.odom.get_subscription_count() == 0:
                return

            self.robot.step(self.period, brake=self.scenario == "brake")
            message = Odometry()
            message.header.stamp = self.get_clock().now().to_msg()
            message.header.frame_id = "odom"
            message.child_frame_id = "base_link"
            message.pose.pose.position.x = self.robot.position
            message.pose.pose.orientation.w = 1.0
            message.twist.twist.linear.x = self.robot.speed
            self.odom.publish(message)

    rclpy.init()
    node = None
    try:
        node = CorridorSimulator()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
