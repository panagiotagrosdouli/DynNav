#!/usr/bin/env bash
set -euo pipefail
helper=$(cd "$(dirname "$0")" && pwd)/apt_install_retry.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PATH="$tmp:$PATH" APT_TEST_LOG="$tmp/log"
cat > "$tmp/apt-get" <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$APT_TEST_LOG"
case "$*" in
  *update) [[ "$APT_TEST_MODE" != update_fail ]] || exit 100 ;;
  *install*)
    [[ "$APT_TEST_MODE" != install_fail ]] || exit 100
    if [[ "$APT_TEST_MODE" == transient ]] && [[ $(grep -c 'install' "$APT_TEST_LOG") == 1 ]]; then exit 100; fi
    ;;
esac
MOCK
printf '#!/bin/sh\nexit 0\n' > "$tmp/sleep"
chmod +x "$tmp/apt-get" "$tmp/sleep"
run_case() {
  export APT_TEST_MODE="$1"
  : > "$APT_TEST_LOG"
  local status=0
  bash "$helper" ros-jazzy-nav2-bringup || status=$?
  [[ "$status" == "$2" ]]
  [[ $(grep -c 'update$' "$APT_TEST_LOG" || true) == "$3" ]]
  [[ $(grep -c 'install' "$APT_TEST_LOG" || true) == "$4" ]]
  if (( $4 > 0 )); then
    grep -q 'install -y --no-install-recommends ros-jazzy-nav2-bringup' "$APT_TEST_LOG"
  fi
}
run_case success 0 1 1
run_case transient 0 2 2
run_case update_fail 100 3 0
run_case install_fail 100 3 3
status=0
bash "$helper" || status=$?
[[ "$status" == 2 ]]
echo 'PASS: 5 apt retry contract cases (mocked; no network or package installation)'
