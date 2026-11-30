"""What grows in the planters (props/planter.py), standing still, made from Nature's own pictures and growers:

  FERN      nature/fern's fronds                      GRASS     a clump of nature/grass's tufts
  FLOWERS   nature/bushes' flowering bush             BALL      a clipped ball
  CONE      a clipped cone                            STANDARD  a ball on a stem
  HEDGE     a clipped block over the whole planter

The clipped greens are a core in the hedge's dark leaves with leaf cards all over it, half of them LOD0 only. A long planter takes several plants in a row (the
hedge runs through). build() also makes the far stand-ins used from LOD2: a plain green shape per plant.
"""

import math
import random
from types import SimpleNamespace

import bmesh
from mathutils import Euler, Vector

from . import planter_build as pb
from . import planter_mats as pm

UP = Vector((0, 0, 1))
MAX_LEAVES = 520             # leaf cards on one clipped plant


def _face(P, pts, uvs, mat, smooth=False):
    b = len(P.verts)
    P.verts += [tuple(p) for p in pts]
    if smooth:
        P.smooth.append(len(P.faces))
    P.faces.append(list(range(b, b + len(pts))))
    P.uvs.append(list(uvs))
    P.mats.append(mat)


def _leaf_tile(s):
    """Metres of one tile of the hedge's leaves whose leaves are about s long (a tenth of it), kept leaf-sized."""
    return 10.0 * min(max(s * 0.85, 0.035), 0.09)


def _scale_uvs(P, last, k):
    """Scale the UVs of the last faces (a box in metres -> the leaf tile)."""
    for fi in range(len(P.uvs) - last, len(P.uvs)):
        P.uvs[fi] = [(u * k, v * k) for u, v in P.uvs[fi]]


