"""Serve live ROS 2 telemetry to a local browser."""
import json
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from time import monotonic

import rclpy
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float64
from rcl_interfaces.msg import Log

PAGE = Path(__file__).with_name("index.html")


class Telemetry(Node):
    def __init__(self):
        super().__init__("safety_dashboard")
        self.lock = Lock()
        self.start = monotonic()
        self.pose = None
        self.history = deque(maxlen=400)
        self.violation = None
        self.create_subscription(Odometry, "/odom", self.on_pose, 10)
        self.create_subscription(Float64, "/clearance_margin", self.on_margin, 10)
        self.create_subscription(Log, "/rosout", self.on_log, 10)

    def on_pose(self, message):
        with self.lock:
            self.pose = {
                "x": message.pose.pose.position.x,
                "speed": message.twist.twist.linear.x,
            }

    def on_margin(self, message):
        with self.lock:
            self.history.append([monotonic() - self.start, message.data])

    def on_log(self, message):
        if message.name == "clearance_monitor" and message.msg.startswith("First clearance violation:"):
            with self.lock:
                self.violation = message.msg

    def snapshot(self):
        with self.lock:
            return {"pose": self.pose, "history": list(self.history), "violation": self.violation}


def main():
    rclpy.init()
    telemetry = Telemetry()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                payload, kind = PAGE.read_bytes(), "text/html; charset=utf-8"
            elif self.path == "/telemetry":
                payload = json.dumps(telemetry.snapshot()).encode()
                kind = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            rclpy.spin(telemetry)
        except (KeyboardInterrupt, ExternalShutdownException):
            pass
        finally:
            server.shutdown()
            worker.join()
            telemetry.destroy_node()
            rclpy.try_shutdown()


if __name__ == "__main__":
    main()
