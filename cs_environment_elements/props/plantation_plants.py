"""Low-poly vegetables and seedlings for the plantation props (props/plantation.py): every plant is a few folded
leaves meeting at one point (so buildings/lod.py sees one part per plant), in plain leaf colours.

  lettuce    a wide rosette, light green, two rings of leaves                 ~32 tris
  greens     chard / kale: upright dark leaves that droop at the tips         ~24 tris
  marigold   a dark green bush with yellow or orange pompom flowers           ~60 tris
  onions     a tuft of upright blades                                          ~10 tris
  seedling   a stalk and three small leaves (seed trays, pots)                ~8 tris

Plus seed trays, terracotta pots and the far stand-in of a planted bed (canopy: a lumpy green mound).
Plants stand on z; sizes in metres (a plant's spread).
"""

import math

from mathutils import Vector

from . import plantation_mats as pm

UP = Vector((0, 0, 1))
CROPS = ("LETTUCE", "GREENS", "FLOWERS", "ONIONS")


def _tri(P, a, b, c, mat):
    """A triangle facing up (two-sided anyway; this keeps the normals of a leaf the same way round)."""
    if (b - a).cross(c - a).z < 0:
        b, c = c, b
    P.poly([a, b, c], mat)


def leaf(P, base, ang, L, w, elev, droop, mat, cup=0.18, segs=2):
    """A leaf from `base`, pointing at angle `ang` round Z: rising at `elev` (radians above level), its outer half
    bent down by `droop`, folded along the midrib (the edges lifted by `cup` x its width). segs=1: one kite."""
    d = Vector((math.cos(ang), math.sin(ang), 0.0))
    s = Vector((-math.sin(ang), math.cos(ang), 0.0))
    if segs == 1:
        tip = base + (d * math.cos(elev) + UP * math.sin(elev)) * L
        mid = base.lerp(tip, 0.45)
        left, right = mid + s * w / 2 + UP * w * cup, mid - s * w / 2 + UP * w * cup
        _tri(P, base, left, tip, mat)
        _tri(P, base, tip, right, mat)
        return
    mid = base + (d * math.cos(elev) + UP * math.sin(elev)) * (L * 0.5)
    e2 = elev - droop
    tip = mid + (d * math.cos(e2) + UP * math.sin(e2)) * (L * 0.5)
    left, right = mid + s * w / 2 + UP * w * cup, mid - s * w / 2 + UP * w * cup
    _tri(P, base, left, mid, mat)
    _tri(P, base, mid, right, mat)
    _tri(P, mid, left, tip, mat)
    _tri(P, mid, tip, right, mat)


def lettuce(P, rng, at, size):
    a0 = rng.uniform(0, math.tau)
    for i in range(6):                                   # outer ring, nearly flat
        L = size * rng.uniform(0.5, 0.6)
        leaf(P, at, a0 + i * math.tau / 6 + rng.uniform(-0.2, 0.2), L, L * 0.85, rng.uniform(0.35, 0.55), 0.7,
             pm.LEAF_LIGHT, cup=0.3)
    for i in range(4):                                   # the heart, cupped upright
        L = size * rng.uniform(0.3, 0.38)
        leaf(P, at, a0 + 0.4 + i * math.tau / 4, L, L * 0.9, rng.uniform(1.0, 1.2), 0.0, pm.LEAF_LIGHT, cup=0.35,
             segs=1)


def greens(P, rng, at, size):
    a0 = rng.uniform(0, math.tau)
    mat = pm.LEAF if rng.random() < 0.6 else pm.LEAF_DARK
    for i in range(6):
        L = size * rng.uniform(0.7, 0.85)
        leaf(P, at, a0 + i * math.tau / 6 + rng.uniform(-0.25, 0.25), L, L * 0.45, rng.uniform(1.0, 1.25), 0.8,
             mat, cup=0.2)


def marigold(P, rng, at, size):
    a0 = rng.uniform(0, math.tau)
    for i in range(7):
        L = size * rng.uniform(0.45, 0.55)
        leaf(P, at, a0 + i * math.tau / 7, L, L * 0.6, rng.uniform(0.6, 1.0), 0.6, pm.LEAF_DARK, cup=0.3)
    mat = pm.FLOWER_Y if rng.random() < 0.6 else pm.FLOWER_O
    for _ in range(rng.randint(3, 5)):                   # pompoms over the leaves
        r = rng.uniform(0, size * 0.3)
        a = rng.uniform(0, math.tau)
        c = at + Vector((r * math.cos(a), r * math.sin(a), size * rng.uniform(0.45, 0.6)))
        pompom(P, c, size * rng.uniform(0.12, 0.16), mat)


def pompom(P, c, r, mat, n=6):
    """A flower head: a low six-sided bun (top cone, bottom cone)."""
    ring = [c + Vector((r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), 0.0)) for k in range(n)]
    top, bot = c + UP * r * 0.7, c - UP * r * 0.4
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        P.poly([a, b, top], mat)
        P.poly([b, a, bot], mat)