def _blob(P, rng, c, rx, rz, mat, sub=1, jitter=0.06, tile=1.0):
    """A rough ball (radius rx across, rz up) as one connected part. UVs: the six sides of a cube blown up round it,
    in true size (angle x radius), each side shifted its own way."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    base = len(P.verts)
    for v in bm.verts:
        k = 1.0 + rng.uniform(-jitter, jitter)
        P.verts.append((c.x + v.co.x * rx * k, c.y + v.co.y * rx * k, c.z + v.co.z * rz * k))
    for f in bm.faces:
        P.smooth.append(len(P.faces))
        P.faces.append([base + v.index for v in f.verts])
        m = sum((v.co for v in f.verts), Vector())
        k = max(range(3), key=lambda i: abs(m[i]))
        s = 1.0 if m[k] > 0 else -1.0
        a, b = ((1, 2), (0, 2), (0, 1))[k]                   # V up on the sides
        off = 0.37 * k + (0.19 if s > 0 else 0.0), 0.53 * k + (0.41 if s > 0 else 0.0)
        P.uvs.append([(math.atan2(v.co[a], s * v.co[k]) * rx / tile + off[0],
                       math.atan2(v.co[b], s * v.co[k]) * (rx if k == 2 else rz) / tile + off[1]) for v in f.verts])
        P.mats.append(mat)
    bm.free()


def _cone(P, c, r, h, mat, n=10, tile=1.0):
    """A cone with a rounded foot. UVs: its side rolled out flat round the tip (one seam)."""
    rings = [(0.0, r * 0.7), (h * 0.1, r), (h * 0.55, r * 0.5)]
    base = len(P.verts)
    for z, rr in rings:
        P.verts += [(c.x + rr * math.cos(math.tau * k / n), c.y + rr * math.sin(math.tau * k / n), c.z + z)
                    for k in range(n)]
    P.verts.append((c.x, c.y, c.z + h))
    tip = len(P.verts) - 1
    for k in range(n):
        j = (k + 1) % n
        for a in range(2):
            P.smooth.append(len(P.faces))
            P.faces.append([base + a * n + k, base + a * n + j, base + (a + 1) * n + j, base + (a + 1) * n + k])
        P.smooth.append(len(P.faces))
        P.faces.append([base + 2 * n + k, base + 2 * n + j, tip])
    dist = [0.0, 0.0, math.hypot(rings[2][1], h - rings[2][0])]      # from the tip down to each ring
    for a in (1, 0):
        dist[a] = dist[a + 1] + math.hypot(rings[a][1] - rings[a + 1][1], rings[a + 1][0] - rings[a][0])
    spread = r / math.hypot(r, h)
    for f in P.faces[len(P.uvs):]:
        ks = [(i - base) % n for i in f if i != tip]
        wrap = max(ks) - min(ks) > 1                          # the last column: its far side is a whole turn on
        uv = []
        for i in f:
            if i == tip:
                uv.append((0.0, 0.0))
                continue
            k = (i - base) % n
            th = math.tau * (n if wrap and k == 0 else k) / n * spread
            d = dist[(i - base) // n] / tile
            uv.append((d * math.sin(th), -d * math.cos(th)))
        P.uvs.append(uv)
        P.mats.append(mat)


def leaf(P, rng, p, nrm, s, mat):
    """One leaf card lying on a clipped surface at p: its tip swung out a little, turned any way round."""
    t = nrm.orthogonal().normalized()
    b = nrm.cross(t)
    a = rng.uniform(0, math.tau)
    d = (t * math.cos(a) + b * math.sin(a) + nrm * rng.uniform(0.15, 0.6)).normalized()
    side = nrm.cross(d).normalized() * (0.42 * s)
    o = p - d * (s * 0.45)
    _face(P.near if rng.random() < 0.5 else P, [o - side, o + side, o + side + d * s, o - side + d * s],
          [(0.04, 0.0), (0.46, 0.0), (0.46, 1.0), (0.04, 1.0)], mat)


def _count(area, s):
    return max(40, min(MAX_LEAVES, int(area / (s * s * 0.30))))


def ball(P, rng, c, R, core, mat, squash=1.0):
    s = min(max(R * 0.34, 0.05), 0.15)
    _blob(P.core, rng, c, R * 0.9, R * 0.9 * squash, core, 2, 0.03, _leaf_tile(s))
    n = _count(4 * math.pi * R * R, s)
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        a = k * 2.39996 + rng.uniform(-0.2, 0.2)
        r = math.sqrt(1 - z * z)
        nrm = Vector((r * math.cos(a), r * math.sin(a), z))
        leaf(P, rng, c + Vector((nrm.x, nrm.y, nrm.z * squash)) * (R * rng.uniform(0.88, 0.97)), nrm,
             s * rng.uniform(0.85, 1.15), mat)


def cone(P, rng, c, R, h, core, mat):
    s = min(max(R * 0.34, 0.05), 0.14)
    _cone(P.core, c, R * 0.82, h * 0.95, core, 12, _leaf_tile(s))
    n = _count(math.pi * R * math.hypot(R, h), s)
    up = R / h
    for k in range(n):
        t = 1 - math.sqrt(1 - (k + 0.5) / n)                # even over a cone: fewer toward the tip
        a = k * 2.39996
        r = R * (1 - t) * (1.0 if t > 0.1 else 0.75 + 2.5 * t)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        leaf(P, rng, c + out * (r * rng.uniform(0.85, 0.95)) + UP * (h * t), (out + UP * up).normalized(),
             s * rng.uniform(0.8, 1.1) * (1.0 - 0.3 * t), mat)


def hedge(P, rng, c, ax, ay, h, core, mat):
    """A clipped block: half sizes ax, ay, height h, its foot's middle at c."""
    P.core.box(c + UP * (h / 2 - 0.025), Vector((1, 0, 0)), Vector((0, 1, 0)), max(2 * ax - 0.09, ax),
               max(2 * ay - 0.09, ay), h - 0.05, core, uv="metric")
    _scale_uvs(P.core, 6, 1.0 / 0.7)
    s = min(max(min(ax, ay, h) * 0.45, 0.06), 0.14)
    for nrm, o, u, v in ((Vector((0, -1, 0)), Vector((0, -ay, h / 2)), Vector((ax, 0, 0)), UP * h / 2),
                         (Vector((0, 1, 0)), Vector((0, ay, h / 2)), Vector((ax, 0, 0)), UP * h / 2),
                         (Vector((-1, 0, 0)), Vector((-ax, 0, h / 2)), Vector((0, ay, 0)), UP * h / 2),
                         (Vector((1, 0, 0)), Vector((ax, 0, h / 2)), Vector((0, ay, 0)), UP * h / 2),
                         (UP, UP * h, Vector((ax, 0, 0)), Vector((0, ay, 0)))):
        n = max(6, min(400, int(4 * u.length * v.length / (s * s * 0.30))))
        for k in range(n):
            a, b = (k + 0.5) / n * 2 - 1, (k * 0.6180339887) % 1.0 * 2 - 1
            p = c + o + u * a * 0.98 + v * b * 0.98 - nrm * rng.uniform(0.01, 0.03)
            leaf(P, rng, p, nrm, s * rng.uniform(0.85, 1.15), mat)


