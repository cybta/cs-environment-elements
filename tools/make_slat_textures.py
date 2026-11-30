"""Oak slat panel texture for the modern garden furniture's backs and seats (user, 2026-11-29: "the back as a single
box with just a material", the border thicker than the slats): one picture of SLATS oak slats lying along U, stacked
in V, dark gaps between them, so a whole slatted panel is one box (props/furniture_geom.slat_panel).

Each slat is one board of the oak cladding sheet (core/assets/neighborhood/villa_cladding_diff.jpg: upright boards with
dark joints), turned to lie along U, its edges shaded round; the gaps are the dark behind the slats. The normal map
gives the slats rounded edges and sinks the gaps. Tiles both ways.

    python tools/make_slat_textures.py      (Pillow only)
-> core/assets/neighborhood/oak_slats_diff.jpg, oak_slats_nor.jpg   (1024 x 1024; SLATS slats per tile in V)
"""

import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood")
SRC = os.path.join(DIR, "villa_cladding_diff.jpg")
SIZE = 1024
SLATS = 8                    # per tile (props/furniture_geom.SLATS_PER_TILE)
GAP = 0.18                   # share of a slat's pitch that is gap (7 cm slat, 1.5 cm gap)
GAP_RGB = (34, 24, 16)
EDGE = 6                     # px of rounded edge on each side of a slat


def boards(im):
    """Column ranges of the sheet's boards, found from its dark joints."""
    w, _h = im.size
    vals = list(im.convert("L").resize((w, 1), Image.BOX).getdata())
    med = sorted(vals)[len(vals) // 2]
    out, start = [], None
    for x in range(w + 1):
        if x < w and vals[x] >= med * 0.6:
            start = x if start is None else start
        elif start is not None:
            if x - start > w / 40:
                out.append((start + 8, x - 8))
            start = None
    return out


def profile(pitch, slat):
    """Height across one pitch (row 0 = top of the slat): 1 on the slat, rounded over EDGE px, 0 in the gap."""
    h = []
    for r in range(pitch):
        if r >= slat:
            h.append(0.0)
            continue
        d = min(r, slat - 1 - r)
        h.append(1.0 if d >= EDGE else math.sin(0.5 * math.pi * (d + 0.5) / EDGE))
    return h


def main():
    rng = random.Random(7)
    src = Image.open(SRC).convert("RGB")
    cols = boards(src)
    pitch = SIZE // SLATS
    slat = round(pitch * (1 - GAP))
    h = profile(pitch, slat)
    diff = Image.new("RGB", (SIZE, SIZE), GAP_RGB)
    for k in range(SLATS):
        x0, x1 = rng.choice(cols)
        board = src.crop((x0, 0, x1, src.size[1])).rotate(90, expand=True)     # now lying along U
        if rng.random() < 0.5:
            board = board.transpose(Image.FLIP_LEFT_RIGHT)
        board = board.resize((SIZE, slat), Image.LANCZOS)
        shade = Image.new("L", (SIZE, slat))
        ImageDraw.Draw(shade)
        shade.putdata([round(255 * (0.55 + 0.45 * h[r])) for r in range(slat) for _ in range(SIZE)])
        dark = Image.new("RGB", (SIZE, slat), (0, 0, 0))
        board = Image.composite(board, dark, shade)                               # darker toward the edges
        diff.paste(board, (0, k * pitch))
    diff.save(os.path.join(DIR, "oak_slats_diff.jpg"), quality=90)

    # normal map (OpenGL, +Y up): the slope across the slats tilts the normal in V
    rows = []
    for r in range(pitch):
        dh = (h[(r + 1) % pitch] - h[r - 1]) / 2.0 * 3.0          # down the picture = -V
        nx, ny, nz = 0.0, dh, 1.0
        n = math.sqrt(nx * nx + ny * ny + nz * nz)
        rows.append((128, round(128 + 127 * ny / n), round(128 + 127 * nz / n)))
    nor = Image.new("RGB", (SIZE, SIZE))
    nor.putdata([rows[r % pitch] for r in range(SIZE) for _ in range(SIZE)])
    nor.save(os.path.join(DIR, "oak_slats_nor.jpg"), quality=95)
    print("wrote oak_slats_diff.jpg, oak_slats_nor.jpg in", DIR)


if __name__ == "__main__":
    main()
