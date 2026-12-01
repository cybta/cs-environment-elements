"""Garden shrubs and border plants for Nature > Bushes > Flowers (user, 2026-12-01: Villa 2's garden after their
picture): hydrangea (blue, white, pink), rose bush, lavender, coreopsis. Built like flower_plants.py's, on their own
sheet (tools/make_flower_shrub_textures.py), so flowers.parts gives them its second pair of materials.
"""

import math
import random

from mathutils import Matrix, Vector

from . import flower_plants as fp
from .flower_plants import GOLDEN, UP, Plant, azimuth

CELLS = {"hyd_blue": (0, 0, 192, 192), "hyd_white": (192, 0, 384, 192), "hyd_pink": (384, 0, 576, 192),
         "rose_bloom": (576, 0, 768, 192), "coreopsis": (768, 0, 960, 192), "lavender": (0, 192, 256, 576),
         "leaf_broad": (256, 192, 512, 448), "leaf_fine": (512, 192, 768, 448), "vine_rose": (768, 192, 1024, 576),
         "wisteria": (256, 448, 384, 768), "vine": (512, 448, 768, 704),
         "geranium": (384, 448, 512, 576), "marigold": (384, 576, 512, 704)}
KINDS = ("HYDRANGEA_BLUE", "HYDRANGEA_WHITE", "HYDRANGEA_PINK", "ROSE", "LAVENDER", "COREOPSIS", "GERANIUM", "MARIGOLD")
SQUARE = [(0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98)]
fp.CELLS.update(CELLS)
fp.CELLS.update({"far_" + k: (i * 170, 768, i * 170 + 168, 936) for i, k in enumerate(KINDS[:6])})
fp.CELLS.update(far_GERANIUM=(0, 578, 168, 746), far_MARIGOLD=(768, 578, 936, 746))
fp.FAR_SIZE.update({k: 1.2 for k in KINDS[:3]}, ROSE=1.0, LAVENDER=0.84, COREOPSIS=0.66, GERANIUM=0.66, MARIGOLD=0.5)
fp.REACH.update({k: 0.46 for k in KINDS[:3]}, ROSE=0.38, LAVENDER=0.26, COREOPSIS=0.24, GERANIUM=0.23, MARIGOLD=0.17)


def head(P, cell, at, facing, R, bulge, n=5):
    """A round head: a fan whose middle stands out by `bulge`, or (0) one flat polygon."""
    rot = facing.to_track_quat("Z", "Y").to_matrix()
    k = 1.0 / math.cos(math.pi / n)                               # the polygon round the picture's circle
    rim = []
    for i in range(n):
        a = (i + (0.5 if n == 4 else 0.0)) * math.tau / n             # a square: its corners in the cell's
        d = Vector((math.cos(a), math.sin(a), 0.0))
        u = [min(max(0.5 + c * 0.45 * k, 0.005), 0.995) for c in (d.x, d.y)]      # inside the cell
        rim.append((at + rot @ (d * R * k) - facing * bulge, tuple(u), facing + rot @ d * 0.7))
    if not bulge:
        P.face(cell, [p[0] for p in rim], [p[1] for p in rim], [p[2] for p in rim])
        return
    for i in range(n):
        p, q = rim[i], rim[(i + 1) % n]
        P.face(cell, [at, p[0], q[0]], [(0.5, 0.5), p[1], q[1]], [facing, p[2], q[2]])


def streams(rng):
    """(leaves, blooms): their own numbers each, so the blooms stay put whatever the detail."""
    return random.Random(rng.random()), random.Random(rng.random())


def dome(rng, k, n, low, high, off):
    """k of n spread over a dome from elevation low to high -> outward unit."""
    s0, s1 = math.sin(math.radians(low)), math.sin(math.radians(high))
    return azimuth(off + k * GOLDEN + rng.uniform(-0.15, 0.15), math.asin(s0 + (s1 - s0) * (k + 0.5) / n))


def mound(P, rng, cell, n, R, H, L, base):
    """n leaf sprigs over a dome, growing up and outward (2 triangles each)."""
    off = rng.uniform(0, math.tau)
    for k in range(n):
        d = dome(rng, k, n, -8, 82, off)
        side = UP.cross(d).normalized()
        grow = (UP * 0.75 + d * 0.75 + side * rng.uniform(-0.35, 0.35)).normalized()
        w = Matrix.Rotation(rng.uniform(-0.35, 0.35), 3, grow) @ (side - grow * side.dot(grow)).normalized()
        s = L * rng.uniform(0.85, 1.12)
        foot = Vector((d.x * R * 0.6, d.y * R * 0.6, base + max(0.0, d.z) * H * 0.62))
        w, t = w * (s / 2), grow * s
        P.face(cell, [foot - w, foot + w, foot + w + t, foot - w + t], SQUARE, d + UP * 0.45)


