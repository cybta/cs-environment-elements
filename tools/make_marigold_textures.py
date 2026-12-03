"""The plantation marigold's texture from the user's picture (2026-12-03, marigold.png: a pinnate leaf on top, the
flower head from above and from below under it, on a see-through background), packed in one 1024 x 512 sheet:

    top half     leaf (stem left, 512 wide)      | yellow head, above | yellow head, below
    bottom half  the same leaf, mirrored          | orange head, above | orange head, below

The orange heads are the picture's own; the yellow ones are the same turned to marigold yellow. Colours bled out
under the see-through parts (no white fringe). Each head fills 85% of its cell, so the
octagon drawn round it stays inside the cell.

    blender -b --factory-startup --python tools/make_marigold_textures.py [-- path to marigold.png]
"""

import colorsys
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_lettuce_textures import bleed, load, resize, save  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = ARGS[0] if ARGS else r"C:\Users\Cybta\Desktop\ref\marigold\marigold.png"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cs_environment_elements", "props", "textures",
                   "marigold")


HEAD = 0.85                     # a head's width in its cell: room for the octagon round it (plantation_plants.head)


def crop(a, square=False):
    ys, xs = np.nonzero(a[..., 3] > 0.5)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    if square:
        h, w = a.shape[:2]
        n = int(max(h, w) / HEAD)
        sq = np.zeros((n, n, 4), np.float32)
        sq[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = a
        a = sq
    solid = a[..., 3] > 0.8
    solid[1:-1, 1:-1] &= solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    a[..., :3] = bleed(a[..., :3], solid)
    return a


def yellow(a):
    """The orange petals turned yellow: hues 0-45 deg moved toward 48 deg; the green middle left alone."""
    out = a.copy()
    flat = out[..., :3].reshape(-1, 3)
    for i, (r, g, b) in enumerate(flat):
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if h < 0.125 and s > 0.25:
            flat[i] = colorsys.hsv_to_rgb(0.105 + (h - 0.07) * 0.3, s * 0.95, min(1.0, v * 1.06))
    out[..., :3] = flat.reshape(out.shape[:2] + (3,))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    src = load(SRC)                                      # rows bottom-up: the heads low, the leaf high
    h = src.shape[0]
    empty = ~(src[..., 3] > 0.5).any(1)
    split = next(y for y in range(h // 4, h) if empty[y])
    heads, leaf = src[:split], src[split:]
    cols = (heads[..., 3] > 0.5).any(0)
    xs = np.nonzero(cols)[0]
    gap = next(x for x in range(xs.min(), xs.max()) if not cols[x])
    above, below = crop(heads[:, :gap], True), crop(heads[:, gap:], True)
    leaf = resize(crop(leaf), 512, 256)
    above, below = resize(above, 256, 256), resize(below, 256, 256)
    sheet = np.zeros((512, 1024, 4), np.float32)
    sheet[256:, :512] = leaf
    sheet[:256, :512] = leaf[::-1]
    sheet[256:, 512:768], sheet[256:, 768:] = yellow(above), yellow(below)
    sheet[:256, 512:768], sheet[:256, 768:] = above, below
    save(sheet, "marigold_diff.png")
    print("MARIGOLD written to", os.path.abspath(OUT))


if __name__ == "__main__":
    import make_lettuce_textures as mlt
    mlt.OUT = OUT
    main()
