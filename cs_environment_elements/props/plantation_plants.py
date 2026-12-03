"""Low-poly vegetables and seedlings for the plantation props (props/plantation.py): every plant is a few folded
leaves meeting at one point (so buildings/lod.py sees one part per plant), textured with the user's leaf pictures
(2026-12-03: lettuce leaves everywhere, tinted darker for greens and flower foliage; onions: grass blades).

  lettuce    a rosette of curled leaves in the user's leaf pictures           ~100 tris
  greens     chard / kale: upright dark leaves that droop at the tips         ~24 tris
  marigold   pinnate leaves round yellow or orange heads on stalks (the user's picture)  ~120 tris
  onions     a tuft of upright blades, textured like the grass tuft (nature/grass.py)   ~10 tris
  seedling   a stalk and three small leaves (seed trays, pots)                ~8 tris

Plus seed trays, terracotta pots and the far stand-in of a planted bed (canopy: a lumpy green mound).
Plants stand on z; sizes in metres (a plant's spread).
"""

import math

from mathutils import Vector

from . import plantation_mats as pm

UP = Vector((0, 0, 1))
CROPS = ("LETTUCE", "GREENS", "FLOWERS", "ONIONS")
STALK_UV = [(0.3, 0.24), (0.3, 0.26), (0.7, 0.26), (0.7, 0.24)]     # a strip along a leaf picture's midrib


def picture_leaf(P, base, ang, L, w, elev, curl, cup, which, segs, mat=pm.LETTUCE, rect=None, narrow=0.25):
    """A broad leaf cut out of the lettuce sheet (which: 0 top leaf, 1 bottom): `segs` lengths of two quads' worth
    (midrib and edges), rising at `elev` and turning up by `curl` toward its tip, the edges lifted by `cup` x
    the width. rect: the picture's (u0, u1, v0, v1) in another sheet (stalk at u0); narrow: the width at the
    stalk, as a share of the full width."""
    d = Vector((math.cos(ang), math.sin(ang), 0.0))
    s = Vector((-d.y, d.x, 0.0))
    u0, u1, v0, v1 = rect or (0.0, 1.0, 0.5 - 0.5 * which, 1.0 - 0.5 * which)
    v_mid, v_half = (v0 + v1) / 2, (v1 - v0) / 2
    rows, p = [], base.copy()
    for k in range(segs + 1):
        t = k / segs
        if k:
            e = elev + curl * (k - 0.5) / segs
            p = p + (d * math.cos(e) + UP * math.sin(e)) * (L / segs)
        half = w / 2 * min(1.0, narrow + 2.0 * t)                  # narrow at the stalk
        lift = UP * (half * 2 * cup)
        u = u0 + (u1 - u0) * t
        rows.append([(p + s * half + lift, (u, v_mid + v_half)), (p.copy(), (u, v_mid)),
                     (p - s * half + lift, (u, v_mid - v_half))])
    for a, b in zip(rows, rows[1:]):
        for i in range(2):
            q = (a[i], a[i + 1], b[i + 1], b[i])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                P._quad([c for c, _u in tri], [u for _c, u in tri], mat)


def drooping_leaf(P, rng, base, ang, L, w, elev, droop, mat, segs=2):
    """A picture leaf rising at `elev`, its outer half bent down by `droop` (segs=1: halfway between)."""
    picture_leaf(P, base, ang, L, w, elev + droop * 0.5, -2.0 * droop, 0.2, rng.randrange(2), segs, mat)


def textured_kite(P, rng, base, ang, L, w, elev, mat, cup=0.25):
    """A small leaf of two triangles, its diamond taken from inside a leaf picture (no see-through needed)."""
    d = Vector((math.cos(ang), math.sin(ang), 0.0))
    s = Vector((-d.y, d.x, 0.0))
    tip = base + (d * math.cos(elev) + UP * math.sin(elev)) * L
    mid = base.lerp(tip, 0.5)
    left, right = mid + s * w / 2 + UP * w * cup, mid - s * w / 2 + UP * w * cup
    v = 0.75 - 0.5 * rng.randrange(2)
    kite_faces(P, (base, left, tip, right), ((0.2, v), (0.6, v + 0.17), (0.96, v), (0.6, v - 0.17)), mat)


def kite_faces(P, pts, uvs, mat):
    for tri in ((0, 1, 2), (0, 2, 3)):
        a, b, c = (pts[i] for i in tri)
        if (b - a).cross(c - a).z < 0:
            tri = (tri[0], tri[2], tri[1])
        P._quad([pts[i] for i in tri], [uvs[i] for i in tri], mat)


def lettuce(P, rng, at, size):
    """After the user's preview of 2026-12-03: open, wavy-edged leaves round an upright heart."""
    a0 = rng.uniform(0, math.tau)
    # (leaves, length x size, rise, curl, cup, lengths, turn)
    for count, L0, elev, curl, cup, segs, turn in ((5, 0.68, 0.30, 0.55, 0.16, 3, 0.0),
                                                  (4, 0.52, 0.80, 0.35, 0.20, 2, 0.6),
                                                  (3, 0.30, 1.20, 0.10, 0.24, 2, 0.2)):
        for i in range(count):
            L = size * L0 * rng.uniform(0.9, 1.1)
            picture_leaf(P, at, a0 + turn + i * math.tau / count + rng.uniform(-0.2, 0.2), L, L * 0.78,
                         elev + rng.uniform(-0.1, 0.1), curl, cup, rng.randrange(2), segs)


