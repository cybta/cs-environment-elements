"""The campfire's atlas for build_campfire.py: props/assets/garden/textures/campfire_atlas_1k.png (1024 x 1024).

  stone    u 0-.5,  v .5-1     field stone: the rocks' cliff photo (nature/textures/rocks/marble_cliff_05), re-toned
                               warm grey; 1 cell = 1.25 m of stone
  soot     u .5-1,  v .5-1     the same stone (another patch) blackened by the fire: the stones' faces to the fire
  ash      u 0-.5,  v 0-.5     the fire bed, round the cell's middle: charcoal in the middle, grey-white ash, fading to
                               bare earth at the edge
  char     u .5-1,  v .25-.5   charred wood: black blocks (alligator cracking) with silvery edges, grime and grey ash,
                               more toward U 1 (the burnt tip: a crumbly white-grey crust); U along the char, V round it
  scorch   u .5-1,  v 0-.25    the bark photo (as on the firewood) toasting brown, a ragged burn line, then char (U .5
                               bark -> U 1 the char cell's start): the bit of log at the flames' edge

Call make(out_dir, rocks_dir).
"""
import math
import os

import numpy as np
import bpy

N = 1024
H = N // 2


def fbm(n, seed, beta=2.0, stretch=(1.0, 1.0), lo=2.0):
    g = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f / stretch[0], f / stretch[1])
    r = np.sqrt(fx ** 2 + fy ** 2)
    r[0, 0] = 1
    amp = 1 / np.maximum(r, lo) ** (beta / 2)
    amp[0, 0] = 0
    x = np.real(np.fft.ifft2(np.fft.fft2(g.standard_normal((n, n))) * amp))
    return (x - x.min()) / (x.max() - x.min())


def sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def col(c):
    return np.array(c, np.float32)[None, None, :]


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


def _load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
    bpy.data.images.remove(img)
    return px


def _stone(photo, x0, y0, seed):
    """A 512 patch of the cliff photo, toned to a warm field stone (its own light and dark)."""
    p = photo[y0:y0 + H, x0:x0 + H]
    lum = p @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    t = (lum - lum.mean()) / (lum.std() * 7.0) + 0.5 + (fbm(H, seed + 7, 2.0) - 0.5) * 0.5
    c = lerp(col((0.24, 0.225, 0.2)), col((0.52, 0.49, 0.44)), np.clip(t, 0, 1))
    c = c * (0.9 + 0.2 * fbm(H, seed + 8, 0.8))[..., None]                            # speckle
    warm = fbm(H, seed, 2.2)
    c = lerp(c, c * col((1.08, 0.97, 0.85)), sm(0.45, 0.8, warm))                    # iron-brown staining
    c = lerp(c, col((0.3, 0.31, 0.22)), sm(0.72, 0.9, fbm(H, seed + 1, 2.0)) * 0.35)   # a little lichen
    return c


def _cells(w, h, nx, ny, seed):
    """F2 - F1 of jittered grid points (wrapping in U): small along the cracks between blocks; and which block."""
    g = np.random.default_rng(seed)
    gx, gy = np.meshgrid((np.arange(nx) + 0.5) / nx, (np.arange(ny) + 0.5) / ny)
    px = (gx + g.uniform(-0.38, 0.38, gx.shape) / nx).ravel()
    py = (gy + g.uniform(-0.38, 0.38, gy.shape) / ny).ravel()
    ys, xs = (np.mgrid[0:h, 0:w] + 0.5)
    xs, ys = xs / w, ys / h
    f1 = np.full((h, w), 9.0, np.float32)
    f2 = np.full((h, w), 9.0, np.float32)
    idx = np.zeros((h, w), np.int32)
    aspect = w / h
    for i, (x, y) in enumerate(zip(px, py)):
        dx = np.abs(xs - x)
        dx = np.minimum(dx, 1 - dx) * aspect
        d = np.sqrt(dx ** 2 + (ys - y) ** 2).astype(np.float32)
        f2 = np.where(d < f1, f1, np.minimum(f2, d))
        idx = np.where(d < f1, i, idx)
        f1 = np.minimum(f1, d)
    return (f2 - f1) * h, idx


def _char(w, h, seed, ashy=True):
    """Charred wood, U along the log (0: where the scorch ends, 1: the burnt tip), V round it: black blocks of
    alligator cracking with silvery edges, grime, grey ash settling on the blocks, more and paler toward the tip,
    which is a crumbly white-grey crust (user, 2026-12-06: "a grunge effect on the end of the charcoal")."""
    crack, block = _cells(w, h, 16, 7, seed)
    shade = np.random.default_rng(seed + 9).uniform(0.6, 1.6, block.max() + 1)[block]      # each block its own
    ys, xs = (np.mgrid[0:h, 0:w] + 0.5)
    t = xs / w
    n = fbm(max(w, h), seed + 1, 1.6)[:h, :w]
    grime = fbm(max(w, h), seed + 3, 0.9)[:h, :w]
    c = col((0.03, 0.028, 0.027)) * (0.6 + 0.8 * n)[..., None] * (0.75 + 0.5 * grime)[..., None] * shade[..., None]
    c = lerp(c, col((0.17, 0.17, 0.175)), sm(5.0, 2.4, crack) * sm(1.2, 3.0, crack) * 0.8)  # silvery block edges
    c = lerp(c, col((0.004, 0.003, 0.003)), sm(2.0, 0.5, crack))                            # the cracks
    if not ashy:
        return c
    blot = fbm(max(w, h), seed + 2, 2.2)[:h, :w]
    on_blocks = sm(0.6, 2.2, crack)                                                          # ash sits on the blocks
    ash = sm(0.66, 0.92, blot + 0.4 * t ** 1.5) * on_blocks
    grey = col((0.2, 0.195, 0.19)) + col((0.2, 0.195, 0.19)) * fbm(max(w, h), seed + 4, 1.2)[:h, :w][..., None]
    c = lerp(c, grey, ash * 0.75)
    tip = sm(0.86, 0.99, t + (blot - 0.5) * 0.14)                                            # the burnt end's crust
    crust = col((0.4, 0.39, 0.375)) * (0.7 + 0.45 * grime)[..., None]
    crust = lerp(crust, col((0.04, 0.036, 0.032)), sm(1.6, 0.5, crack) * 0.9)                # cracks show through
    crust = lerp(crust, c, sm(0.55, 0.3, grime) * 0.6)                                       # black showing in patches
    return lerp(c, crust, tip)


