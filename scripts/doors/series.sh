#!/usr/bin/env bash
# Paired round trips: every seed with every planner.   series.sh OUT "seeds" "modes"
# Finished trips are kept, so an interrupted series can go on where it stopped.
set -eo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$1"
mkdir -p "$out"
for seed in $2; do
  modes="$3"
  [ $((seed % 2)) = 1 ] && modes="$(echo "$3" | tr ' ' '\n' | tac | tr '\n' ' ')"  # alternate the order
  for mode in $modes; do
    [ -s "$out/${mode}_$seed.json" ] || "$here/run.sh" "$mode" "$seed" "$out/${mode}_$seed.json" | cut -c1-400
  done
done
