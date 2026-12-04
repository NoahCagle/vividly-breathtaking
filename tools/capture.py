#!/usr/bin/env python3
"""Drive a game started by run.sh through the fixed scenes.

    capture.py stills RUN [SHOT,...]   one 64-frame fixed-clock PNG per shot (launch with HORIZON_STILL=1)
    capture.py perf RUN     warm-up, three 30 s benches per scene, memory, two flights

    capture.py build RUN    build the fixture scenes in a new world (tools/make_fixture.sh)

RUN is the folder name under $RTX_RUNS. Results go into that folder. Paths follow tools/paths.sh.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HORIZON = Path(os.environ.get("HORIZON_CHECKOUT", REPO.parent / "horizon"))
RUNS = Path(os.environ.get("RTX_RUNS", REPO.parent / "rtx-runs"))
CTL = HORIZON / "target/fast/horizon-ctl"

CAVE_WALL = "fill -293 161 25 -293 163 27"
BOUNCE_WALL = "fill -300 160 -39 -300 166 -24"

# name, day time, world edits, position, view (yaw pitch)
SHOTS = [
    ("forest-low", 1000, [], (-3.5, 118, 3.5), (225, -8)),
    ("forest-noon", 6000, [], (-3.5, 118, 3.5), (225, -8)),
    ("cave-open", 6000, [f"{CAVE_WALL} air"], (-297.5, 161, 22.5), (-51.34, 5.53)),
    ("cave-closed", 6000, [f"{CAVE_WALL} stone"], (-297.5, 161, 22.5), (-51.34, 5.53)),
    ("cave-daylight", 6000, [f"{CAVE_WALL} air"], (-297.5, 161, 22.5), (20, 5)),
    ("bounce-red", 2000, [f"{BOUNCE_WALL} red_concrete"], (-287.5, 160, -28.5), (135, -5.07)),
    ("bounce-gray", 2000, [f"{BOUNCE_WALL} gray_concrete"], (-287.5, 160, -28.5), (135, -5.07)),
    ("lake", 6000, [], (118.5, 64, 118.5), (180, 20)),
    ("lake-offscreen", 6000, [], (118.5, 63, 108.5), (180, 55)),
]

# The scenes timed in perf runs: one shot each.
PERF_SCENES = ["forest-noon", "cave-open", "bounce-red", "lake"]

LOADED_FLIGHT = "fly -3.5 130 3.5 118.5 130 108.5 20 10 raw"
NEW_CHUNK_FLIGHT = "fly 0 140 0 600 140 0 20 10 raw"


def ctl(run_dir, command):
    args = [str(CTL), "--socket", str(run_dir / "ctl.sock"), *command.split()]
    result = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"{command}: {result.stdout}{result.stderr}")
    return json.loads(result.stdout)


def place(run_dir, shot):
    name, day_time, edits, (x, y, z), (yaw, pitch) = shot
    ctl(run_dir, f"time {day_time}")
    for edit in edits:
        ctl(run_dir, edit)
    ctl(run_dir, f"tp {x} {y} {z}")
    ctl(run_dir, f"look {yaw} {pitch}")


def capture_when_loaded(run_dir, command):
    # A sequence refuses to start while chunks load; new terrain can take a while.
    for _ in range(60):
        try:
            return ctl(run_dir, command)
        except RuntimeError as error:
            if "nothing left to load" not in str(error):
                raise
            time.sleep(1)
    return ctl(run_dir, command)


def stills(run_dir, only):
    out = run_dir / "stills"
    out.mkdir(exist_ok=True)
    ctl(run_dir, "key f1 tap")
    for shot in SHOTS:
        if only and shot[0] not in only:
            continue
        place(run_dir, shot)
        time.sleep(4)
        capture_when_loaded(run_dir, f"screenshot-sequence 64 16.666667 {out / shot[0]}.png")
        print(shot[0], flush=True)


def perf(run_dir):
    out = run_dir / "perf"
    out.mkdir(exist_ok=True)
    ctl(run_dir, "key f1 tap")
    ctl(run_dir, "gpu-passes on")
    shots = {shot[0]: shot for shot in SHOTS}

    place(run_dir, shots["forest-noon"])
    ctl(run_dir, "bench 60")

    for name in PERF_SCENES:
        place(run_dir, shots[name])
        time.sleep(10)
        for window in range(1, 4):
            reply = ctl(run_dir, "bench 30 raw")
            (out / f"{name}-{window}.json").write_text(json.dumps(reply))
            print(name, window, reply.get("p95_ms"), flush=True)

    (out / "memory.json").write_text(json.dumps(ctl(run_dir, "memory")))
    (out / "status.json").write_text(json.dumps(ctl(run_dir, "status")))

    place(run_dir, shots["forest-noon"])
    time.sleep(5)
    (out / "flight-loaded.json").write_text(json.dumps(ctl(run_dir, LOADED_FLIGHT)))
    (out / "flight-new-chunks.json").write_text(json.dumps(ctl(run_dir, NEW_CHUNK_FLIGHT)))
    print("flights done", flush=True)


# The fixture's scenes, built in a new world of seed 2026 (tools/make_fixture.sh): where to stand so the
# chunks load, then the edits.
BUILD = [
    ((-292, 170, -10), [
        "fill -300 159 -40 -284 159 -24 light_gray_concrete",
        "fill -300 160 -40 -284 166 -40 white_concrete",
        "fill -300 160 -39 -300 166 -24 red_concrete",
        "fill -300 160 20 -288 167 32 stone",
        "fill -299 161 21 -289 166 31 air",
        "fill -293 161 21 -293 166 31 stone",
        "fill -297 161 32 -295 163 32 air",
        "fill -293 161 25 -293 163 27 air",
        "setblock -290 161 26 torch",
    ]),
    ((118.5, 90, 118.5), [
        "fill 117 50 99 118 85 100 red_concrete",
        "fill 117 50 99 118 62 100 water",
        "setblock 118 62 108 oak_planks",
    ]),
]


def apply_edit(run_dir, edit):
    # Right after a teleport the game accepts a fill but loses it, so check one corner and retry.
    words = edit.split()
    corner = " ".join(words[1:4])
    block = words[-1]
    for _ in range(60):
        ctl(run_dir, edit)
        reply = ctl(run_dir, f"command /execute if block {corner} minecraft:{block}")
        if "Test passed" in reply.get("chat", []):
            return
        time.sleep(1)
    raise RuntimeError(f"{edit}: the block did not stay")


def build(run_dir):
    for rule in ("advance_time", "advance_weather", "spawn_mobs"):
        ctl(run_dir, f"command /gamerule {rule} false")
    ctl(run_dir, "command /weather clear 1000000")
    for (x, y, z), edits in BUILD:
        ctl(run_dir, f"tp {x} {y} {z}")
        for edit in edits:
            apply_edit(run_dir, edit)
    place(run_dir, SHOTS[1])
    time.sleep(3)


def main():
    mode, run = sys.argv[1], sys.argv[2]
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else []
    run_dir = RUNS / run
    if mode == "stills":
        stills(run_dir, only)
    elif mode == "perf":
        perf(run_dir)
    elif mode == "build":
        build(run_dir)
    else:
        sys.exit(f"unknown mode {mode}")
    ctl(run_dir, "quit")


if __name__ == "__main__":
    main()
