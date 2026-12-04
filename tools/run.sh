#!/usr/bin/env bash
# Start one measured run: tools/run.sh NAME PACK RT [GAME ARGS...]
#   NAME  run folder under $RTX_RUNS (e.g. A-vanilla)
#   PACK  "none" or an absolute path to a pack folder or .hshader
#   RT    HORIZON_RAY_TRACING value (0 or 1)
# The game runs in $RTX_RUNS/NAME/game, a fresh copy of $RTX_RUNS/fixture/game (tools/make_fixture.sh).
# Drive it afterwards with: horizon-ctl --socket $RTX_RUNS/NAME/ctl.sock ...
# Paths: tools/paths.sh.
set -euo pipefail

name=$1 pack=$2 rt=$3
shift 3

source "$(dirname "$0")/paths.sh"
run=$runs/$name

if [[ -e $run ]]; then
    echo "$run exists; pick another name" >&2
    exit 1
fi
if [[ ! -d $runs/fixture/game ]]; then
    echo "no fixture in $runs/fixture; run tools/make_fixture.sh first" >&2
    exit 1
fi
mkdir -p "$run"
cp -a "$runs/fixture/game" "$run/game"
if [[ ${HORIZON_STILL:-} == 1 ]]; then
    # screenshot-sequence refuses to run with these on.
    echo "chunkSectionFadeInTime:0" >> "$run/game/options.txt"
    printf 'shadowCache:false\nlodDistance:0\n' >> "$run/game/horizon-graphics.txt"
fi

home=$(mktemp -d)
export HORIZON_HOME=$home/horizon
export HORIZON_LAUNCHER_HOME=$home/launcher
export XDG_DATA_HOME=$home/data
export XDG_CONFIG_HOME=$home/config
export HORIZON_LAUNCHER_NO_SELF_UPDATE=1
export HORIZON_NO_AUDIO=1
export HORIZON_GRAPHICS_API=vulkan
export HORIZON_RAY_TRACING=$rt
if [[ $pack == none ]]; then
    unset HORIZON_SHADER_PACK
else
    export HORIZON_SHADER_PACK=$pack
fi
mkdir -p "$HORIZON_HOME" "$HORIZON_LAUNCHER_HOME" "$XDG_DATA_HOME" "$XDG_CONFIG_HOME"

{
    echo "name=$name"
    echo "date=$(date -Iseconds)"
    echo "horizon=$(git -C "$horizon" rev-parse HEAD)"
    echo "pack=$pack"
    [[ $pack != none ]] && echo "pack_sha256=$( [[ -f $pack ]] && sha256sum "$pack" | cut -d' ' -f1 || (cd "$pack" && find . -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1))"
    echo "ray_tracing=$rt"
    echo "resources=$resources"
    echo "scratch_home=$home"
    echo "args=$*"
    echo "still=${HORIZON_STILL:-0}"
    echo "power_profile=$(powerprofilesctl get 2>/dev/null || echo unknown)"
    echo "ac=$(cat /sys/class/power_supply/A*/online 2>/dev/null | head -1 || echo unknown)"
    nvidia-smi --query-gpu=name,driver_version,pstate,temperature.gpu,power.draw,clocks.gr,clocks.mem --format=csv,noheader 2>/dev/null | sed 's/^/gpu=/'
} > "$run/run.txt"

# On a hybrid-graphics laptop, prime-run puts the game on the discrete GPU.
offload=()
command -v prime-run > /dev/null && offload=(prime-run)

cd "$run/game"
exec "${offload[@]}" "$horizon/target/fast/horizon-ctl" --socket "$run/ctl.sock" launch \
    --game "$horizon/target/fast/horizon-client" --wait \
    --resources "$resources" --width 1920 --height 1080 --render-distance 12 "$@"
