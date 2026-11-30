"""The grass tuft's blades (user, 2026-11-30: "can we use this texture for the grass blades"), from the user's atlas
(tools/sources/grass/grass_blades_src.png: 14 single blades standing side by side on transparency, light and dark
greens and a few dry brown ones):

  - each blade found from the alpha: columns with enough solid pixels make one blade (a few stray specks don't),
    then its rows; -> its UV rectangle (Blender's v, 0 at the bottom: the blade's base at v0, its tip at v1);
  - green or dry by its mean colour (kind());
  - the colour of each blade's rim (the scan's white fringe, 2 px) and of everything outside replaced by the nearest
    colour from inside the blade (grown outwards, as tools/make_fern_textures), so neither the alpha clip nor the
    mip maps show a light outline.

    blender -b --factory-startup --python tools/make_grass_textures.py
-> cs_environment_elements/nature/textures/grass/grass_blades_diff.png (RGBA 1024), grass_blades.json
   (nature/grass.py maps one blade onto each of the tuft's kites)
"""

import json
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "sources", "grass", "grass_blades_src.png")
OUT = os.path.join(ROOT, "cs_environment_elements", "nature", "textures", "grass")
MIN_COL = 15                 # solid pixels a column needs to belong to a blade
MIN_W, MIN_H = 8, 100        # px: smaller pieces are specks


def load(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "sRGB"
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)        # row 0 = the bottom
    bpy.data.images.remove(img)
    return px


def runs(flags, min_len):
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - start >= min_len:
                out.append((start, i))
            start = None
    return out


def bleed(rgb, mask, steps=40):
    rgb = rgb * mask[..., None]
    filled = mask.copy()
    for _ in range(steps):
        acc = np.zeros_like(rgb)
        cnt = np.zeros_like(filled)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            acc += np.roll(np.roll(rgb, dy, 0), dx, 1)
            cnt += np.roll(np.roll(filled, dy, 0), dx, 1)
        grow = (filled == 0) & (cnt > 0)
        rgb[grow] = acc[grow] / cnt[grow][:, None]
        filled[grow] = 1.0
        if filled.all():
            break
    rgb[filled == 0] = rgb[mask > 0].mean(0)
    return rgb


def kind(r, g, b):
    """Dry: green hardly stronger than red (olive, yellow-brown) or a washed-out colour (grey-brown)."""
    sat = (max(r, g, b) - min(r, g, b)) / max(r, g, b, 1e-6)
    return "dry" if g < r * 1.2 or sat < 0.4 else "green"


def main():
    px = load(SRC)
    h, w = px.shape[:2]
    alpha = px[..., 3]
    solid = alpha > 0.5
    blades = []
    for x0, x1 in runs(solid.sum(0) >= MIN_COL, MIN_W):
        rows = runs(solid[:, x0:x1].sum(1) >= 2, MIN_H)
        if not rows:
            continue
        y0, y1 = max(rows, key=lambda r: r[1] - r[0])                  # the blade, not a speck above it
        part = px[y0:y1, x0:x1]
        m = part[..., 3] > 0.5
        r, g, b = (part[..., c][m].mean() for c in range(3))
        blades.append(dict(u0=round(x0 / w, 5), u1=round(x1 / w, 5), v0=round(y0 / h, 5), v1=round(y1 / h, 5),
                           width=x1 - x0, length=y1 - y0, kind=kind(r, g, b),
                           colour=[round(float(r), 3), round(float(g), 3), round(float(b), 3)]))
    os.makedirs(OUT, exist_ok=True)
    core = solid & (alpha > 0.95)                  # colour only from inside the blades: their rims are scan-white
    for _ in range(2):
        core = core & np.roll(core, 1, 0) & np.roll(core, -1, 0) & np.roll(core, 1, 1) & np.roll(core, -1, 1)
    rgb = bleed(px[..., :3].copy(), core.astype(np.float32))
    img = bpy.data.images.new("grass_blades_diff", w, h, alpha=True)
    img.pixels[:] = np.dstack((rgb, alpha)).ravel()
    img.filepath_raw = os.path.join(OUT, "grass_blades_diff.png")
    img.file_format = "PNG"
    img.save()
    with open(os.path.join(OUT, "grass_blades.json"), "w") as f:
        json.dump(dict(source="tools/sources/grass/grass_blades_src.png", size=[w, h], blades=blades), f, indent=1)
    for b in blades:
        print("blade", b["kind"], b["width"], "x", b["length"], b["colour"])


main()
