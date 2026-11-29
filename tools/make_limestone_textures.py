"""Bake the user's two limestone photos (2026-11-28, tools/sources/) into tiling texture sets in
cs_environment_elements/core/assets/neighborhood/, for facades and the raised podium:

    blender -b --factory-startup --python tools/make_limestone_textures.py

    limestone_fine_*     fine-textured limestone render, one tile = FINE_M metres
    limestone_blocks_*   rock-faced limestone blocks in a random bond, 5 courses per tile; one tile = BLOCKS_M
                         metres (a course ~31 cm high, blocks ~45-90 cm long). The podium's default.

Each: _diff (1024 px; the fine one made seamless by cross-fading its edges, the blocks photo tiles as it is),
_nor (OpenGL, from the shading: joints and pits low) and _rough (pits and joints rougher).
"""

import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_cottage_textures import OUT, normal_map, save  # noqa: E402

N = 1024
FINE_M = 1.0
BLOCKS_M = 1.55
FADE = 0.12                     # of the tile cross-faded across each edge


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[..., :3].copy()


def resize(a, n):
    """Box-filter down to n x n (the photos are 2000 px square)."""
    h, w = a.shape[:2]
    ys = (np.arange(n + 1) * h / n).astype(int)
    xs = (np.arange(n + 1) * w / n).astype(int)
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0), (0, 0))), 0), 1)
    tot = c[ys[1:]][:, xs[1:]] - c[ys[:-1]][:, xs[1:]] - c[ys[1:]][:, xs[:-1]] + c[ys[:-1]][:, xs[:-1]]
    area = np.outer(ys[1:] - ys[:-1], xs[1:] - xs[:-1])[..., None]
    return tot / area


def seam(a):
    """Mean colour jump across the tile's wrap-around edges, against the jump between neighbouring pixels."""
    inner = np.abs(np.diff(a, axis=1)).mean() + np.abs(np.diff(a, axis=0)).mean()
    wrap = np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0] - a[-1]).mean()
    return wrap / max(inner, 1e-6)


def seamless(a, fade=FADE):
    """Hide the wrap-around seam: near each edge the picture gives way to a copy rolled by half a tile, whose
    pixels there come from the middle of the photo (so they run on across the edge); a cosine blend between."""
    n = a.shape[0]
    k = int(n * fade)
    out = a.copy()
    t = np.arange(n, dtype=np.float32)
    d = np.minimum(t, n - 1 - t)                               # pixels from the nearest edge
    w = np.clip(d / k, 0, 1)
    w = 0.5 - 0.5 * np.cos(w * np.pi)                          # 0 at the edge (all rolled copy), 1 inside
    for axis in (0, 1):
        r = np.roll(out, n // 2, axis=axis)
        ww = w[:, None, None] if axis == 0 else w[None, :, None]
        out = out * ww + r * (1 - ww)
    return out


def lum(rgb):
    return rgb @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(x, r):
    k = np.ones(2 * r + 1, np.float32) / (2 * r + 1)
    for axis in (0, 1):
        x = np.apply_along_axis(lambda v: np.convolve(np.concatenate([v[-r:], v, v[:r]]), k, "valid"), axis, x)
    return x


def bake(src, name, strength, joints):
    rgb = resize(load(os.path.join(HERE, "sources", src)), N)
    before = seam(rgb)
    if not joints:                        # (the blocks photo tiles already: its edges run along a mortar joint
        rgb = seamless(rgb)               #  and through whole blocks; a cross-fade would only ghost the joints)
    print(f"{name}: seam ratio {before:.2f} -> {seam(rgb):.2f}")
    save(f"{name}_diff.jpg", rgb)
    L = lum(rgb)
    h = L - blur(L, 24) * (0.6 if joints else 0.85)        # local relief; keep the joints' depth on the blocks
    save(f"{name}_nor.jpg", normal_map(h * strength, 1.0), data=True)
    dark = np.clip((blur(L, 2).mean() - L) * 3.0, 0, 1)
    save(f"{name}_rough.jpg", np.clip(0.78 + 0.2 * dark, 0, 1), data=True)


if __name__ == "__main__":
    bake("limestone_fine.jpg", "limestone_fine", 9.0, joints=False)
    bake("limestone_blocks.jpg", "limestone_blocks", 7.0, joints=True)
