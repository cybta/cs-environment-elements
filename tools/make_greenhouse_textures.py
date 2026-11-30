"""Textures for the greenhouses (props/plantation, after the user's pictures of 2026-11-29: a gable greenhouse in
twin-wall polycarbonate with solar panels on its roof, a glass lean-to):

  polycarbonate_diff.png   512 x 512 RGBA, 0.5 m square: milky twin-wall sheet, its ribs running up the picture
                           (along V, so up a wall and down the roof) every 16 px (1.6 cm), soft so they do not
                           shimmer; alpha 0.4 between the ribs, more on them. Tiles both ways.
  solar_panel_diff.jpg     512 x 856, ONE whole 60-cell panel (6 x 10 cells, 0.99 x 1.65 m) mapped 0..1 on its face:
                           dark blue cells with silver busbars and faint fingers, the white backsheet between them.

    python tools/make_greenhouse_textures.py      (Pillow only)
-> cs_environment_elements/core/assets/neighborhood/
"""

import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood")
BACKSHEET = (196, 200, 206)


def _clamp(v):
    return max(0, min(255, int(round(v))))


def polycarbonate(size=512, pitch=16):
    rng = random.Random(3)
    waves = [(rng.uniform(0.2, 0.5), k, rng.uniform(0, 6.3)) for k in (3, 7, 11)]   # tiling streaks across U
    cols = []
    for x in range(size):
        d = abs(((x + pitch / 2) % pitch) - pitch / 2)          # px from the nearest rib
        rib = math.exp(-(d / 1.3) ** 2)                         # soft 2-3 px line
        streak = sum(a * math.sin(2 * math.pi * k * x / size + p) for a, k, p in waves) / 1.2
        cols.append((rib, streak))
    im = Image.new("RGBA", (size, size))
    px = im.load()
    for y in range(size):
        for x in range(size):
            rib, streak = cols[x]
            g = rng.gauss(0, 2.0)
            px[x, y] = (_clamp(226 + 22 * rib + 4 * streak + g), _clamp(233 + 22 * rib + 4 * streak + g),
                        _clamp(230 + 22 * rib + 4 * streak + g), _clamp(255 * (0.40 + 0.22 * rib + 0.02 * streak)))
    im.save(os.path.join(DIR, "polycarbonate_diff.png"))


def solar(w=512, h=856, n_cols=6, n_rows=10):
    rng = random.Random(9)
    im = Image.new("RGB", (w, h), BACKSHEET)
    px = im.load()
    margin, gap, cut = 10, 4, 6
    cw = (w - 2 * margin - (n_cols - 1) * gap) / n_cols
    ch = (h - 2 * margin - (n_rows - 1) * gap) / n_rows
    for r in range(n_rows):
        for c in range(n_cols):
            x0, y0 = int(round(margin + c * (cw + gap))), int(round(margin + r * (ch + gap)))
            x1, y1 = int(round(x0 + cw)), int(round(y0 + ch))
            tone = rng.uniform(-6, 6)
            bars = {x0 + int(round(k * (x1 - x0) / 4)) for k in (1, 2, 3)}     # three silver busbars per cell
            for y in range(y0, y1):
                shade = 6 * (y - y0) / (y1 - y0) - 3                          # a slight sheen down the cell
                finger = (y - y0) % 6 == 0                                     # fine horizontal fingers
                for x in range(x0, x1):
                    # pseudo-square mono cells: corners cut off, showing the backsheet
                    dx, dy = min(x - x0, x1 - 1 - x), min(y - y0, y1 - 1 - y)
                    if dx + dy < cut:
                        continue
                    if x in bars:
                        px[x, y] = (150, 155, 166)
                        continue
                    n = rng.gauss(0, 1.5)
                    f = 1 if finger else 0
                    px[x, y] = (_clamp(22 + tone + shade + 14 * f + n), _clamp(34 + tone + shade + 16 * f + n),
                                _clamp(78 + 1.5 * tone + 2 * shade + 22 * f + n))
    ImageDraw.Draw(im)
    im.save(os.path.join(DIR, "solar_panel_diff.jpg"), quality=92)


if __name__ == "__main__":
    polycarbonate()
    solar()
    print("wrote polycarbonate_diff.png, solar_panel_diff.jpg to", DIR)