def _ash(seed):
    ys, xs = (np.mgrid[0:H, 0:H] + 0.5) / H
    r = np.hypot(xs - 0.5, ys - 0.5) / 0.5
    n = fbm(H, seed, 1.8)
    c = lerp(col((0.16, 0.155, 0.15)), col((0.38, 0.37, 0.36)), n)
    fleck = fbm(H, seed + 1, 0.9)
    coal = sm(0.48 + 0.3 * r, 0.56 + 0.3 * r, fleck)                                   # charcoal, most in the middle
    c = lerp(c, col((0.035, 0.032, 0.03)), coal)
    c = lerp(c, col((0.09, 0.085, 0.08)), sm(0.6, 0.0, r) * 0.7)                       # the burnt-black middle
    soil = sm(0.72, 0.98, r + (fbm(H, seed + 2, 2.0) - 0.5) * 0.3)
    return lerp(c, col((0.22, 0.17, 0.12)) * (0.8 + 0.4 * n)[..., None], soil)


def _bark(photo, h, w, along=110):
    """The pine bark photo (the firewood's bark) for the scorch cell: rows round the log, columns along it. The logs'
    bark has the photo's width round them and about 0.9 of its height a metre; the scorch band is about 0.1 m long,
    so `along` photo rows are stretched over the cell's width (bilinear)."""
    ph, pw = photo.shape[:2]
    ry = np.linspace(0, pw - 1, h)                      # round the log: the photo's columns
    rx = np.linspace(200, 200 + along, w)               # along the log: a strip of the photo's rows
    y0 = np.floor(ry).astype(int)
    x0 = np.floor(rx).astype(int)
    fy = (ry - y0)[:, None, None]
    fx = (rx - x0)[None, :, None]
    y1, x1 = np.minimum(y0 + 1, pw - 1), np.minimum(x0 + 1, ph - 1)
    tr = np.transpose(photo, (1, 0, 2))                  # [round, along]
    a = tr[y0][:, x0] * (1 - fx) + tr[y0][:, x1] * fx
    b = tr[y1][:, x0] * (1 - fx) + tr[y1][:, x1] * fx
    return a * (1 - fy) + b * fy


def _scorch(bark, char, seed):
    """Bark (U 0) to char (U 1) along the log: a ragged burn line, the bark toasting dark brown ahead of it with a
    rusty-brown rim at its edge, then charcoal (the char cell without ash, so it runs on into the char cell)."""
    h, w = char.shape[:2]
    ys, xs = (np.mgrid[0:h, 0:w] + 0.5)
    t = xs / w
    rag = fbm(w, seed, 1.9)[:h, :] - 0.5
    burn = t + rag * 0.55
    toast = sm(0.0, 0.6, burn)
    c = lerp(bark, bark * col((0.55, 0.42, 0.33)) * 0.5, toast)
    rim = sm(0.38, 0.52, burn) * sm(0.7, 0.55, burn)
    c = lerp(c, col((0.24, 0.1, 0.04)), rim * 0.55)
    return lerp(c, char, sm(0.52, 0.66, burn))


def save(path, arr):
    h, w = arr.shape[:2]
    arr = np.dstack((arr, np.ones((h, w), np.float32)))
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("saved", path)


def make(out, rocks_dir, bark_photo=None):
    bark_photo = bark_photo or os.path.join(os.path.dirname(rocks_dir), "pine_trunk", "pine_bark_diff_1k.jpg")
    photo = _load(os.path.join(rocks_dir, "marble_cliff_05_1k", "marble_cliff_05_diff_1k.jpg"))
    atlas = np.zeros((N, N, 3), np.float32)                # rows = V (0 at the bottom), columns = U
    atlas[H:, :H] = _stone(photo, 256, 256, 3)
    soot = _stone(photo, 512, 0, 5)
    blot = fbm(H, 6, 2.0)
    soot = soot * (0.6 + 0.3 * blot)[..., None]
    atlas[H:, H:] = lerp(soot, col((0.05, 0.045, 0.04)), sm(0.55, 0.9, blot) * 0.45)
    atlas[:H, :H] = _ash(7)
    char = _char(H, H // 2, 8)
    atlas[H // 2:H, H:] = char
    atlas[:H // 2, H:] = _scorch(_bark(_load(bark_photo), H // 2, H), _char(H, H // 2, 8, ashy=False), 10)
    os.makedirs(out, exist_ok=True)
    save(os.path.join(out, "campfire_atlas_1k.png"), atlas)
