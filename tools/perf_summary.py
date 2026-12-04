#!/usr/bin/env python3
"""Summarize perf runs: perf_summary.py RUN [RUN...] > table.md

For each run and scene: the median over the three bench windows of p50, p95 and p99 frame time,
CPU and GPU p95, and the slowest scene's headroom against 33.3 ms and 16.7 ms. Then the shader
pack's pass medians for the last run that has them, peak GPU memory and the two flights.
"""

import json
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(os.environ.get("RTX_RUNS", Path(__file__).resolve().parent.parent.parent / "rtx-runs"))
SCENES = ["forest-noon", "cave-open", "bounce-red", "lake"]


def load(path):
    return json.loads(path.read_text())


def median_of(windows, *keys):
    values = []
    for w in windows:
        v = w
        for k in keys:
            v = v.get(k) if isinstance(v, dict) else None
        if isinstance(v, (int, float)):
            values.append(v)
    return statistics.median(values) if values else float("nan")


def scene_rows(run):
    rows = []
    for scene in SCENES:
        windows = [load(p) for p in sorted((ROOT / run / "perf").glob(f"{scene}-*.json"))]
        if not windows:
            continue
        rows.append((
            scene,
            median_of(windows, "p50_ms"),
            median_of(windows, "p95_ms"),
            median_of(windows, "p99_ms"),
            median_of(windows, "cpu", "p95_ms"),
            median_of(windows, "gpu", "p95_ms"),
        ))
    return rows, windows


def main():
    runs = sys.argv[1:]
    print("| Run | Scene | p50 ms | p95 ms | p99 ms | CPU p95 ms | GPU p95 ms |")
    print("|---|---|---|---|---|---|---|")
    last_windows = {}
    for run in runs:
        rows, _ = scene_rows(run)
        for scene, p50, p95, p99, cpu, gpu in rows:
            print(f"| {run} | {scene} | {p50:.2f} | {p95:.2f} | {p99:.2f} | {cpu:.2f} | {gpu:.2f} |")
        if rows:
            worst = max(rows, key=lambda r: r[2])
            print(f"| {run} | slowest: {worst[0]} | | {worst[2]:.2f} | | | |")
            print(f"| {run} | headroom 30 / 60 FPS | | {33.33 - worst[2]:.2f} / {16.67 - worst[2]:.2f} | | | |")
        last_windows[run] = {s: [load(p) for p in sorted((ROOT / run / "perf").glob(f"{s}-*.json"))] for s in SCENES}

    print()
    print("Pass medians (ms, median over the three windows):")
    for run in runs:
        for scene, windows in last_windows[run].items():
            passes = {}
            for w in windows:
                for group in ("gpu_passes", "shader_passes"):
                    for name, ms in (w.get(group) or {}).items():
                        passes.setdefault(name, []).append(ms)
            if not passes:
                continue
            top = sorted(((statistics.median(v), k) for k, v in passes.items()), reverse=True)[:8]
            print(f"- {run} {scene}: " + ", ".join(f"{k} {ms:.2f}" for ms, k in top))

    print()
    for run in runs:
        status = ROOT / run / "perf" / "status.json"
        if status.exists():
            r = load(status).get("renderer") or {}
            print(f"- {run} GPU allocated {r.get('gpu_allocated_bytes', 0) / 2**20:.0f} MiB, reserved {r.get('gpu_reserved_bytes', 0) / 2**20:.0f} MiB")
        for flight in ("flight-loaded", "flight-new-chunks"):
            path = ROOT / run / "perf" / f"{flight}.json"
            if path.exists():
                f = load(path)
                print(f"  - {flight}: p50 {f.get('p50_ms', float('nan')):.2f}, p95 {f.get('p95_ms', float('nan')):.2f}, p99 {f.get('p99_ms', float('nan')):.2f}, max {f.get('max_ms', float('nan')):.2f} ms")


if __name__ == "__main__":
    main()
