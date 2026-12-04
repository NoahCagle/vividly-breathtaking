#!/usr/bin/env bash
# Build the fixture world the shots use: tools/make_fixture.sh
# Creates $RTX_RUNS/fixture/game: options for repeatable runs and the world "rtx" (seed 2026) with the scenes
# of capture.py's BUILD. Paths: tools/paths.sh.
set -euo pipefail
source "$(dirname "$0")/paths.sh"

fixture=$runs/fixture/game
if [[ -e $fixture/saves ]]; then
    echo "$fixture/saves exists; remove it to rebuild" >&2
    exit 1
fi
mkdir -p "$fixture"
# No VSync, no frame cap, and no 30 FPS cap when the game sees no input (agent commands are not input).
printf 'enableVsync:false\nmaxFps:260\nrenderDistance:12\nfov:70\ninactivityFpsLimit:"minimized"\n' > "$fixture/options.txt"
printf 'presentMode:immediate\nresolutionScale:100\ndynamicResolution:false\nupscaling:native\nframeGeneration:off\nbatteryMode:false\n' > "$fixture/horizon-graphics.txt"

name=fixture-build-$(date +%Y%m%d-%H%M%S)
"$repo/tools/run.sh" "$name" none 0 --world rtx --seed 2026 --creative --offscreen > /dev/null
# capture.py quits the game when it is done.
python3 "$repo/tools/capture.py" build "$name"
for _ in $(seq 60); do
    pgrep -x horizon-client > /dev/null || break
    sleep 1
done
mkdir -p "$fixture/saves"
cp -a "$runs/$name/game/saves/rtx" "$fixture/saves/"
rm -f "$fixture/saves/rtx/session.lock"
echo "fixture ready: $fixture"
