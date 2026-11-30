"""The fern's frond as an isolated picture (user, 2026-11-30: "convert this textures to an isolated png"), from the
user's texture set (tools/sources/fern_frond: plants_0005 colour, opacity, OpenGL normal; a single frond on a green
background):

  - alpha from the opacity map (the frond is grey 0.5-0.8 there, the background black), made nearly binary with a
    one-pixel soft edge, for alpha clip at 0.5;
  - the colour outside the frond replaced by the nearest frond colour (grown outwards pixel by pixel, the rest the
    frond's mean), so mip maps and the clip edge never pick up the old green background;
  - the normal map flat outside the frond;
  - cropped round the frond (stem at the bottom, tip at the top) and scaled to 512 x 1024.

    blender -b --factory-startup --python tools/make_fern_textures.py [-- <source dir>]
-> cs_environment_elements/nature/textures/fern/fern_frond_diff.png (RGBA), fern_frond_nor.png
"""

import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "sources", "fern_frond")
OUT = os.path.join(ROOT, "cs_environment_elements", "nature", "textures", "fern")
W, H = 512, 1024
PAD = 6                      # px of margin round the frond in the source


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px                                     # row 0 = the bottom of the picture


def bleed(rgb, mask, steps=48):
    """Grow the colour under `mask` outwards: each step, an empty pixel next to filled ones takes their mean."""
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
    mean = rgb[mask > 0].mean(0)
    rgb[filled == 0] = mean
    return rgb


def save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels[:] = px.ravel()
    img.scale(W, H)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    src = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else SRC
    col = load(os.path.join(src, "plants_0005_color_1k.jpg"))
    op = load(os.path.join(src, "plants_0005_opacity_1k.jpg"))[..., 0]
    nor = load(os.path.join(src, "plants_0005_normal_opengl_1k.png"))
    alpha = np.clip((op - 0.05) / 0.1, 0.0, 1.0)
    solid = (alpha > 0.5).astype(np.float32)
    ys, xs = np.nonzero(solid)
    y0, y1, x0, x1 = ys.min() - PAD, ys.max() + PAD, xs.min() - PAD, xs.max() + PAD
    bw, bh = x1 - x0, y1 - y0                     # widen or heighten to the output's 1:2
    if bw * 2 < bh:
        cx = (x0 + x1) // 2
        x0, x1 = cx - bh // 4, cx - bh // 4 + bh // 2
    else:
        cy = (y0 + y1) // 2
        y0, y1 = cy - bw, cy + bw
    hgt, wid = col.shape[:2]
    y0, x0 = max(0, y0), max(0, x0)
    y1, x1 = min(hgt, y1), min(wid, x1)
    rgb = bleed(col[..., :3].copy(), solid)
    diff = np.dstack((rgb, alpha))
    flat = np.array([0.5, 0.5, 1.0], np.float32)
    n = nor[..., :3] * solid[..., None] + flat * (1 - solid[..., None])
    n = np.dstack((n, np.ones_like(alpha)))
    os.makedirs(OUT, exist_ok=True)
    save(diff[y0:y1, x0:x1].copy(), os.path.join(OUT, "fern_frond_diff.png"))
    save(n[y0:y1, x0:x1].copy(), os.path.join(OUT, "fern_frond_nor.png"))
    print("crop", (x0, y0, x1, y1), "->", OUT)


main()
