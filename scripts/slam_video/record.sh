#!/usr/bin/env bash
# Capture the actual X11 desktop. No synthetic frames or fabricated navigation.
set -eo pipefail
out="${1:?output directory required}"
mkdir -p "$out"
openbox >"$out/openbox.log" 2>&1 &
wm=$!
launchpid=
recpid=
cleanup() {
  if [[ -n "$recpid" ]]; then kill -INT "$recpid" 2>/dev/null || true; wait "$recpid" || true; fi
  if [[ -n "$launchpid" ]]; then kill -TERM "$launchpid" 2>/dev/null || true; wait "$launchpid" || true; fi
  kill "$wm" 2>/dev/null || true
}
trap cleanup EXIT
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
timeout --signal=INT --kill-after=20s 8m ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True headless:=False use_rviz:=True planner:=baseline >"$out/launch.log" 2>&1 &
launchpid=$!
probe=ros2_ws/src/dynnav_bringup/scripts
python3 "$probe/probe_live_slam.py" --timeout 180 --out "$out/readiness.json"
kill -0 "$launchpid"
# Require a real RViz and Gazebo GUI window before recording.
rviz=
gazebo=
for i in $(seq 1 40); do
  wmctrl -lp > "$out/windows.txt"
  rviz="$(awk 'tolower($0) ~ /rviz/ {print $1; exit}' "$out/windows.txt")"
  gazebo="$(awk 'tolower($0) ~ /gazebo|gz sim/ {print $1; exit}' "$out/windows.txt")"
  if [[ -n "$rviz" && -n "$gazebo" && "$rviz" != "$gazebo" ]]; then break; fi
  sleep 1
done
test -n "$rviz" && test -n "$gazebo" && test "$rviz" != "$gazebo"
for w in "$rviz" "$gazebo"; do
  wmctrl -i -r "$w" -b remove,maximized_vert,maximized_horz
done
wmctrl -i -r "$gazebo" -e 0,0,0,790,850
wmctrl -i -r "$rviz" -e 0,800,0,790,850
sleep 2
ffmpeg -nostdin -hide_banner -loglevel warning -y -f x11grab -framerate 10 -video_size 1600x900 -i "$DISPLAY" -t 110 -c:v libx264 -preset ultrafast -crf 24 -threads 2 -pix_fmt yuv420p -movflags +faststart "$out/slam-rviz-gazebo.mp4" >"$out/ffmpeg.log" 2>&1 &
recpid=$!
sleep 3
navrc=0
python3 "$probe/probe_navigation.py" --simulation-only --out "$out/navigation.json" --timeout 90 || navrc=$?
sleep 3
kill -INT "$recpid" 2>/dev/null || true
wait "$recpid" || true
recpid=
test -s "$out/slam-rviz-gazebo.mp4"
test -s "$out/navigation.json"
ffprobe -v error -show_format -show_streams -of json "$out/slam-rviz-gazebo.mp4" > "$out/video_metadata.json"
python3 - "$out/video_metadata.json" <<'PY'
import json,sys
m=json.load(open(sys.argv[1]))
assert float(m['format']['duration']) >= 5
assert any(s['codec_type']=='video' and s['width']==1600 and s['height']==900 for s in m['streams'])
PY
ffmpeg -nostdin -v error -y -i "$out/slam-rviz-gazebo.mp4" -t 15 -vf 'fps=5,scale=800:-1:flags=lanczos' "$out/slam-rviz-gazebo.gif"
(cd "$out"; sha256sum slam-rviz-gazebo.mp4 slam-rviz-gazebo.gif readiness.json navigation.json map.pgm map.yaml > sha256.txt)
# Keep negative navigation results and return the true gate outcome.
exit "$navrc"
