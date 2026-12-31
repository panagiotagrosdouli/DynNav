#!/usr/bin/env bash
# One round trip through the depot.   scripts/doors/run.sh [history|memoryless|shortest|navfn] [seed] [out.json]
# Source ROS 2 Jazzy and the built workspace first. GUI=1 shows Gazebo.
set -eo pipefail
mode="${1:-history}" seed="${2:-0}" out="${3:-door_trip_${mode}_${seed}.json}"
here="$(cd "$(dirname "$0")" && pwd)"
export ROS_DOMAIN_ID=76 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION="${RMW_IMPLEMENTATION:-rmw_cyclonedds_cpp}"
if [ -n "$(ros2 topic list --no-daemon --spin-time 2 2>/dev/null | grep -x /clock)" ]; then
  echo "another simulation is already running in this ROS domain; stop it first" >&2
  exit 3
fi
scene="$(mktemp -d)"
python3 "$here/build_scene.py" --mode "$mode" --out "$scene" \
  --nav2-params "$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml" \
  --slam-params "$(ros2 pkg prefix slam_toolbox)/share/slam_toolbox/config/mapper_params_online_sync.yaml"
[ "${GUI:-0}" = 1 ] && headless=false || headless=true
setsid ros2 launch "$here/doors.launch.py" scene:="$scene" headless:="$headless" > "$scene/launch.log" 2>&1 &
pid=$!
cleanup() {
  kill -INT -- "-$pid" 2>/dev/null || true
  for _ in $(seq 1 20); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 0.5; done
  kill -KILL -- "-$pid" 2>/dev/null || true
  cp "$scene/launch.log" "${out%.json}.log" 2>/dev/null || true
  rm -rf "$scene"
}
trap cleanup EXIT
python3 "$here/round_trip.py" --scene "$scene" --seed "$seed" --out "$out"
