"""The plantation lettuce's texture from the user's two leaf pictures (2026-12-03): both leaves stem-left in one
512 x 512 sheet (leaf 1 in the top half, leaf 2 in the bottom half), each cropped to its outline and stretched over
its half, the colours bled out under the see-through parts (no white fringe), the normal maps packed the same way.

    blender -b --factory-startup --python tools/make_lettuce_textures.py [-- folder with lettuce1.png, ...]
"""

import os
import sys

import bpy
import numpy as np

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = ARGS[0] if ARGS else r"C:\Users\Cybta\Desktop\ref\lettuce"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cs_environment_elements", "props", "textures",
                   "lettuce")
W, H = 512, 256                  # one leaf's cell


def load(path, data=False):
    img = bpy.data.images.load(path)
    if data:
        img.colorspace_settings.name = "Non-Color"
    a = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)     # rows bottom-up
    bpy.data.images.remove(img)
    return a


def resize(a, w, h):
    """Through a Blender image's own scaling."""
    img = bpy.data.images.new("tmp", a.shape[1], a.shape[0], alpha=True, float_buffer=True)
    img.pixels[:] = a.ravel()
    img.scale(w, h)
    out = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return out


def bleed(rgb, solid, steps=48):
    """Grow the leaf's colours outward over the see-through pixels."""
    rgb, solid = rgb.copy(), solid.copy()
    for _ in range(steps):
        acc, n = np.zeros_like(rgb), np.zeros(solid.shape, np.float32)
        for axis, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(solid, s, axis)
            acc += np.roll(rgb, s, axis) * m[..., None]
            n += m
        new = ~solid & (n > 0)
        rgb[new] = acc[new] / n[new][:, None]
        solid |= new
    rgb[~solid] = rgb[solid].mean(axis=0)
    return rgb


def save(a, name, data=False):
    img = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True)
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels[:] = np.clip(a, 0, 1).ravel()
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = "PNG"
    img.save()


def main():
    os.makedirs(OUT, exist_ok=True)
    diff, nor = np.zeros((2 * H, W, 4), np.float32), np.ones((2 * H, W, 4), np.float32)
    for i, flip in ((1, True), (2, False)):             # leaf 1 is pictured stem-right
        d = load(os.path.join(SRC, f"lettuce{i}.png"))
        n = load(os.path.join(SRC, f"lettuce{i}-normal.png"), data=True)
        if n.shape != d.shape:
            n = resize(n, d.shape[1], d.shape[0])
        ys, xs = np.nonzero(d[..., 3] > 0.5)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        d, n = d[y0:y1, x0:x1].copy(), n[y0:y1, x0:x1].copy()
        solid = d[..., 3] > 0.8
        solid[1:-1, 1:-1] &= solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
        d[..., :3] = bleed(d[..., :3], solid)
        if flip:
            d, n = d[:, ::-1].copy(), n[:, ::-1].copy()
            n[..., 0] = 1.0 - n[..., 0]                  # mirrored: the normals' X turns round too
        n[..., 3] = 1.0
        rows = slice(H, 2 * H) if i == 1 else slice(0, H)   # bottom-up: leaf 1 in the top half
        diff[rows] = resize(d, W, H)
        nor[rows] = resize(n, W, H)
    save(diff, "lettuce_leaves_diff.png")
    save(nor, "lettuce_leaves_nor.png", data=True)
    print("LETTUCE written to", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
