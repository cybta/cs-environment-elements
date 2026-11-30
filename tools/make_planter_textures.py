"""Textures of the planters (props/planter.py; user, 2026-11-30: "planters and pots... multiple material for it"), all
tiling both ways, 1024 x 1024:

  planter_concrete    cast concrete without joints: soft clouds, small air holes (1 m; tinted light / dark)
  planter_corten      weathering steel: orange-brown rust, darker blotches, fine pitting (1 m)
  planter_terrazzo    pale cement with marble chips, grey / cream / black / terracotta (0.6 m)
  planter_terracotta  fired clay: faint throwing rings along U, pale lime bloom (0.8 m)

    blender -b --factory-startup --python tools/make_planter_textures.py      (for its numpy)
-> cs_environment_elements/core/assets/neighborhood/planter_<name>_diff / _nor / _rough.jpg
"""

import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood")
N = 1024


def noise(seed, size, beta=2.2, stretch=1.0):
    """Tiling noise, about 0..1 with mean 0.5: features about `size` px and smaller. stretch > 1: longer along U."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f * stretch, indexing="ij")
    r = np.hypot(fx, fy)
    low = 1.0 / size
    amp = 1.0 / np.power(np.maximum(r, low), beta / 2 + 0.5)
    amp *= 1 - np.exp(-(r / low) ** 2)
    amp[0, 0] = 0.0
    spec = np.fft.fft2(rng.standard_normal((N, N))) * amp
    a = np.real(np.fft.ifft2(spec))
    return np.clip(0.5 + a / (a.std() * 5.0), 0.0, 1.0)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + np.array(b) * t[..., None]


def flat(rgb):
    return np.ones((N, N, 3)) * np.array(rgb, float)


def dots(seed, count, r0, r1):
    """Tiling round spots, 1 in their middle, 0 outside (air holes)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((N, N))
    for _ in range(count):
        x, y = rng.integers(0, N, 2)
        r = rng.uniform(r0, r1) * rng.uniform(0.5, 1.0)
        k = int(r) + 2
        g = np.arange(-k, k + 1)
        gy, gx = np.meshgrid(g, g, indexing="ij")
        d = np.hypot(gx, gy * rng.uniform(1.0, 1.4))
        spot = np.clip(r - d + 0.5, 0, 1)
        ix = np.ix_((y + g) % N, (x + g) % N)
        out[ix] = np.maximum(out[ix], spot)
    return out


