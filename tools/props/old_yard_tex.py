"""Procedural textures for build_pallets_tyres.py (shares the helpers of old_props_tex.py). 1k JPEGs, sRGB values.

  pallet_wood_diff / _rough / _nor     rough-sawn pine, half gone grey, knots, saw marks, stains.
                                       Grain along U; 1.2 m per tile both ways
  tyre_rubber_diff / tyre_rough / tyre_nor     a worn car tyre: U = a quarter of the way round (tiles in U),
                                       V across the section: 0..0.08 inside, 0.08..0.35 sidewall, 0.35..0.65 tread
                                       (0.40..0.60 the running face), 0.65..0.92 sidewall, 0.92..1 inside
  tyre_paint_<colour>_diff, tyre_paint_rough   the same tyre painted, the paint flaking (most on the tread)
Call make_all(out_dir).
"""
import math

import numpy as np

import old_props_tex as T
from old_props_tex import N, blur, col, fbm, lerp, normal_from, smooth, ugrid, vgrid


# ------------------------------------------------------------------ pallet wood
def pallet_maps():
    u, v = ugrid(), vgrid()
    warp = fbm(81, 3.0, stretch=6.0).T                                   # long, gentle waves along U
    rings = 0.5 + 0.5 * np.sin(2 * math.pi * (v * 70 + warp * 6))
    late = smooth(0.80, 0.98, rings) * (0.6 + 0.4 * fbm(82, 2.6, stretch=6.0).T)   # thin darker latewood lines
    fib = fbm(83, 1.8, stretch=24.0).T
    knots, kn_h = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
    rng = np.random.default_rng(84)
    for _ in range(7):
        cx, cy = rng.uniform(0, 1, 2)
        rx, ry = rng.uniform(0.012, 0.028), rng.uniform(0.008, 0.016)
        du = (u - cx + 0.5) % 1 - 0.5
        dv = (v - cy + 0.5) % 1 - 0.5
        d = np.sqrt((du / rx) ** 2 + (dv / ry) ** 2)
        knots = np.maximum(knots, smooth(1.0, 0.55, d))
        kn_h += np.exp(-d ** 2) * 0.5
    saw = 0.5 + 0.5 * np.sin(2 * math.pi * (u * 24 + ((v * 9) % 1 - 0.5) ** 2 * 2.5))   # faint circular-saw arcs
    weather = smooth(0.3, 0.7, fbm(85, 2.6, stretch=4.0, lo=2).T)          # long patches along the boards
    fresh = col((0.66, 0.56, 0.42)) * (0.88 + 0.18 * fib)[..., None]
    fresh = lerp(fresh, col((0.50, 0.38, 0.25)), late * 0.5)
    grey = col((0.50, 0.48, 0.44)) * (0.84 + 0.24 * fib)[..., None]
    grey = lerp(grey, col((0.34, 0.32, 0.29)), late * 0.5)
    d = lerp(fresh, grey, weather * 0.75)
    d = d * (0.97 + 0.04 * saw)[..., None]
    d = lerp(d, col((0.20, 0.13, 0.08)), knots * 0.85)
    stain = smooth(0.62, 0.85, fbm(86, 2.6, stretch=3.0, lo=3).T)
    d = lerp(d, d * col((0.62, 0.58, 0.54)), stain * 0.5)
    T.save("pallet_wood_diff_1k.jpg", d)
    T.save("pallet_wood_rough_1k.jpg", 0.72 + 0.12 * weather + 0.1 * fib - 0.1 * knots)
    T.save("pallet_wood_nor_gl_1k.jpg", normal_from(late * 0.4 + fib * 1.0 + saw * 0.08 +
                                                     weather * fbm(87, 1.8, stretch=24.0).T * 0.8 - kn_h * 0.3, 2.2))


# ------------------------------------------------------------------ tyres
TYRE_PAINT = {"white": (0.84, 0.82, 0.76), "red": (0.62, 0.12, 0.08), "yellow": (0.86, 0.64, 0.12),
              "blue": (0.13, 0.30, 0.60), "green": (0.22, 0.46, 0.20)}


