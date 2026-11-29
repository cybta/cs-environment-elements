"""Bake the low-poly modern fence's textures into cs_environment_elements/core/assets/neighborhood/.

    blender -b --factory-startup --python tools/make_fence_textures.py

User, 2026-11-28: the fence is for a game on low-end PCs, so the joints between concrete blocks are
"lines in the material with normals" instead of geometry, and the timber slats run the whole side as
one piece (so their wood has to repeat along them instead of stretching).

    fence_block_*        one architectural-concrete block, 1.2 x 0.6 m (1024 x 512), cut from
                         concrete_wall_008 with the fence's colour grade baked in (C_fence_concrete's
                         HSV: saturation x0.15, value x1.45). A 12 mm shadow joint runs round the
                         tile's edge (half on each side, so tiles meet in one joint): dark in _diff,
                         rough in _rough, bevelled in _nor (OpenGL, green up). The fence maps one
                         block per UV unit (fence_geom: uv="block").
    fence_slat_*_diff    one board of fence.png (plank 6), 10 cm across, made to repeat along its
                         length (cross-faded over the cut), SLAT_REPEAT metres a repeat: _cedar
                         oiled red-brown (as C_fence_cedar's nodes), _weathered silver-grey (as is).
    fence_slat_nor       the board's grain as a normal map (shared).
"""

import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_cottage_textures import OUT, normal_map, save  # noqa: E402

FENCE_PNG = os.path.normpath(os.path.join(OUT, "..", "old-fence", "fence.png"))
BW, BH = 1024, 512              # block tile, px (1.2 x 0.6 m: 0.853 px/mm)
JOINT = 10                      # px, the whole joint (12 mm); half on each tile edge
BEVEL = 2                       # px of sloped wall each side of the joint


def load_px(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def resize(a, h, w):
    """Bilinear resize of (H, W, C)."""
    H, W = a.shape[:2]
    ys = np.linspace(0, H - 1, h)
    xs = np.linspace(0, W - 1, w)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1)
    fy, fx = (ys - y0)[:, None, None], (xs - x0)[None, :, None]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


# --------------------------------------------------------------------------
# Concrete block
# --------------------------------------------------------------------------

def joint_profile():
    """Per pixel: 0 on the block face, 1 at the bottom of the joint (bevelled walls), tile-periodic."""
    def edge(n):
        i = np.arange(n, dtype=np.float32) + 0.5
        d = np.minimum(i, n - i)                     # px from the nearest tile edge
        half = JOINT / 2
        return np.clip((half + BEVEL - d) / BEVEL, 0, 1)
    ex, ey = edge(BW)[None, :], edge(BH)[:, None]
    return np.maximum(ex, ey)


def block():
    src = os.path.join(OUT, "concrete_wall_008_%s.jpg")
    px_m = 1024 / 2.0                                # the scan covers 2 m
    cw, ch = int(1.2 * px_m), int(0.6 * px_m)
    x0, y0 = 140, 300                                # tie holes in; the scan's faint formwork seams (every
                                                     # 0.5 m) fall mid-block, not beside a joint
    maps = {}
    for kind in ("diff", "nor", "rough"):
        a = load_px(src % kind)[y0:y0 + ch, x0:x0 + cw, :3]
        maps[kind] = resize(a, BH, BW)
    j = joint_profile()
    # colour: C_fence_concrete's HSV node in linear light (S x0.15, V x1.45), then the joint's shadow
    lin = to_lin(maps["diff"])
    v = lin.max(axis=2, keepdims=True)
    lin = (v - (v - lin) * 0.15) * 1.45
    shade = 1.0 - 0.82 * j[..., None]
    save("fence_block_diff.jpg", to_srgb(lin * shade))
    rough = np.clip(maps["rough"] * (1 - j[..., None]) + 0.97 * j[..., None], 0, 1)
    save("fence_block_rough.jpg", rough, data=True)
    # normals: the scan's, plus the joint's walls (whiteout blend)
    groove = normal_map(-j * 3.0, 1.0) * 2 - 1
    base = maps["nor"] * 2 - 1
    n = np.stack([base[..., 0] + groove[..., 0], base[..., 1] + groove[..., 1], base[..., 2] * groove[..., 2]], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    save("fence_block_nor.jpg", n * 0.5 + 0.5, data=True)


# --------------------------------------------------------------------------
# Timber slat
# --------------------------------------------------------------------------

PLANK = (821, 965, 16, 2577)    # fence_geom._STRIPS_PX[5]: rows from the top, solid columns
INSET_Y, INSET_X = 9, 40
FADE = 240                      # px cross-faded over the cut
SW, SH = 2048, 128


def slat():
    a = load_px(FENCE_PNG)
    H = a.shape[0]
    r0, r1, c0, c1 = PLANK
    rows = slice(H - (r1 - INSET_Y), H - (r0 + INSET_Y))      # pixels are stored bottom-up
    crop = a[rows, c0 + INSET_X:c1 - INSET_X, :3]
    n = crop.shape[1]
    w = np.linspace(0, 1, FADE, dtype=np.float32)[None, :, None]
    loop = crop[:, :n - FADE].copy()
    loop[:, :FADE] = crop[:, :FADE] * w + crop[:, n - FADE:] * (1 - w)
    repeat = loop.shape[1] / loop.shape[0] * 0.1
    print("slat repeat: %.3f m" % repeat)
    tile = resize(loop, SH, SW)
    save("fence_slat_weathered_diff.png", tile)
    lin = to_lin(tile)
    v = lin.max(axis=2, keepdims=True)
    lin = (v - (v - lin) * 0.35) * np.array([0.95, 0.55, 0.32], np.float32)   # C_fence_cedar's nodes
    save("fence_slat_cedar_diff.png", to_srgb(lin))
    lum = tile @ np.array([0.299, 0.587, 0.114], np.float32)
    save("fence_slat_nor.png", normal_map(lum * 6.0, 1.0), data=True)


if __name__ == "__main__":
    block()
    slat()
