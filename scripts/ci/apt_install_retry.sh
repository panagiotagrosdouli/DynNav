#!/usr/bin/env bash
# CI-only apt install with fresh signed indexes on each bounded retry.
set -euo pipefail
if (( $# == 0 )); then
  echo 'usage: apt_install_retry.sh PACKAGE [PACKAGE ...]' >&2
  exit 2
fi
status=1
for attempt in 1 2 3; do
  echo "apt dependency installation attempt $attempt/3" >&2
  if apt-get -o Acquire::Retries=3 -o APT::Update::Error-Mode=any update; then
    if apt-get -o Acquire::Retries=3 install -y --no-install-recommends "$@"; then
      exit 0
    else
      status=$?
    fi
  else
    status=$?
  fi
  echo "apt attempt $attempt failed (exit $status)" >&2
  if (( attempt < 3 )); then sleep "$((attempt * 10))"; fi
done
exit "$status"