def tyre_height():
    """Tread blocks and grooves, sidewall rings and blocky 'lettering', 1 = proud rubber."""
    u, v = ugrid(), vgrid()
    h = np.full((N, N), 0.6, np.float32)
    run = (v > 0.40) & (v < 0.60)
    shoulder = ((v > 0.35) & (v <= 0.40)) | ((v >= 0.60) & (v < 0.65))
    side = (v - 0.5)
    slant = (u * 16 + np.abs(side) * 4.0) % 1                           # lateral grooves, slanted, 16 a tile
    lat = smooth(0.06, 0.02, np.abs(slant - 0.5) - 0.40)                 # 1 in a groove
    circ = sum(smooth(0.007, 0.003, np.abs(v - c)) for c in (0.445, 0.5, 0.555))
    tread = np.clip(1 - np.maximum(lat * (np.abs(side) > 0.02), circ), 0, 1)
    h = np.where(run | shoulder, 0.35 + 0.65 * tread, h)
    for c in (0.13, 0.30, 0.70, 0.87):                                  # moulded rings on the sidewalls
        h += smooth(0.004, 0.001, np.abs(v - c)) * 0.35
    rng = np.random.default_rng(91)
    glyph = rng.random((64, 6)) < 0.55                                   # blocky 'letters', no brand
    gi = (u * 512).astype(int) % 64
    for v0 in (0.205, 0.765):
        band = (v > v0) & (v < v0 + 0.03) & ((u * 512) % 8 < 6) & (u < 0.55)
        gj = np.clip(((v - v0) / 0.005).astype(int), 0, 5)
        h += np.where(band & glyph[gi, gj], 0.3, 0)
    return h, run | shoulder


def tyre_maps():
    v = vgrid()
    h, tread = tyre_height()
    hs = blur(h, 0.8)
    groove = smooth(0.6, 0.3, hs) * tread
    oxid = smooth(0.5, 0.8, fbm(92, 2.0, lo=3)) * np.where(tread, 0.4, 1.0)
    cracks = smooth(0.94, 0.985, 1 - np.abs(fbm(93, 1.6, stretch=0.25).T - 0.5) * 2) * (~tread)
    dust = smooth(0.55, 0.8, fbm(94, 1.8)) * 0.5 + groove * 0.7
    rub = col((0.045, 0.045, 0.047)) * (0.85 + 0.3 * fbm(95, 2.4))[..., None]
    rub = lerp(rub, col((0.075, 0.074, 0.072)), np.where(tread, smooth(0.8, 1.0, hs), 0) * 0.7)   # worn face
    rub = lerp(rub, col((0.17, 0.17, 0.165)), oxid * 0.55)
    rub = lerp(rub, col((0.24, 0.20, 0.15)), np.clip(dust, 0, 1) * 0.7)
    rub = lerp(rub, col((0.015, 0.015, 0.015)), cracks)
    T.save("tyre_rubber_diff_1k.jpg", rub)
    T.save("tyre_rough_1k.jpg", 0.78 + 0.12 * dust - 0.08 * tread * smooth(0.8, 1.0, hs))
    peel = smooth(0.58, 0.66, fbm(96, 1.9, lo=3) * 0.75 + fbm(97, 1.0) * 0.25 + tread * 0.12 * smooth(0.75, 1.0, hs))
    flakes = smooth(0.84, 0.9, fbm(98, 0.9))
    bare = np.maximum(peel, flakes)
    fade = fbm(99, 2.2)
    for name, c in TYRE_PAINT.items():
        paint = col(c) * (0.85 + 0.2 * fade)[..., None]
        paint = lerp(paint, col((0.80, 0.78, 0.74)), smooth(0.4, 0.9, fade) * 0.22)     # chalky
        d = lerp(paint, rub, bare)
        d = lerp(d, col((0.26, 0.21, 0.15)), np.clip(dust * 0.6 + groove * 0.3, 0, 1) * 0.65)
        T.save(f"tyre_paint_{name}_diff_1k.jpg", d)
    T.save("tyre_paint_rough_1k.jpg", 0.55 + 0.25 * bare + 0.15 * dust)
    T.save("tyre_nor_gl_1k.jpg", normal_from(hs * 1.2 - cracks * 0.3 + (1 - bare) * 0.08 + fbm(90, 3.0) * 0.4, 3.0))


def make_all(out_dir):
    T.OUT = out_dir
    pallet_maps()
    tyre_maps()
