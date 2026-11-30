"""Texture of the rock-style garden path (props/garden_path.py; user, 2026-11-30, ref "rock style path.webp"):

  path_rock    split sandstone: flat chipped plates with low ledges, grey-beige with ochre patches. Tiles both ways,
               1024 x 1024 for 1.5 m

    blender -b --factory-startup --python tools/make_path_textures.py      (for its numpy)
-> cs_environment_elements/core/assets/neighborhood/path_rock_diff / _nor / _rough.jpg
"""

import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood")
N = 1024


def noise(seed, size, beta=2.2, stretch=1.0):
    """Tiling noise, 0..1 with mean 0.5: features about `size` px and smaller."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f * stretch, indexing="ij")
    r = np.hypot(fx, fy)
    low = 1.0 / size
    amp = 1.0 / np.power(np.maximum(r, low), beta / 2 + 0.5)
    amp *= 1 - np.exp(-(r / low) ** 2)
    amp[0, 0] = 0.0
    a = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp))
    return np.clip(0.5 + a / (a.std() * 5.0), 0.0, 1.0)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blur(a, px):
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing="ij")
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * px) ** 2 * (fx ** 2 + fy ** 2))))


def facets(seed, count, warp):
    """Broken planes: every cell of a tiling Voronoi pattern is a tilted plane of its own, edges warped."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N].astype(float)
    x = x + (noise(seed + 1, 140) - 0.5) * warp
    y = y + (noise(seed + 2, 140) - 0.5) * warp
    best, out = np.full((N, N), 1e9), np.zeros((N, N))
    for px, py in rng.random((count, 2)) * N:
        dx, dy = (x - px + N / 2) % N - N / 2, (y - py + N / 2) % N - N / 2
        d = dx * dx + dy * dy
        g, c = rng.normal(0, 0.055, 2), rng.normal(0, 4.5)
        near = d < best
        out[near] = (dx * g[0] + dy * g[1] + c)[near]
        best = np.minimum(best, d)
    return out


def save(kind, a):
    rgba = np.ones((N, N, 4), np.float32)
    rgba[..., :3] = a if a.ndim == 3 else a[..., None]
    img = bpy.data.images.new(kind, N, N)
    img.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
    img.filepath_raw = os.path.join(DIR, f"path_rock_{kind}.jpg")
    img.file_format = "JPEG"
    img.save()


def main():
    plates = blur(facets(5, 26, 170), 1.3)
    chips = blur(facets(17, 130, 90), 1.0) * 0.28
    t = noise(31, 300, 2.6, 0.6) * 7                        # bedding: a few low ledges
    ledge = (np.floor(t) + smooth(t % 1.0, 0.80, 1.0)) * 4.0
    fine = (noise(41, 30, 1.6) - 0.5) * 7 + (noise(43, 5, 0.8) - 0.5) * 2.2
    h = plates + chips + ledge + fine

    cav = h - blur(h, 7)                                    # + = raised edge, - = crevice
    broad = noise(51, 260) - 0.5
    col = np.ones((N, N, 3)) * np.array([0.625, 0.60, 0.55])
    col *= (1 + 0.42 * broad + 0.30 * (noise(53, 24, 1.4) - 0.5) + 0.22 * (noise(55, 4, 0.6) - 0.5))[..., None]
    ochre = smooth(noise(61, 190), 0.56, 0.78) * smooth(noise(63, 40), 0.30, 0.62)
    col = col * (1 - 0.62 * ochre[..., None]) + np.array([0.66, 0.555, 0.35]) * 0.62 * ochre[..., None]
    cool = smooth(noise(65, 170), 0.58, 0.80)
    col = col * (1 - 0.5 * cool[..., None]) + np.array([0.52, 0.525, 0.53]) * 0.5 * cool[..., None]
    col *= (1 - 0.42 * smooth(-cav, 0.8, 6.0) + 0.16 * smooth(cav, 0.8, 5.0))[..., None]

    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    nor = np.dstack([-dx * 0.75, -dy * 0.75, np.ones_like(h)])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    save("diff", col)
    save("nor", nor * 0.5 + 0.5)
    save("rough", np.clip(0.84 + 0.10 * smooth(-cav, 0, 5) - 0.10 * smooth(cav, 0, 5), 0, 1))
    print("path_rock written")


if __name__ == "__main__":
    main()