def greens(P, rng, at, size):
    a0 = rng.uniform(0, math.tau)
    mat = pm.PIC if rng.random() < 0.6 else pm.PIC_DARK
    for i in range(6):
        L = size * rng.uniform(0.7, 0.85)
        drooping_leaf(P, rng, at, a0 + i * math.tau / 6 + rng.uniform(-0.25, 0.25), L, L * 0.52,
                      rng.uniform(1.0, 1.25), 0.8, mat)


MARIGOLD_STALK = [(0.87, 0.2), (0.88, 0.2), (0.88, 0.3), (0.87, 0.3)]   # the green middle of a head from below
HEAD_UV = 0.125 * 0.85 / math.cos(math.pi / 8)     # the octagon round a head (85% of its cell, see the tool)


def marigold(P, rng, at, size, v0=None):
    """After the user's picture (2026-12-03): pinnate leaves fanning out low, and 3-5 heads on stalks above them,
    all yellow or all orange."""
    a0 = rng.uniform(0, math.tau)
    for i in range(7):
        L = size * rng.uniform(0.5, 0.6)
        droop = 0.5
        half = rng.randrange(2)                          # the leaf or its mirror
        picture_leaf(P, at, a0 + i * math.tau / 7 + rng.uniform(-0.2, 0.2), L, L * 0.5,
                     rng.uniform(0.55, 0.9) + droop * 0.5, -2.0 * droop, 0.12, 0, 2, pm.MARIGOLD,
                     rect=(0.0, 0.5, 0.5 - 0.5 * half, 1.0 - 0.5 * half), narrow=0.6)
    if v0 is None:                                       # yellow (top row of the sheet) or orange
        v0 = 0.5 if rng.random() < 0.6 else 0.0
    for _ in range(rng.randint(3, 5)):
        r = rng.uniform(size * 0.08, size * 0.32)
        a = rng.uniform(0, math.tau)
        c = at + Vector((r * math.cos(a), r * math.sin(a), size * rng.uniform(0.4, 0.55)))
        head(P, rng, at, c, size * rng.uniform(0.1, 0.13), v0)


def head(P, rng, root, c, r, v0, n=8):
    """A flower head at c on a stalk from `root`: a low dome of the picture from above, a shallow cone of the
    picture from below, facing a little away from the middle of the plant."""
    side = Vector((c.x - root.x, c.y - root.y, 0.0))
    nrm = (UP + side.normalized() * rng.uniform(0.1, 0.35) if side.length > 1e-4 else UP).normalized()
    a = nrm.cross(Vector((0.0, 1.0, 0.0)) if abs(nrm.y) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    b = nrm.cross(a)
    w = c - root                                          # the stalk: a thin strip seen from the side
    across = w.cross(Vector((w.y, -w.x, 0.0))).normalized() * 0.0025 if w.xy.length > 1e-4 else a * 0.0025
    P._quad([root - across, root + across, c + across, c - across], MARIGOLD_STALK, pm.MARIGOLD)
    spin = rng.uniform(0, math.tau)
    R = r / math.cos(math.pi / n)                        # the octagon round the head's circle
    ring = [c + (a * math.cos(spin + k * math.tau / n) + b * math.sin(spin + k * math.tau / n)) * R
            for k in range(n)]
    for u_mid, apex, sign in ((0.625, c + nrm * r * 0.35, 1), (0.875, c - nrm * r * 0.3, -1)):
        uvs = [(u_mid + HEAD_UV * math.cos(k * math.tau / n) * sign, v0 + 0.25 + 2 * HEAD_UV * math.sin(k * math.tau / n))
               for k in range(n)]
        mid = (u_mid, v0 + 0.25)
        for k in range(n):
            j = (k + 1) % n
            if sign > 0:
                P._quad([ring[k], ring[j], apex], [uvs[k], uvs[j], mid], pm.MARIGOLD)
            else:
                P._quad([ring[j], ring[k], apex], [uvs[j], uvs[k], mid], pm.MARIGOLD)


def onions(P, rng, at, size):
    """Five blades from one point, each a kite mapped onto one blade of the grass picture (as nature/grass.py:
    the user, 2026-12-03, "the same texture we are using to the grass"), green blades only."""
    from ..nature import grass
    for _d, tip, left, right, t in grass.blades(size * 1.9, 5, 1.0, rng.randrange(1 << 30), dry=0.0):
        uc, vm = (t["u0"] + t["u1"]) / 2, t["v0"] + grass.MID * (t["v1"] - t["v0"])
        base, lft, top, rgt = (uc, t["v0"]), (t["u0"], vm), (uc, t["v1"]), (t["u1"], vm)
        P._quad([at, at + left, at + tip], [base, lft, top], pm.GRASS)
        P._quad([at, at + tip, at + right], [base, top, rgt], pm.GRASS)


def seedling(P, rng, at, s, mat=pm.LETTUCE):
    """A seedling `s` (0.5 - 1.5) times the usual: a thin stalk, then three small leaves at its top."""
    h = 0.035 * s
    a = rng.uniform(0, math.tau)
    side = Vector((math.cos(a), math.sin(a), 0.0)) * 0.003
    top = at + UP * h
    P._quad([at - side, at + side, top + side, top - side], STALK_UV, mat)
    for i in range(3):
        L = 0.045 * s * rng.uniform(0.8, 1.2)
        textured_kite(P, rng, top, a + i * math.tau / 3, L, L * 0.6, rng.uniform(0.3, 0.7), mat)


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
    mat = pm.LETTUCE if rng.random() < 0.6 else pm.PIC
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
        seedling(P, rng, c + UP * (h - 0.015), rng.uniform(1.6, 2.6), pm.PIC)
