"""Generated pictures + materials for the code-built old room pieces (room_pieces.py).

Made once with numpy (no picture files needed in the add-on beforehand) into interior/assets/old/textures/:
  quilt_patchwork_diff_1k.jpg   faded patchwork squares (plain, checks, stripes, dots), stitched seams; 1.2 m a tile
  linen_worn_diff_512.jpg       off-white sheet / pillow linen, weave + yellowed stains
  rag_rug_diff_1k.jpg           braided rag-rug bands across V (a band per ring of an oval rug)
  painting_landscape_512.jpg    a small dim oil landscape for a picture frame
Materials (Principled + those pictures; the plaid sofa's fabric normal map for the cloth): OldQuilt, OldLinen,
OldRagRug, OldPainting. Rerun make_all(force=True) to draw them again.
"""
import os

import numpy as np

import room_kit as kit

QUILT_COLOURS = [(0.62, 0.36, 0.34), (0.42, 0.50, 0.60), (0.74, 0.62, 0.36), (0.50, 0.56, 0.42),
                 (0.82, 0.78, 0.66), (0.55, 0.26, 0.20), (0.26, 0.30, 0.42), (0.47, 0.36, 0.28),
                 (0.70, 0.52, 0.55), (0.36, 0.45, 0.40)]
RUG_COLOURS = [(0.52, 0.20, 0.16), (0.30, 0.34, 0.46), (0.62, 0.52, 0.30), (0.36, 0.40, 0.28),
               (0.70, 0.64, 0.52), (0.24, 0.20, 0.17), (0.55, 0.36, 0.40), (0.40, 0.48, 0.52)]


def _path(name):
    return os.path.join(kit.OLD_TEX, name)