def normal(h, strength):
    """OpenGL normal map (+Y up) of a height field; row 0 is the top of the picture. strength: px per height unit."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def save(name, kind, rgb, quality=92):
    """`rgb` 0..1 (sRGB values as they are), rows from the top."""
    if rgb.ndim == 2:
        rgb = np.dstack([rgb] * 3)
    img = bpy.data.images.new(f"{name}_{kind}", N, N, alpha=False)
    px = np.ones((N, N, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)[::-1]
    img.pixels.foreach_set(px.ravel())
    img.file_format = "JPEG"
    img.filepath_raw = os.path.join(DIR, f"{name}_{kind}.jpg")
    img.save(quality=quality)
    print("saved", img.filepath_raw)


def concrete():
    clouds, mid, fine = noise(1, 300), noise(2, 60, 1.6), noise(3, 4, 0.6)
    holes = dots(4, 260, 1.2, 4.5)
    v = 0.60 + 0.16 * (clouds - 0.5) + 0.10 * (mid - 0.5) + 0.07 * (fine - 0.5)
    c = np.dstack([v, v * 0.99, v * 0.965])
    c = mix(c, (0.33, 0.325, 0.31), holes * 0.75)
    save("planter_concrete", "diff", c)
    save("planter_concrete", "nor", normal(mid * 1.0 + fine * 0.25 - holes * 1.1, 1.0))
    save("planter_concrete", "rough", np.clip(0.74 + 0.2 * (mid - 0.5) + 0.15 * holes, 0, 1))


def corten():
    big, mid, fine, pit = noise(11, 260), noise(12, 50, 1.7), noise(13, 9, 1.0), noise(14, 4, 0.5)
    c = flat((0.49, 0.26, 0.135))
    c = mix(c, (0.62, 0.34, 0.15), smooth(0.6 * big + 0.4 * mid, 0.48, 0.66))                # orange bloom
    c = mix(c, (0.33, 0.17, 0.105), smooth(0.45 * noise(15, 160) + 0.55 * mid, 0.52, 0.7))   # dark patches
    c = mix(c, (0.71, 0.43, 0.20), smooth(fine, 0.66, 0.86) * 0.6)                           # fresh specks
    c = mix(c, (0.21, 0.12, 0.09), smooth(pit, 0.68, 0.9) * 0.55)                            # pits
    c = c * (1 + 0.16 * (fine[..., None] - 0.5))
    save("planter_corten", "diff", c)
    save("planter_corten", "nor", normal(mid * 0.8 + fine * 0.9 + pit * 0.4, 0.9))
    save("planter_corten", "rough", np.clip(0.82 + 0.2 * (fine - 0.5), 0, 1))


def terrazzo():
    rng = np.random.default_rng(21)
    pts, sizes = [], []
    for _ in range(30000):                                    # chips of mixed sizes, kept apart
        if len(pts) >= 900:
            break
        r = 7 + 27 * rng.random() ** 2.4
        p = rng.random(2) * N
        if pts:
            d = np.abs(np.array(pts) - p)
            d = np.minimum(d, N - d)
            if np.any(np.hypot(d[:, 0], d[:, 1]) < (np.array(sizes) + r) * 0.92):
                continue
        pts.append(p)
        sizes.append(r)
    tones = np.array([(0.47, 0.46, 0.45), (0.80, 0.73, 0.62), (0.17, 0.17, 0.18), (0.64, 0.42, 0.32),
                      (0.94, 0.93, 0.90), (0.60, 0.58, 0.55)])
    clouds, fine = noise(22, 220), noise(23, 4, 0.5)
    v = 0.86 + 0.05 * (clouds - 0.5) + 0.05 * (fine - 0.5)
    c = np.dstack([v, v * 0.985, v * 0.955])
    for (x, y), r in zip(pts, sizes):                         # each chip: a convex polygon
        k = int(r * 1.2) + 2
        g = np.arange(-k, k + 1)
        gy, gx = np.meshgrid(g, g, indexing="ij")
        edge = np.full(gx.shape, -1e9)
        a0 = rng.random() * 6.283
        for i in range(int(rng.integers(5, 8))):
            a = a0 + i * 6.283 / 6 + rng.uniform(-0.25, 0.25)
            edge = np.maximum(edge, gx * np.cos(a) + gy * np.sin(a) - r * rng.uniform(0.62, 0.95))
        m = np.clip(0.5 - edge, 0, 1) * (np.hypot(gx, gy) < r * 1.15)
        tone = tones[rng.integers(len(tones))] * rng.uniform(0.9, 1.08)
        ix = np.ix_((int(y) + g) % N, (int(x) + g) % N)
        c[ix] = mix(c[ix], tone, m)
    c = c * (1 + 0.06 * (fine[..., None] - 0.5))
    save("planter_terrazzo", "diff", c, 94)
    save("planter_terrazzo", "nor", normal(fine, 0.12))
    save("planter_terrazzo", "rough", np.clip(0.38 + 0.12 * (clouds - 0.5), 0, 1))


def terracotta():
    big, mid, fine = noise(31, 260), noise(32, 45, 1.6), noise(33, 4, 0.6)
    rings = noise(34, 14, 1.0, stretch=40.0)                  # throwing rings, long along U
    c = flat((0.67, 0.375, 0.255))
    c = mix(c, (0.72, 0.42, 0.295), smooth(big, 0.4, 0.8))
    c = mix(c, (0.55, 0.28, 0.185), smooth(mid, 0.58, 0.8) * 0.5)
    bloom = smooth(0.6 * noise(35, 200) + 0.4 * mid, 0.5, 0.85)
    c = mix(c, (0.80, 0.60, 0.48), bloom * 0.3)              # lime bloom
    c = c * (1 + 0.10 * (fine[..., None] - 0.5) + 0.09 * (rings[..., None] - 0.5))
    save("planter_terracotta", "diff", c)
    save("planter_terracotta", "nor", normal(rings * 0.7 + mid * 0.5 + fine * 0.25, 0.9))
    save("planter_terracotta", "rough", np.clip(0.86 + 0.12 * (mid - 0.5), 0, 1))


for fn in (concrete, corten, terrazzo, terracotta):
    fn()
