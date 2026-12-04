#!/usr/bin/env python3
"""Contact sheet of stills: sheet.py OUT.png RUN [RUN...]
One run: a grid of its shots. Several runs: one row per shot, one column per run.
A relative OUT goes in $RTX_RUNS/sheets/."""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(os.environ.get("RTX_RUNS", Path(__file__).resolve().parent.parent.parent / "rtx-runs"))
W, H = 480, 270
out = Path(sys.argv[1])
if not out.is_absolute():
    out = ROOT / "sheets" / out
runs = sys.argv[2:]
shots = sorted(p.stem for p in (ROOT / runs[0] / "stills").glob("*.png"))
if len(runs) == 1:
    cols = 3
    cells = [(ROOT / runs[0] / "stills" / f"{s}.png", s) for s in shots]
else:
    cols = len(runs)
    cells = [(ROOT / r / "stills" / f"{s}.png", f"{r}: {s}") for s in shots for r in runs]
rows = (len(cells) + cols - 1) // cols
sheet = Image.new("RGB", (cols * W, rows * H))
draw = ImageDraw.Draw(sheet)
for i, (path, label) in enumerate(cells):
    x, y = (i % cols) * W, (i // cols) * H
    if path.exists():
        sheet.paste(Image.open(path).convert("RGB").resize((W, H)), (x, y))
    draw.text((x + 6, y + 4), label, fill="yellow")
out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(out)
print(out)
