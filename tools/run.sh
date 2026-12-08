#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /lab/install/setup.bash
cd /lab/src/clearance_demo
python3 dashboard/server.py --minimum-clearance "${3:-0.5}" &
dashboard_pid=$!
trap 'kill -TERM "$dashboard_pid" 2>/dev/null || true' EXIT
ros2 launch clearance_demo demo.launch.py scenario:="${1:-brake}" backend:="${2:-python}" minimum_clearance:="${3:-0.5}" brake_delay:="${4:-0.0}" &
launch_pid=$!
trap 'kill -TERM "$launch_pid" 2>/dev/null || true' INT TERM
wait "$launch_pid"