def quilt(path, size=1024, n=8, seed=3):
    rng = np.random.default_rng(seed)
    s = size // n
    img = np.zeros((size, size, 3), np.float32)
    y, x = np.mgrid[0:s, 0:s]
    for i in range(n):
        for j in range(n):
            c = np.array(QUILT_COLOURS[rng.integers(len(QUILT_COLOURS))])
            c2 = np.array(QUILT_COLOURS[rng.integers(len(QUILT_COLOURS))])
            kind = rng.integers(5)
            if kind == 1:                                     # checks
                m = (((x // 16) + (y // 16)) % 2)[..., None]
            elif kind == 2:                                   # stripes
                m = ((x // 10) % 2)[..., None]
            elif kind == 3:                                   # dots
                m = ((((x % 22) - 11) ** 2 + ((y % 22) - 11) ** 2) < 20)[..., None]
            else:                                             # plain
                m = np.zeros((s, s, 1))
            tile = c * (1 - m * 0.55) + c2 * m * 0.55
            img[i * s:(i + 1) * s, j * s:(j + 1) * s] = tile
    yy, xx = np.mgrid[0:size, 0:size]
    seam = (np.minimum(xx % s, s - 1 - xx % s) < 2) | (np.minimum(yy % s, s - 1 - yy % s) < 2)
    stitch = ((np.minimum(xx % s, s - 1 - xx % s) == 5) & ((yy // 6) % 2 == 0)) | \
             ((np.minimum(yy % s, s - 1 - yy % s) == 5) & ((xx // 6) % 2 == 0))
    img[seam] *= 0.55
    img[stitch] = img[stitch] * 0.5 + 0.42
    fade = kit.noise2(size, size, 4, rng)[..., None]
    img = img * (0.82 + 0.25 * fade) * (0.92 + 0.08 * kit.weave(size, size, 4)[..., None])
    img = img * 0.85 + 0.12 * np.array((0.8, 0.75, 0.62))        # washed out
    return kit.save_rgb(img, path)


def linen(path, size=512, seed=5):
    rng = np.random.default_rng(seed)
    base = np.array((0.86, 0.83, 0.75), np.float32)
    w = kit.weave(size, size, 3)[..., None]
    n = kit.noise2(size, size, 3, rng)[..., None]
    stain = np.clip((kit.noise2(size, size, 5, rng) - 0.62) * 4, 0, 1)[..., None]
    img = base * (0.93 + 0.1 * w) * (0.95 + 0.08 * n)
    img = img * (1 - stain * 0.18) + stain * 0.18 * np.array((0.72, 0.6, 0.38))
    return kit.save_rgb(img, path)


def rag_rug(path, size=1024, bands=24, seed=7):
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    h = size // bands
    yy, xx = np.mgrid[0:h, 0:size]
    for b in range(bands):
        cols = [np.array(RUG_COLOURS[rng.integers(len(RUG_COLOURS))]) for _ in range(2)]
        d = 1 if b % 2 else -1                                  # braids lean either way
        strand = ((xx + d * yy * 1.4) // 9 % 2)[..., None]
        shade = 0.72 + 0.28 * np.sin(np.pi * (yy + 0.5) / h)[..., None]          # round braid
        twist = 0.85 + 0.15 * np.sin((xx + d * yy * 1.4) * np.pi / 9)[..., None]
        img[b * h:(b + 1) * h] = (cols[0] * strand + cols[1] * (1 - strand)) * shade * twist
    n = kit.noise2(size, size, 6, rng)[..., None]
    img = img * (0.85 + 0.25 * n)
    return kit.save_rgb(img, path)


def painting(path, size=512, seed=11):
    """A dim, varnished landscape: sky, far hills, a field, a dark tree line."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size] / size
    sky = np.array((0.55, 0.62, 0.66)) * (1 - yy[..., None] * 0.4) + np.array((0.75, 0.62, 0.45)) * yy[..., None] * 0.4
    img = sky.astype(np.float32)
    n = kit.noise2(size, size, 3, rng)
    hills = 0.45 + 0.08 * np.sin(xx * 7 + 1) + 0.05 * n
    img[yy > hills] = (np.array((0.32, 0.40, 0.36)) * (0.8 + 0.3 * n[..., None]))[yy > hills]
    field = 0.62 + 0.04 * np.sin(xx * 4)
    img[yy > field] = (np.array((0.52, 0.46, 0.25)) * (0.75 + 0.4 * n[..., None]))[yy > field]
    trees = (yy > 0.5 + 0.06 * np.sin(xx * 23) * np.sin(xx * 5)) & (yy < 0.64) & (np.abs(xx - 0.3) < 0.22)
    img[trees] = np.array((0.16, 0.2, 0.14)) * 1.0
    clouds = np.clip((kit.noise2(size, size, 4, rng) - 0.5) * 3, 0, 1)[..., None] * (yy < 0.4)[..., None]
    img = img * (1 - clouds * 0.4) + clouds * 0.4 * np.array((0.82, 0.8, 0.74))
    strokes = kit.noise2(size, size, 40, rng, 1)[..., None]
    img = img * (0.9 + 0.2 * strokes)
    img = img * np.array((0.88, 0.8, 0.62)) * 0.9            # yellowed varnish
    return kit.save_rgb(img, path)


FILES = {"quilt": ("quilt_patchwork_diff_1k.jpg", quilt), "linen": ("linen_worn_diff_512.jpg", linen),
         "rug": ("rag_rug_diff_1k.jpg", rag_rug), "painting": ("painting_landscape_512.jpg", painting)}


def make_all(force=False):
    for name, fn in FILES.values():
        p = _path(name)
        if force or not os.path.exists(p):
            fn(p)


def materials():
    """The fabric / picture materials (made once, reused by name)."""
    make_all()
    nor = _path("fabric_plaid_worn_nor_gl_1k.png")
    nor = nor if os.path.exists(nor) else None
    return {
        "quilt": kit.textured("OldQuilt", _path(FILES["quilt"][0]), nor=nor, rough_value=0.9),
        "linen": kit.textured("OldLinen", _path(FILES["linen"][0]), nor=nor, rough_value=0.85),
        "rug": kit.textured("OldRagRug", _path(FILES["rug"][0]), rough_value=0.95),
        "painting": kit.textured("OldPainting", _path(FILES["painting"][0]), rough_value=0.45),
    }