def flowers(P, rng, c, R, mat, seed):
    """The flowering bush (nature/bushes.grow_bush), low and wide, as plain cards."""
    from ..nature.bushes import grow_bush
    sk = grow_bush(dict(height=1.25 * R, canopy=2.4 * R, density=0.9, flowers=14), random.Random(seed))
    for pos, rot, scale, card in zip(sk.leaf_pos, sk.leaf_rot, sk.leaf_scale, sk.leaf_card):
        M = Euler(rot, "XYZ").to_matrix()
        o = c + Vector(pos)
        if card == 0:                                      # a leaf: stem at the spot, growing along +Y, tip dipping
            rows = ((0.0, 0.0), (0.5, -0.04), (1.0, -0.2))
            for (v0, z0), (v1, z1) in zip(rows, rows[1:]):
                q = [(-0.4, v0, z0), (0.4, v0, z0), (0.4, v1, z1), (-0.4, v1, z1)]
                _face(P, [o + M @ Vector((x * scale[0], y * scale[1], z * scale[2])) for x, y, z in q],
                      [((0.5 + x) / 2, y) for x, y, _z in q], mat)
        else:                                              # a flower: round the spot, facing +Z
            q = [(-0.48, -0.48), (0.48, -0.48), (0.48, 0.48), (-0.48, 0.48)]
            _face(P, [o + M @ Vector((x * scale[0], y * scale[1], 0.0)) for x, y in q],
                  [((1.5 + x) / 2, 0.5 + y) for x, y in q], mat)


def fern(P, c, R, h, mat, seed):
    """nature/fern's fronds fitted to radius R and height h."""
    from ..nature import fern as nf
    fr = nf.fronds(18, 1.0, seed)
    pts = [p for rows, _L in fr for row in rows for p in row]
    sxy, sz = R / max(math.hypot(p.x, p.y) for p in pts), h / max(p.z for p in pts)
    for rows, _L in fr:
        w = [[c + Vector((p.x * sxy, p.y * sxy, p.z * sz)) for p in row] for row in rows]
        last = len(w) - 1
        for k in range(last):
            for i in range(2):
                _face(P, [w[k][i], w[k][i + 1], w[k + 1][i + 1], w[k + 1][i]],
                      [(i / 2, k / last), ((i + 1) / 2, k / last), ((i + 1) / 2, (k + 1) / last),
                       (i / 2, (k + 1) / last)], mat)


def grass(P, rng, c, R, h, mat, seed):
    """A dense clump of nature/grass's tufts, the outer ones leaning out."""
    from ..nature import grass as ng
    tufts = max(7, min(22, int(R * R * 260)))
    for k in range(tufts):
        r = R * 0.75 * math.sqrt((k + 0.5) / tufts)
        a = k * 2.39996
        base = c + Vector((r * math.cos(a), r * math.sin(a), 0.0))
        lean = base - c
        for _d, tip, left, right, t in ng.blades(h * rng.uniform(0.75, 1.05), 8, 1.3, seed * 50 + k, 0.1):
            uc, vm = (t["u0"] + t["u1"]) / 2, t["v0"] + ng.MID * (t["v1"] - t["v0"])
            pts = [Vector(), left, tip, right]
            pts = [base + p + lean * (0.9 * p.z / h) for p in pts]
            _face(P, [pts[0], pts[1], pts[2]], [(uc, t["v0"]), (t["u0"], vm), (uc, t["v1"])], mat)
            _face(P, [pts[0], pts[2], pts[3]], [(uc, t["v0"]), (uc, t["v1"]), (t["u1"], vm)], mat)


