#!/usr/bin/env python3
"""Teleport between two far shots and capture after each: repro_device_lost.py RUN [ROUNDS]

Start RUN first with HORIZON_STILL=1 (tools/run.sh). Prints each round; stops at the first
failure and reports it. On a device loss the kernel logs NVRM Xid 13 (journalctl -k).
"""

import sys
import time

import capture

run = capture.RUNS / sys.argv[1]
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 10
(run / "stills").mkdir(exist_ok=True)
shots = {s[0]: s for s in capture.SHOTS}

for i in range(rounds):
    for name in ("bounce-red", "lake"):
        capture.place(run, shots[name])
        time.sleep(4)
        try:
            capture.capture_when_loaded(run, f"screenshot-sequence 64 16.666667 {run}/stills/{i:02}-{name}.png")
        except Exception as error:
            print(f"round {i} {name}: FAILED {error}", flush=True)
            sys.exit(1)
    print(f"round {i} ok", flush=True)
capture.ctl(run, "quit")
