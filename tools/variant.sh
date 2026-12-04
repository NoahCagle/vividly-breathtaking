#!/usr/bin/env bash
# Stills of the working pack with option values: tools/variant.sh NAME SHOTS [OPTION=VALUE...]
#   SHOTS  comma-separated shot names from capture.py, or "all"
# The pack is copied to $RTX_RUNS/packs/NAME so the run keeps the exact files it drew with.
set -euo pipefail

name=$1 shots=$2
shift 2
source "$(dirname "$0")/paths.sh"
# The game reads option values from <pack's parent>/.horizon-options/<pack id>.txt.
home=$runs/packs/$name
pack=$home/vivid_horizon_raytracing

if [[ -e $home ]]; then
    echo "$home exists; pick another name" >&2
    exit 1
fi
mkdir -p "$home/.horizon-options"
cp -a "$repo/vivid_horizon_raytracing" "$pack"
printf '%s\n' "$@" > "$home/.horizon-options/vivid_horizon_raytracing.txt"

HORIZON_STILL=1 "$repo/tools/run.sh" "$name" "$pack" 1 --world rtx --offscreen > /dev/null
[[ $shots == all ]] && shots=""
python3 "$repo/tools/capture.py" stills "$name" $shots
for _ in $(seq 60); do
    pgrep -x horizon-client > /dev/null || exit 0
    sleep 1
done