def onions(P, rng, at, size):
    a0 = rng.uniform(0, math.tau)
    for i in range(5):
        L = size * rng.uniform(1.6, 2.2)
        leaf(P, at, a0 + i * math.tau / 5, L, 0.022, rng.uniform(1.2, 1.45), 0.0, pm.LEAF, cup=0.0, segs=1)


def seedling(P, rng, at, s, mat=pm.LEAF_LIGHT):
    """A seedling `s` (0.5 - 1.5) times the usual: a thin stalk, then three small leaves at its top."""
    h = 0.035 * s
    a = rng.uniform(0, math.tau)
    side = Vector((math.cos(a), math.sin(a), 0.0)) * 0.003
    top = at + UP * h
    P.poly([at - side, at + side, top + side, top - side], pm.LEAF)
    for i in range(3):
        L = 0.045 * s * rng.uniform(0.8, 1.2)
        leaf(P, top, a + i * math.tau / 3, L, L * 0.6, rng.uniform(0.3, 0.7), 0.0, mat, cup=0.25, segs=1)


CROP_FN = {"LETTUCE": (lettuce, 0.3), "GREENS": (greens, 0.36), "FLOWERS": (marigold, 0.3), "ONIONS": (onions, 0.16)}


def plant_bed(P, rng, x0, y0, x1, y1, z, crop):
    """Rows of one crop over the rectangle x0..x1, y0..y1 (soil at height z). -> how tall it grows (m)."""
    fn, sp = CROP_FN[crop]
    nx, ny = max(1, int((x1 - x0) / sp)), max(1, int((y1 - y0) / sp))
    for i in range(nx):
        for j in range(ny):
            if rng.random() < 0.05:                      # a gap here and there
                continue
            x = x0 + (i + 0.5) * (x1 - x0) / nx + rng.uniform(-0.03, 0.03)
            y = y0 + (j + 0.5) * (y1 - y0) / ny + rng.uniform(-0.03, 0.03)
            fn(P, rng, Vector((x, y, z)), sp * rng.uniform(0.9, 1.15))
    return {"LETTUCE": 0.16, "GREENS": 0.3, "FLOWERS": 0.2, "ONIONS": 0.3}[crop]


def canopy(P, rng, x0, y0, x1, y1, z, h, mat):
    """The far stand-in of a planted bed: a gently lumpy mound of leaf green over it, lowest along its edges. In
    triangles (each flat: the LODs merge coplanar faces, and a bent quad came out with holes)."""
    nx, ny = max(2, round((x1 - x0) / 0.35)), max(2, round((y1 - y0) / 0.35))
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            edge = i in (0, nx) or j in (0, ny)
            grid[i, j] = Vector((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny,
                                 z + h * (0.45 if edge else rng.uniform(0.8, 1.0))))
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]
            P.poly([a, b, c], mat)
            P.poly([a, c, d], mat)


def tray(P, rng, c, sx, sy, grow=1.0):
    """A black seed tray (5 cm deep) centred at c (its bottom), sx x sy, soil inside and rows of seedlings."""
    P.box(c + UP * 0.025, Vector((1, 0, 0)), Vector((0, 1, 0)), sx, sy, 0.05, pm.TRAY, uv="metric")
    zs = c.z + 0.051                                     # just over the tray: its black rim shows round the soil
    i = 0.01
    P.poly([Vector((c.x - sx / 2 + i, c.y - sy / 2 + i, zs)), Vector((c.x + sx / 2 - i, c.y - sy / 2 + i, zs)),
            Vector((c.x + sx / 2 - i, c.y + sy / 2 - i, zs)), Vector((c.x - sx / 2 + i, c.y + sy / 2 - i, zs))],
           pm.SOIL)
    nx, ny = max(1, int(sx / 0.08)), max(1, int(sy / 0.08))
    mat = pm.LEAF_LIGHT if rng.random() < 0.6 else pm.LEAF
    for a in range(nx):
        for b in range(ny):
            x = c.x - sx / 2 + (a + 0.5) * sx / nx
            y = c.y - sy / 2 + (b + 0.5) * sy / ny
            seedling(P, rng, Vector((x, y, zs)), grow * rng.uniform(0.75, 1.25), mat)


def pot(P, rng, c, r=0.075, h=0.13, plant=True, n=8):
    """A terracotta pot standing on c: an 8-sided tapered tub, soil 1.5 cm below the rim, a seedling in it."""
    lo = [c + Vector((r * 0.72 * math.cos(k * math.tau / n), r * 0.72 * math.sin(k * math.tau / n), 0.0))
          for k in range(n)]
    hi = [c + Vector((r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), h)) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        P.poly([lo[k], lo[j], hi[j], hi[k]], pm.POT)
    soil = [c + Vector((p.x - c.x, p.y - c.y, 0.0)) * 0.92 + UP * (h - 0.015) for p in hi]
    P.poly(soil, pm.SOIL)
    if plant:
        seedling(P, rng, c + UP * (h - 0.015), rng.uniform(1.6, 2.6), pm.LEAF)
