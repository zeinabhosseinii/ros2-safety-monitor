# ROS 2 Runtime Safety Monitor

Observe a simulated mobile robot approaching a wall and see when its trajectory violates a minimum-clearance requirement. The live dashboard visualizes the robot, its safety boundary, and the margin stream it receives from ROS 2.

![Gazebo robot motion and safety margins rendered from recorded ROS 2 telemetry](docs/clearance-demo.gif)

## Run locally

From the repository root, build and run the headless Gazebo Harmonic backend:

```bash
docker build -f Dockerfile.gazebo -t ros2-safety-monitor:gazebo .
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor:gazebo brake
```

Open [the live dashboard](http://localhost:8080). Stop the container with Ctrl+C, then replace the last argument with `coast` to run the violation scenario. In Gazebo, a differential-drive robot rolls towards a wall and receives a zero velocity command at a scripted position. The `coast` scenario stops past the clearance boundary, before reaching the wall.

Use the lighter Python backend to reproduce the original fixed-step model:

```bash
docker build -t ros2-safety-monitor .
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor brake
```

### Compare safety thresholds

In either backend, pass a scenario, backend and minimum clearance in metres:

```bash
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor brake python 0.8
```

In the Python backend, the braking run stops with 0.70 m of actual clearance. Changing the requirement from 0.50 m to 0.80 m changes the verdict for the same trajectory. The launch argument also controls the threshold drawn on the dashboard.

### Measured results

The time of the first violation is wall-clock time since the first margin sample reached the dashboard. Exact times vary with scheduling.

| Backend | Scenario | Required clearance | Minimum margin | First violation |
| --- | --- | ---: | ---: | ---: |
| Python | Brake | 0.50 m | +0.20 m | — |
| Python | Coast | 0.50 m | −0.50 m | 2.26 s |
| Python | Brake | 0.80 m | −0.10 m | 2.10 s |
| Gazebo | Brake | 0.50 m | +0.14 m | — |
| Gazebo | Coast | 0.50 m | −0.36 m | 4.65 s |
| Gazebo | Brake | 0.80 m | −0.16 m | 4.05 s |

The Gazebo measurements and GIF use data from the [GitHub Actions verification run](https://github.com/zeinabhosseinii/ros2-safety-monitor/actions/runs/47552657704).

While a backend is running, run `python3 tools/smoke.py brake --backend gazebo` for the default Gazebo scenario. Use `--trace output.json` to record samples and `tools/render_trace.py` with Pillow to recreate the comparison GIF.

## Braking-delay experiment in Gazebo

Keep the clearance requirement fixed at 0.50 m and run one fresh simulation per delay:

```bash
bash tools/brake_sweep.sh ros2-safety-monitor:gazebo
```

All four runs use the `brake` scenario. The driver latches a brake request when odometry first reaches x = 2.10 m, continues publishing the approach speed for the configured delay, and then publishes zero velocity. It times the delay using Gazebo odometry timestamps, so the delay is measured in simulation seconds. The sweep prints JSON with the minimum observed margin and first violation time, and stores sampled telemetry in `traces/`. The Actions workflow runs the same sweep.

Measured in a local Docker run:

| Brake delay (simulation s) | Minimum margin | First violation (wall-clock s) |
| ---: | ---: | ---: |
| 0.0 | +0.141 m | — |
| 0.2 | +0.041 m | — |
| 0.6 | −0.160 m | 4.65 s |
| 0.9 | −0.309 m | 4.81 s |

Violation time is measured from the first dashboard margin sample. The four trials only establish the verdicts for these sampled delays.

To observe one trial with the dashboard, pass the delay as the fourth argument after the image name:

```bash
docker run --rm -it -p 127.0.0.1:8080:8080 ros2-safety-monitor:gazebo brake gazebo 0.5 0.6
```

## How it works

```mermaid
flowchart LR
  G[Gazebo] -->|Gazebo odometry| B[ROS–Gazebo bridge]
  B -->|/odom| M[C++ clearance monitor]
  S[Python corridor simulator] -->|/odom| M
  B -->|/odom| D[Python telemetry server]
  S -->|/odom| D
  M -->|/clearance_margin and /rosout| D
  D -->|HTTP JSON| W[Browser dashboard]
```

- `worlds/corridor.sdf` defines the Gazebo world and differential-drive robot. `config/bridge.yaml` connects Gazebo odometry and velocity commands to ROS 2.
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

Both backends use a fixed wall and ideal odometry. Gazebo odometry is derived from the simulated model pose. The check applies to sampled poses in this model. Hardware deployment would require independently validated sensing, timing, dynamics and safety controls.