def stem(P, c, r, h, mat, n=8):
    base = len(P.verts)
    for z, k in ((-0.01, 1.15), (h, 0.85)):
        P.verts += [(c.x + r * k * math.cos(math.tau * i / n), c.y + r * k * math.sin(math.tau * i / n), c.z + z)
                    for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        P.smooth.append(len(P.faces))
        P.faces.append([base + i, base + j, base + n + j, base + n + i])
        P.uvs.append([(0.0, 0.0)] * 4)
        P.mats.append(mat)


def spots(ax, ay, spread):
    """Where the plants stand: one in the middle, or a row along a long planter (plants `spread` x the short half)."""
    long, short = (ax, ay) if ax >= ay else (ay, ax)
    n = max(1, int(round(long / (short * spread))))
    d = Vector((1, 0, 0)) if ax >= ay else Vector((0, 1, 0))
    return [d * (long * ((2 * k + 1) / n - 1)) for k in range(n)], short


def build(g, B, slots):
    """The plants of planter body B -> Parts: (cards, the cards only LOD0 has, solid cores and stems, far stand-ins)."""
    P, F = pb.parts(g.seed + 2), pb.parts(g.seed + 3)
    P.near, P.core = pb.parts(g.seed + 4), pb.parts(g.seed + 5)
    out = (P, P.near, P.core, F)
    if g.plant == "NONE":
        return out
    rng = random.Random(g.seed * 7 + 1)
    ax, ay = B.opening()
    z = B.soil_z
    k = g.plant_size
    ctx = SimpleNamespace(leaf=lambda: slots(pm.LEAVES_DARK), core=lambda: slots(pm.CORE),
                          far=lambda: slots(pm.CLIPPED_FAR))
    if g.plant == "HEDGE":
        if B.round:
            R = min(ax, ay)
            ball(P, rng, Vector((0, 0, z + R * 0.35)), R * 1.02, ctx.core(), ctx.leaf(), 1.1 * k)
            _blob(F, rng, Vector((0, 0, z + R * 0.35)), R, R * 1.1 * k, ctx.far(), 1, 0.06, _leaf_tile(R * 0.34))
        else:
            h = min(max(0.8 * min(ax, ay) * 2, 0.22), 0.7) * k
            hedge(P, rng, Vector((0, 0, z)), ax * 1.0, ay * 1.0, h, ctx.core(), ctx.leaf())
            F.box(Vector((0, 0, z + h / 2)), Vector((1, 0, 0)), Vector((0, 1, 0)), 2 * ax, 2 * ay, h, ctx.far(),
                  uv="metric")
            _scale_uvs(F, 6, 1.0 / 0.7)
        return out
    spread = {"FERN": 1.3, "GRASS": 1.0, "FLOWERS": 1.15, "BALL": 1.15, "CONE": 1.25, "STANDARD": 1.9}[g.plant]
    at, R = spots(ax, ay, spread)
    for i, p in enumerate(at):
        c = Vector((p.x, p.y, z - 0.005))
        seed = g.seed * 31 + i
        if g.plant == "FERN":
            h = max(R * 1.3, 0.12) * k
            fern(P, c, R * 1.75 * k, h, slots("Nature_FernFrond"), seed)
            _blob(F, rng, c + UP * h * 0.3, R * 1.1 * k, h * 0.5, slots(pm.FAR), 1)
        elif g.plant == "GRASS":
            h = min(max(R * 2.2, 0.28), 0.85) * k
            grass(P, rng, c, R, h, slots("Nature_GrassBlades"), seed)
            _blob(F, rng, c + UP * h * 0.3, R * 0.95, h * 0.5, slots(pm.FAR), 1, 0.12)
        elif g.plant == "FLOWERS":
            flowers(P, rng, c, R * 1.3 * k, slots(pm.LEAVES), seed)
            _blob(F, rng, c + UP * R * 0.5 * k, R * 1.35 * k, R * 0.95 * k, slots(pm.FAR_LIGHT), 1)
        elif g.plant == "BALL":
            r = R * 1.12 * k
            ball(P, rng, c + UP * r * 0.82, r, ctx.core(), ctx.leaf())
            _blob(F, rng, c + UP * r * 0.82, r, r, ctx.far(), 1, 0.06, _leaf_tile(r * 0.34))
        elif g.plant == "CONE":
            r = R * 0.98 * k
            h = max(3.4 * r, 0.5 * k)
            cone(P, rng, c, r, h, ctx.core(), ctx.leaf())
            _cone(F, c, r, h, ctx.far(), 7, _leaf_tile(r * 0.34))
        elif g.plant == "STANDARD":
            r = max(R * 1.1, 0.16) * k
            h = max(0.55, 2.6 * R) * k
            stem(P.core, c, max(0.012, r * 0.07), h, slots(pm.STEM))
            ball(P, rng, c + UP * (h + r * 0.8), r, ctx.core(), ctx.leaf())
            stem(F, c, max(0.012, r * 0.07), h, slots(pm.STEM), 4)
            _blob(F, rng, c + UP * (h + r * 0.8), r, r, ctx.far(), 1, 0.06, _leaf_tile(r * 0.34))
    return out
