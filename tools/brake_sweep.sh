#!/usr/bin/env bash
# Run independent Gazebo trials with a fixed 0.50 m clearance requirement.
set -euo pipefail

image=${1:-ros2-safety-monitor:gazebo}
output=${2:-traces}
mkdir -p "$output"

for trial in 0.0:no 0.2:no 0.6:yes 0.9:yes; do
    delay=${trial%:*}
    verdict=${trial#*:}
    container=$(docker run --rm -d --network none \
        -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST "$image" brake gazebo 0.5 "$delay")
    trap 'docker logs "$container"; docker stop "$container" >/dev/null' EXIT
    docker exec "$container" python3 /lab/src/clearance_demo/tools/smoke.py brake \
        --backend gazebo --brake-delay "$delay" --expect-violation "$verdict" \
        --trace /tmp/brake-trace.json
    docker cp "$container:/tmp/brake-trace.json" "$output/brake-delay-$delay.json"
    docker stop "$container" >/dev/null
    trap - EXIT
done
