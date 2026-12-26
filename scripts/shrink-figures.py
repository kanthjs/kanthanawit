#!/usr/bin/env python3
"""Make the plots in _freeze small enough for the web.

knitr saves plots at 300 dpi x 2, up to 6000 px wide, for a text column of
860 px. This resizes them to twice the column (still sharp on high-density
screens) and stores them with a 256-colour palette. Run after rendering a
post, before committing its _freeze; finished files are skipped:

    python scripts/shrink-figures.py
"""

import os
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MAX_WIDTH = 1800

before = after = count = 0
for path in sorted(ROOT.glob("_freeze/**/figure-html/*.png")):
    with Image.open(path) as im:
        if im.width <= MAX_WIDTH and im.mode in ("P", "L", "1"):
            continue
        im = im.convert("RGBA")
        if im.getextrema()[3][0] < 255:
            print(f"skipped, has transparency: {path.relative_to(ROOT)}")
            continue
        small = im.convert("RGB")
    if small.width > MAX_WIDTH:
        small = small.resize((MAX_WIDTH, round(small.height * MAX_WIDTH / small.width)), Image.LANCZOS)
    small = small.quantize(256, dither=Image.Dither.NONE)
    tmp = path.with_suffix(".tmp")
    small.save(tmp, "PNG", optimize=True)
    old, new = path.stat().st_size, tmp.stat().st_size
    os.replace(tmp, path)
    before, after, count = before + old, after + new, count + 1

print(f"{count} figure(s) shrunk, {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB")
