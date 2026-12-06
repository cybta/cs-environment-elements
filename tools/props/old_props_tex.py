"""Procedural textures for build_old_props.py (old-neighbourhood sacks, oil drums, trash cans).

All maps are 1k JPEGs, tileable in U (round the prop). Values are written as sRGB like the other prop scripts.
  sack_burlap_diff / _nor        plain-weave hessian, 8 px threads (0.5 m per tile: ~4 mm threads), stains
  drum_paint_<colour>_diff, drum_paint_rough / _nor     painted steel peeling to rust: U = once round (1.84 m),
                                 V = height in metres (wear at the foot and the top chime; 0.2..0.8 is kept free of
                                 height bands, the lids are mapped there)
  drum_rust_diff, drum_burnt_diff, drum_rust_rough / _nor    all rust (a few ghosts of old paint); burnt: soot
  can_<galv|rust>_diff / _rough / _metal / _nor          galvanised trash can: 24 vertical flutes (V 0.085..0.535),
                                 spangle, grime; rust: patches gone orange-brown. V = height in metres; the lids are
                                 mapped in the strip V 0.72..0.99, which has no flutes and no height gradient.
Call make_all(out_dir).
"""
import math
import os

import numpy as np
import bpy

N = 1024
OUT = ""


# ------------------------------------------------------------------ helpers
def fbm(seed, beta=2.0, stretch=1.0, lo=2.0):
    """Tileable fractal noise 0..1; stretch > 1 gives streaks along V."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(N) * N
    fx, fy = np.meshgrid(f / stretch, f)
    r = np.sqrt(fx ** 2 + fy ** 2)
    r[0, 0] = 1
    amp = 1 / np.maximum(r, lo) ** (beta / 2)
    amp[0, 0] = 0
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp))
    return (n - n.min()) / (n.max() - n.min())


def blur(a, sigma):
    fy, fx = np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))))


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


def col(c):
    return np.array(c, dtype=np.float32)[None, None, :]


def normal_from(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    n = np.dstack((-dx, -dy, np.ones_like(h)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def save(name, arr):
    arr = np.clip(arr, 0, 1)
    if arr.ndim == 2:
        arr = np.dstack([arr] * 3)
    img = bpy.data.images.new(name, N, N, alpha=False)
    img.pixels.foreach_set(np.dstack((arr, np.ones((N, N)))).astype(np.float32).ravel())
    img.file_format = "JPEG"
    img.filepath_raw = os.path.join(OUT, name)
    img.save(filepath=os.path.join(OUT, name), quality=90)
    bpy.data.images.remove(img)
    print("saved", name)


def cells(seed, n=64):
    """Tileable Voronoi cells: a random 0..1 tone per cell (galvanised spangle)."""
    rng = np.random.default_rng(seed)
    jit, tone = rng.random((n, n, 2)), rng.random((n, n))
    c = N / n
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
    ci, cj = (X // c).astype(int), (Y // c).astype(int)
    best, out = np.full((N, N), 1e9, np.float32), np.zeros((N, N), np.float32)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = ci + di, cj + dj
            wi, wj = i % n, j % n
            px, py = (i + jit[wj, wi, 0]) * c, (j + jit[wj, wi, 1]) * c
            d = (px - X) ** 2 + (py - Y) ** 2
            m = d < best
            best[m], out[m] = d[m], tone[wj, wi][m]
    return out


def vgrid():
    """V of every pixel (row 0 = V 0 = the floor)."""
    return (np.arange(N, dtype=np.float32) / N)[:, None] * np.ones((1, N), np.float32)


def ugrid():
    return (np.arange(N, dtype=np.float32) / N)[None, :] * np.ones((N, 1), np.float32)


# ------------------------------------------------------------------ burlap
def burlap():
    p = 8                                         # thread pitch in pixels (divides N: tiles)
    nt = N // p
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
    xx = X + (fbm(41, 2.8) - 0.5) * 6.0           # threads wander a little
    yy = Y + (fbm(42, 2.8) - 0.5) * 6.0
    rng = np.random.default_rng(43)
    ww, wf = rng.uniform(0.55, 0.92, nt), rng.uniform(0.55, 0.92, nt)
    tw, tf = rng.uniform(0.95, 1.05, nt), rng.uniform(0.95, 1.05, nt)
    i = np.floor(xx / p).astype(int) % nt
    j = np.floor(yy / p).astype(int) % nt
    fx, fy = (xx / p) % 1, (yy / p) % 1

    def prof(f, w):
        return np.sqrt(np.clip(1 - ((f - 0.5) / (w / 2)) ** 2, 0, 1))
    hw = prof(fx, ww[i]) * (0.55 + 0.45 * np.cos(math.pi * (yy / p - 0.5) + math.pi * i))
    hf = prof(fy, wf[j]) * (0.55 + 0.45 * np.cos(math.pi * (xx / p - 0.5) + math.pi * j + math.pi))
    h = np.maximum(hw, hf)
    top_w = hw >= hf
    fib = np.where(top_w, fbm(44, 1.4, stretch=8.0), fbm(45, 1.4, stretch=8.0).T)
    tone = np.where(top_w, tw[i], tf[j])
    thread = col((0.55, 0.46, 0.33)) * (tone * (0.74 + 0.42 * fib) * (0.78 + 0.22 * h))[..., None]
    d = lerp(col((0.30, 0.25, 0.18)), thread, smooth(0.02, 0.3, h))        # gaps: the dark filling shows
    stain = smooth(0.58, 0.78, fbm(46, 2.4, lo=3))
    fade = smooth(0.62, 0.85, fbm(47, 2.2, lo=3))
    d = lerp(d, d * col((0.66, 0.6, 0.52)), stain * 0.45)
    d = lerp(d, col((0.46, 0.43, 0.38)) * (0.8 + 0.2 * h)[..., None], smooth(0.4, 0.8, fbm(49, 2.0, lo=2)) * 0.25)
    d = lerp(d, col((0.70, 0.62, 0.47)) * (0.7 + 0.3 * h)[..., None], fade * 0.35 * (1 - stain))
    specks = smooth(0.86, 0.93, fbm(48, 0.6))
    d = lerp(d, col((0.20, 0.16, 0.11)), specks * 0.6)
    save("sack_burlap_diff_1k.jpg", d)
    save("sack_burlap_nor_gl_1k.jpg", normal_from(h + fib * 0.12, 2.2))


# ------------------------------------------------------------------ oil drums
DRUM_PAINT = {"blue": (0.10, 0.22, 0.42), "red": (0.50, 0.09, 0.06), "green": (0.16, 0.27, 0.14)}


def rust_colour(seed):
    a, b = fbm(seed, 2.0), fbm(seed + 1, 1.2)
    c = lerp(col((0.22, 0.10, 0.05)), col((0.52, 0.26, 0.09)), smooth(0.3, 0.75, a))
    return c * (0.75 + 0.4 * b)[..., None], a


def drum_maps():
    v = vgrid()
    foot, rim = smooth(0.14, 0.0, v), smooth(0.80, 0.88, v)
    patch, grain = fbm(52, 1.9, lo=3), fbm(53, 2.2)
    chips = smooth(0.80, 0.86, fbm(54, 0.9))
    mask = smooth(0.66, 0.72, patch * 0.75 + grain * 0.25 + foot * 0.45 + rim * 0.25)
    mask = np.maximum(mask, chips)
    rust, rn = rust_colour(55)
    streak = smooth(0.6, 0.82, fbm(56, 2.0, stretch=7.0)) * smooth(0.05, 0.3, v) * smooth(0.95, 0.6, v)
    mottle = fbm(57, 2.4)
    dirt = foot * 0.55 + smooth(0.6, 0.8, fbm(58, 2.0, lo=3)) * 0.15
    for name, c in DRUM_PAINT.items():
        paint = col(c) * (0.88 + 0.2 * mottle)[..., None]
        paint = lerp(paint, col((0.48, 0.47, 0.45)), smooth(0.4, 0.9, mottle) * 0.25)     # chalky fade
        paint = lerp(paint, col((0.36, 0.18, 0.08)), streak * 0.45)                        # rust runs
        d = lerp(paint, rust, mask)
        d = lerp(d, col((0.16, 0.13, 0.10)), dirt)
        save(f"drum_paint_{name}_diff_1k.jpg", d)
    save("drum_paint_rough_1k.jpg", 0.42 + 0.1 * mottle + 0.42 * mask + 0.2 * dirt)
    save("drum_paint_nor_gl_1k.jpg", normal_from(-mask * 0.35 + rn * mask * 0.5 + fbm(59, 3.2) * 0.6, 4.0))

    # all rust: only ghosts of old paint left, pitted
    ghost = smooth(0.74, 0.70, patch * 0.8 + grain * 0.2 + foot * 0.6)
    pit = fbm(60, 1.0)
    rust2, rn2 = rust_colour(61)
    old = col((0.12, 0.17, 0.24)) * (0.8 + 0.3 * mottle)[..., None]
    d = lerp(rust2, lerp(old, rust2, np.full((N, N), 0.45)), ghost * 0.8)
    d = d * (0.85 + 0.25 * pit)[..., None]
    d = lerp(d, col((0.13, 0.10, 0.08)), dirt)
    save("drum_rust_diff_1k.jpg", d)
    soot = np.clip(smooth(0.35, 0.86, v) * (0.55 + 0.45 * fbm(62, 2.0, stretch=4.0)) + smooth(0.7, 0.85, fbm(63, 2.2)) * 0.4,
                   0, 1)
    hot = lerp(rust2 * col((1.15, 1.05, 0.9)), col((0.42, 0.36, 0.30)), smooth(0.7, 0.9, fbm(64, 2.0)) * 0.5)
    save("drum_burnt_diff_1k.jpg", lerp(hot, col((0.035, 0.03, 0.028)), soot * 0.9))
    save("drum_rust_rough_1k.jpg", 0.78 + 0.12 * pit + 0.08 * ghost)
    save("drum_rust_nor_gl_1k.jpg", normal_from(rn2 * 0.5 + pit * 0.25 + fbm(59, 3.2) * 0.6 - ghost * 0.15, 4.0))


# ------------------------------------------------------------------ trash cans
FLUTES, FLUTE_V0, FLUTE_V1 = 24, 0.085, 0.535
CAN_U_M = 1.45                                    # metres round the can per U


def flutes():
    """Recessed vertical flutes with rounded ends (height 0..1, 1 = deepest)."""
    u, v = ugrid(), vgrid()
    du = ((u * FLUTES) % 1 - 0.5) * CAN_U_M / FLUTES            # metres from the flute centre
    half = 0.017                                                  # flute half width
    dv = np.maximum(np.maximum(FLUTE_V0 + half - v, v - (FLUTE_V1 - half)), 0)
    d = np.sqrt(du ** 2 + dv ** 2)
    return smooth(half, half * 0.45, d)


def can_maps():
    v = vgrid()
    body = v < 0.70                                               # above: the lids' strip (no height bands)
    fl = flutes()
    spang = cells(71, 128)
    mottle, patch, grain = fbm(72, 2.3), fbm(73, 1.9, lo=3), fbm(74, 2.2)
    foot = np.where(body, smooth(0.12, 0.0, v), 0)
    top = np.where(body, smooth(0.55, 0.68, v) * smooth(0.70, 0.69, v), 0)
    drip = smooth(0.62, 0.8, fbm(75, 2.0, stretch=7.0)) * np.where(body, smooth(0.66, 0.4, v), 0.3)
    white = smooth(0.78, 0.86, fbm(76, 1.3)) * 0.5                 # white zinc rust specks
    grime = np.clip(foot * 0.7 + drip * 0.35 + fl * 0.2 + smooth(0.62, 0.8, mottle) * 0.15, 0, 1)
    dent = fbm(77, 3.4) * 0.6

    zinc = col((0.52, 0.53, 0.54)) * (0.95 + 0.06 * spang + 0.1 * mottle)[..., None]
    d = lerp(zinc, col((0.74, 0.74, 0.71)), white)
    d = lerp(d, col((0.19, 0.18, 0.16)), grime * 0.8)
    save("can_galv_diff_1k.jpg", d)
    save("can_galv_rough_1k.jpg", 0.36 + 0.05 * spang + 0.08 * mottle + 0.35 * grime + 0.15 * white)
    save("can_galv_metal_1k.jpg", 0.92 - 0.55 * grime - 0.4 * white)
    save("can_galv_nor_gl_1k.jpg", normal_from(-fl * 1.6 + dent, 3.0))

    rmask = smooth(0.60, 0.68, patch * 0.7 + grain * 0.3 + foot * 0.5 + top * 0.35 + fl * 0.06)
    rmask = np.maximum(rmask, smooth(0.82, 0.88, fbm(78, 0.9)) * 0.9)
    rust, rn = rust_colour(79)
    old = col((0.40, 0.40, 0.40)) * (0.9 + 0.06 * spang + 0.15 * mottle)[..., None]
    old = lerp(old, col((0.30, 0.20, 0.13)), drip * 0.6)          # rust runs on the zinc
    d = lerp(old, rust, rmask)
    d = lerp(d, col((0.12, 0.10, 0.08)), grime * 0.75)
    save("can_rust_diff_1k.jpg", d)
    save("can_rust_rough_1k.jpg", 0.42 + 0.04 * spang + 0.42 * rmask + 0.2 * grime)
    save("can_rust_metal_1k.jpg", (0.8 - 0.5 * grime) * (1 - rmask))
    save("can_rust_nor_gl_1k.jpg", normal_from(-fl * 1.6 + dent + rn * rmask * 0.45 - rmask * 0.2, 3.0))


def make_all(out_dir):
    global OUT
    OUT = out_dir
    os.makedirs(OUT, exist_ok=True)
    burlap()
    drum_maps()
    can_maps()
