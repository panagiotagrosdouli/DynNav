# Source this file. Starts one simulation whose Nav2 lifecycle is verified active.
#
# Startup failures (lost service responses, Gazebo not producing sensors) happen
# before any motion goal. They are retried with a completely fresh launch, and the
# report and log of every failed attempt are kept beside the final ones.

stop_simulation() {
  # The launch runs in its own session, so this reaches all of its children only.
  kill -INT -- "-$1" 2>/dev/null || return 0
  for _ in $(seq 1 20); do
    kill -0 -- "-$1" 2>/dev/null || return 0
    sleep 1
  done
  kill -KILL -- "-$1" 2>/dev/null || true
}

# start_simulation OUT_DIR LAUNCH_ARGS... ; sets SIMULATION_PID
start_simulation() {
  local out="$1" attempt attempts=3
  shift
  if [[ -z "${DYNNAV_REAL_GZ:-}" ]]; then
    DYNNAV_REAL_GZ="$(command -v gz)"
    export DYNNAV_REAL_GZ PATH="$PWD/scripts/live_nav2/bin:$PATH"
  fi
  for attempt in $(seq 1 "$attempts"); do
    setsid timeout --signal=INT --kill-after=20s 18m \
      ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py "$@" autostart:=False >"$out/launch.log" 2>&1 &
    SIMULATION_PID=$!
    if python3 ros2_ws/src/dynnav_bringup/scripts/start_staged_simulation.py \
        --simulation-only --out "$out/startup.json"; then
      echo "simulation ready on startup attempt $attempt of $attempts"
      return 0
    fi
    echo "startup attempt $attempt of $attempts failed before any motion" >&2
    grep -E 'ERROR|FATAL|process has died|Failed' "$out/launch.log" | tail -15 >&2 || true
    stop_simulation "$SIMULATION_PID"
    SIMULATION_PID=
    if [[ -f "$out/startup.json" ]]; then mv "$out/startup.json" "$out/startup_attempt_$attempt.json"; fi
    mv "$out/launch.log" "$out/launch_attempt_$attempt.log"
  done
  return 1
}
