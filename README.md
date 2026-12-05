# ROS 2 Runtime Safety Monitor

Observe a simulated mobile robot approaching a wall and see when its trajectory violates a minimum-clearance requirement. The live dashboard visualizes the robot, its safety boundary, and the margin stream it receives from ROS 2.

## Run locally

With Docker running, execute these commands from the repository root:

```bash
docker build -t ros2-safety-monitor .
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor brake
```

Open [the dashboard](http://localhost:8080). The rolling chart retains the most recent 20 seconds of telemetry. Stop the container with Ctrl+C and run the second scenario:

```bash
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor coast
```

| Scenario | Expected final margin | Warning |
| --- | ---: | --- |
| Brake | +0.20 m | None |
| Coast | −0.50 m | First violating sample captured |

## How it works

```mermaid
flowchart LR
  S[Python corridor simulator] -->|/odom| M[C++ clearance monitor]
  S -->|/odom| D[Python telemetry server]
  M -->|/clearance_margin and /rosout| D
  D -->|HTTP JSON| B[Browser dashboard]
```

- `scripts/corridor_sim.py` integrates a one-dimensional braking model at 20 Hz and publishes ideal odometry.
- `src/clearance_monitor.cpp` subscribes to odometry and evaluates `wall_x - robot_radius - center_x - minimum_clearance`. A negative value violates the requirement. The default safety boundary for the robot center is 2.30 m.
- `dashboard/server.py` streams snapshots through a local HTTP endpoint. The browser polls for position, speed, margin and the recorded first warning. Pose and margin arrive on separate topics and are displayed as the latest observations from each.
- `tools/smoke.py` checks the final margin and warning behavior via the dashboard endpoint. GitHub Actions exercises both scenarios from a clean Docker build.

## Inspect the ROS graph

In a second terminal while the container is running:

```bash
docker exec -it "$(docker ps --filter ancestor=ros2-safety-monitor --format '{{.ID}}' | head -n 1)" bash -c '
  source /opt/ros/jazzy/setup.bash
  ros2 topic info /odom --verbose
  ros2 topic echo /clearance_margin --once
'
```

The simulator uses a fixed wall and ideal odometry. The check applies to sampled poses in this model. Hardware deployment would require independently validated sensing, timing, dynamics and safety controls.
