#include <functional>
#include <memory>

#include "clearance.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float64.hpp"

class ClearanceMonitor : public rclcpp::Node {
 public:
  ClearanceMonitor()
      : Node("clearance_monitor"),
        rule_{declare_parameter("wall_x", 3.0),
              declare_parameter("robot_radius", 0.2),
              declare_parameter("minimum_clearance", 0.5)} {
    margin_ = create_publisher<std_msgs::msg::Float64>("clearance_margin", 10);
    odometry_ = create_subscription<nav_msgs::msg::Odometry>(
        "odom", 10, std::bind(&ClearanceMonitor::observe, this, std::placeholders::_1));
  }

 private:
  void observe(const nav_msgs::msg::Odometry & odom) {
    std_msgs::msg::Float64 sample;
    sample.data = rule_.margin(odom.pose.pose.position.x);
    margin_->publish(sample);
    if (sample.data < 0.0 && !violated_) {
      violated_ = true;
      RCLCPP_WARN(get_logger(), "First clearance violation: x=%.3f m, margin=%.3f m",
                  odom.pose.pose.position.x, sample.data);
    }
  }

  const ClearanceRule rule_;
  bool violated_{false};
  rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr margin_;
  rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odometry_;
};

int main(int argc, char ** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<ClearanceMonitor>());
  rclcpp::shutdown();
}
