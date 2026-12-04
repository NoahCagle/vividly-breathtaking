#!/usr/bin/env bash
# Runs A (no pack), B (stock Vivid, tracing off) and C (stock Vivid, tracing on): stills, then timing.
# Usage: tools/baseline.sh PREFIX   (run folders are PREFIX-A-stills, PREFIX-A-perf, ...)
set -euo pipefail

prefix=$1
# Stock Vivid is $STOCK_PACK (tools/paths.sh), the published 0.9.1 archive by default.
source "$(dirname "$0")/paths.sh"
tools=$repo/tools
vivid=$stock_pack

wait_exit() {
    for _ in $(seq 60); do
        pgrep -x horizon-client >/dev/null || return 0
        sleep 1
    done
    echo "the game did not exit" >&2
    return 1
}

one() {
    local mode=$1 name=$2 pack=$3 rt=$4
    local still=0
    [[ $mode == stills ]] && still=1
    HORIZON_STILL=$still "$tools/run.sh" "$name" "$pack" "$rt" --world rtx --offscreen > /dev/null
    python3 "$tools/capture.py" "$mode" "$name"
    wait_exit
}

for mode in ${MODES:-stills perf}; do
    one "$mode" "$prefix-A-$mode" none 0
    one "$mode" "$prefix-B-$mode" "$vivid" 0
    one "$mode" "$prefix-C-$mode" "$vivid" 1
done
echo "baseline done"
