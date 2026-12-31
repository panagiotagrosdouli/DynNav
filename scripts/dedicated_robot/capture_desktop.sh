#!/usr/bin/env bash
# Original simulator screen capture; source only in isolated CI.
capture_display_start() {
  export DISPLAY=:99 QT_QPA_PLATFORM=xcb
  export XDG_RUNTIME_DIR
  XDG_RUNTIME_DIR=$(mktemp -d)
  chmod 700 "$XDG_RUNTIME_DIR"
  Xvfb "$DISPLAY" -screen 0 1280x720x24 -nolisten tcp >"$out/xvfb.log" 2>&1 &
  xvfbpid=$!
  for _ in $(seq 1 30); do
    if xdpyinfo >/dev/null 2>&1; then break; fi
    sleep 1
  done
  xdpyinfo >/dev/null
  openbox >"$out/openbox.log" 2>&1 &
  wmpid=$!
  python3 scripts/dedicated_robot/recording_view.py --rviz "$1" --out "$out/view"
  export DYNNAV_RVIZ_CONFIG="$out/view/recording.rviz"
}
capture_start() {
  gz sim -g --gui-config "$out/view/gazebo.config" >"$out/gazebo_gui.log" 2>&1 &
  guipid=$!
  local rviz= gazebo=
  for _ in $(seq 1 60); do
    wmctrl -lp >"$out/windows.txt"
    rviz=$(awk 'tolower($0) ~ /rviz/ {print $1; exit}' "$out/windows.txt")
    gazebo=$(awk 'tolower($0) ~ /gazebo|gz sim/ {print $1; exit}' "$out/windows.txt")
    if [[ -n "$rviz" && -n "$gazebo" && "$rviz" != "$gazebo" ]]; then break; fi
    sleep 1
  done
  [[ -n "$rviz" && -n "$gazebo" && "$rviz" != "$gazebo" ]] || return 1
  for w in "$rviz" "$gazebo"; do
    wmctrl -i -r "$w" -b remove,maximized_vert,maximized_horz || return 1
  done
  wmctrl -i -r "$gazebo" -e 0,0,0,630,660 || return 1
  wmctrl -i -r "$rviz" -e 0,640,0,630,660 || return 1
  sleep 2
  python3 -c 'import os,signal,sys; signal.signal(signal.SIGINT,signal.SIG_DFL); os.execvp(sys.argv[1],sys.argv[1:])' \
    ffmpeg -nostdin -hide_banner -loglevel warning -y -f x11grab -framerate 8 \
    -video_size 1280x720 -i "$DISPLAY" -t 900 -c:v libx264 -preset ultrafast \
    -crf 26 -threads 2 -pix_fmt yuv420p -movflags +faststart "$out/mission.mp4" \
    >"$out/ffmpeg.log" 2>&1 &
  recpid=$!
  sleep 2
  kill -0 "$recpid"
}
capture_finish() {
  local mission_rc="$1" video_rc=0
  [[ -n "$recpid" ]] || return 1
  kill -INT "$recpid" 2>/dev/null || true
  for _ in $(seq 1 20); do
    if ! kill -0 "$recpid" 2>/dev/null; then break; fi
    sleep 1
  done
  if kill -0 "$recpid" 2>/dev/null; then
    kill -KILL "$recpid" 2>/dev/null || true
    wait "$recpid" 2>/dev/null || true
    return 1
  fi
  wait "$recpid" || video_rc=$?
  recpid=
  [[ "$video_rc" == 0 || "$video_rc" == 255 ]] || return 1
  ffprobe -v error -show_format -show_streams -of json "$out/mission.mp4" >"$out/video_metadata.json" || return 1
  ffmpeg -v error -xerror -i "$out/mission.mp4" -f null - || return 1
  ffmpeg -v error -y -i "$out/mission.mp4" -t 20 -vf 'fps=4,scale=640:-1:flags=lanczos' "$out/preview.gif" || return 1
  python3 scripts/dedicated_robot/video_evidence.py record --out "$out" \
    --id "$DYNNAV_VIDEO_ID" --arm "$DYNNAV_VIDEO_ARM" --scope "$DYNNAV_VIDEO_SCOPE" \
    --exit-code "$mission_rc" || return 1
}
capture_display_stop() {
  for p in "$guipid" "$wmpid" "$xvfbpid"; do
    if [[ -n "$p" ]]; then kill -TERM "$p" 2>/dev/null || true; fi
  done
}