def hydrangea(colour, rng, lod):
    P = Plant()
    R, H, off = rng.uniform(0.36, 0.41), rng.uniform(0.52, 0.62), rng.uniform(0, math.tau)
    leaf_rng, rng = streams(rng)
    if lod == 2:
        fp.far({"hyd_blue": KINDS[0], "hyd_white": KINDS[1], "hyd_pink": KINDS[2]}[colour], leaf_rng, 3, P)
    else:
        mound(P, leaf_rng, "leaf_broad", (20, 11)[lod], R, H, (0.30, 0.38)[lod], 0.0)
    n = 13
    for k in range(n):
        d = dome(rng, k, n, 8, 86, off)
        at = Vector((d.x * (R + 0.03), d.y * (R + 0.03), 0.16 + d.z * H * 0.92))
        size = rng.uniform(0.082, 0.108)
        if lod < 2 or k >= 8:
            head(P, colour, at, (d + UP * 0.25).normalized(), size, 0.05 if lod == 0 else 0.0, 5 if lod < 2 else 4)
    return P


def rose(_colour, rng, lod):
    P = Plant()
    R, H, off = rng.uniform(0.28, 0.33), rng.uniform(0.5, 0.6), rng.uniform(0, math.tau)
    leaf_rng, rng = streams(rng)
    if lod == 2:
        fp.far("ROSE", leaf_rng, 3, P)
    else:
        mound(P, leaf_rng, "leaf_fine", (18, 10)[lod], R, H, (0.27, 0.35)[lod], 0.02)
    n = 18
    for k in range(n):
        d = dome(rng, k, n, 5, 86, off)
        at = Vector((d.x * (R + 0.01), d.y * (R + 0.01), 0.13 + d.z * H * 0.92))
        size = rng.uniform(0.052, 0.068)
        if lod == 0 or (k % 4 != 3 if lod == 1 else k >= 10 and k % 2 == 0):
            head(P, "rose_bloom", at, (d + UP * 0.2).normalized(), size * (1.0, 1.08, 1.3)[lod], 0.0, 4 if lod else 5)
    return P


def lavender(_colour, rng, lod):
    """Cards leaning outward all round, a few upright in the middle."""
    P = Plant()
    n, off = (9, 5, 3)[lod], rng.uniform(0, math.tau)
    for k in range(n):
        inner = k < n // 3
        lean = 0.12 if inner else rng.uniform(0.35, 0.6)
        d = azimuth(off + k * GOLDEN, 0.0)
        s = Vector((-d.y, d.x, 0.0)) * (0.17, 0.2, 0.24)[lod]
        h = (UP * math.cos(lean) + d * math.sin(lean)) * rng.uniform(0.46, 0.56)
        c = d * (0.02 if inner else 0.06)
        P.face("lavender", [c - s, c + s, c + s + h, c - s + h], SQUARE, UP + d * 0.4)
    return P


def coreopsis(_colour, rng, lod):
    P = Plant()
    R, H, off = rng.uniform(0.19, 0.22), rng.uniform(0.27, 0.33), rng.uniform(0, math.tau)
    leaf_rng, rng = streams(rng)
    if lod == 2:
        fp.far("COREOPSIS", leaf_rng, 3, P)
    else:
        mound(P, leaf_rng, "leaf_fine", (11, 6)[lod], R, H, (0.18, 0.24)[lod], 0.0)
    n = 22
    for k in range(n):
        d = dome(rng, k, n, 10, 88, off)
        at = Vector((d.x * R, d.y * R, 0.10 + d.z * H))
        size = rng.uniform(0.036, 0.046)
        if lod == 0 or (k % 3 != 2 if lod == 1 else k >= 12 and k % 2 == 0):
            head(P, "coreopsis", at, (d * 0.6 + UP).normalized(), size * (1.0, 1.1, 1.4)[lod], 0.0, 4)
    return P


def small(cell, far_kind, rng, lod, R, H, leaf, n, size):
    """A little mound with its blooms standing over it (geranium, marigold)."""
    P = Plant()
    leaf_rng, rng = streams(rng)
    off = rng.uniform(0, math.tau)
    if lod == 2:
        fp.far(far_kind, leaf_rng, 3, P)
    else:
        mound(P, leaf_rng, "leaf_broad" if far_kind == "GERANIUM" else "leaf_fine", (11, 6)[lod], R, H, leaf * (1.0, 1.3)[lod], 0.0)
    for k in range(n):
        d = dome(rng, k, n, 25, 88, off)
        at = Vector((d.x * R * 0.9, d.y * R * 0.9, 0.09 + d.z * H * 1.15))
        s = size * rng.uniform(0.9, 1.1)
        if lod < 2 or k >= n // 2:
            head(P, cell, at, (d * 0.5 + UP).normalized(), s, s * 0.5 if lod == 0 else 0.0, 5 if lod == 0 else 4)
    return P


def geranium(_colour, rng, lod):
    return small("geranium", "GERANIUM", rng, lod, rng.uniform(0.17, 0.2), rng.uniform(0.28, 0.33), 0.2, 8, 0.062)


def marigold(_colour, rng, lod):
    return small("marigold", "MARIGOLD", rng, lod, rng.uniform(0.12, 0.14), rng.uniform(0.2, 0.24), 0.15, 9, 0.042)


fp.PLANTS.update(GERANIUM=(geranium, None), MARIGOLD=(marigold, None))
fp.PLANTS.update(HYDRANGEA_BLUE=(hydrangea, "hyd_blue"), HYDRANGEA_WHITE=(hydrangea, "hyd_white"),
                 HYDRANGEA_PINK=(hydrangea, "hyd_pink"), ROSE=(rose, None), LAVENDER=(lavender, None),
                 COREOPSIS=(coreopsis, None))
