#!/usr/bin/env bash
# run_pilot.sh OUT_DIR LAUNCH_FILE [LAUNCH_ARGS...]
#
# Run a self-contained Nav2 benchmark launch. Nav2 can stall during lifecycle
# startup, before anything moves. Relaunch only in that case: once a trial has
# commanded motion its outcome is final and is never discarded or repeated.
#
# DYNNAV_ATTEMPT_LIMIT_S bounds one whole attempt (default 900 s).
# DYNNAV_BAG_DIR names a recording folder that must not exist at launch; the one
# of an attempt without motion is kept under a new name.
set -euo pipefail
out="${1:?output directory}"
shift
mkdir -p "$out"
DYNNAV_REAL_GZ="${DYNNAV_REAL_GZ:-$(command -v gz)}"
export DYNNAV_REAL_GZ PATH="$PWD/scripts/live_nav2/bin:$PATH"
limit="${DYNNAV_ATTEMPT_LIMIT_S:-900}"
[[ "$limit" =~ ^[1-9][0-9]*$ ]] || { echo "invalid DYNNAV_ATTEMPT_LIMIT_S: $limit" >&2; exit 2; }
rc=1
for attempt in 1 2 3; do
  log="$out/launch_attempt_$attempt.log"
  rc=0
  setsid ros2 launch dynnav_nav2_benchmark "$@" > >(tee "$log") 2>&1 &
  pid=$!
  # Allow 4 minutes to reach the first motion goal, and the limit in total.
  for second in $(seq 1 "$limit"); do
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
  if (( attempt < 3 )) && [[ -n "${DYNNAV_BAG_DIR:-}" && -e "$DYNNAV_BAG_DIR" ]]; then
    mv "$DYNNAV_BAG_DIR" "${DYNNAV_BAG_DIR}_attempt_$attempt"
  fi
  sleep 5
done
exit "$rc"
