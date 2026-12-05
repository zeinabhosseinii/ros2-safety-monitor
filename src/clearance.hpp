#pragma once

struct ClearanceRule {
  double wall_x;
  double robot_radius;
  double minimum_clearance;

  double margin(double center_x) const {
    return wall_x - robot_radius - center_x - minimum_clearance;
  }
};
