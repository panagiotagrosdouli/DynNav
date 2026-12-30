#!/usr/bin/env bash
# run_pilot.sh OUT_DIR LAUNCH_FILE [LAUNCH_ARGS...]
#
# Run a self-contained Nav2 benchmark launch. Nav2 can stall during lifecycle
# startup, before anything moves. Relaunch only in that case: once a trial has
# commanded motion its outcome is final and is never discarded or repeated.
set -euo pipefail
out="${1:?output directory}"
shift
mkdir -p "$out"
DYNNAV_REAL_GZ="${DYNNAV_REAL_GZ:-$(command -v gz)}"
export DYNNAV_REAL_GZ PATH="$PWD/scripts/live_nav2/bin:$PATH"
rc=1
for attempt in 1 2 3; do
  log="$out/launch_attempt_$attempt.log"
  rc=0
  setsid ros2 launch dynnav_nav2_benchmark "$@" > >(tee "$log") 2>&1 &
  pid=$!
  # Allow 4 minutes to reach the first motion goal and 15 minutes in total.
  for second in $(seq 1 900); do
    kill -0 "$pid" 2>/dev/null || break
    if (( second == 240 )) && ! grep -q 'Navigating to goal' "$log"; then break; fi
    sleep 1
  done
  if kill -0 "$pid" 2>/dev/null; then
    rc=124
    kill -INT -- "-$pid" 2>/dev/null || true
    for _ in $(seq 1 20); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 1; done
    kill -KILL -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  else
    wait "$pid" || rc=$?
  fi
  cp "$log" "$out/launch.log"
  if grep -q 'Navigating to goal' "$log"; then exit "$rc"; fi
  echo "startup attempt $attempt of 3 ended before any motion"
  sleep 5
done
exit "$rc"
