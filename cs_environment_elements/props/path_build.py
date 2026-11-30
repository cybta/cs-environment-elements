"""Geometry of the garden path (props/garden_path.py): stones or slabs laid along a curve.

Everything is laid out flat first, in the path's own plan: s = metres along the curve, x = metres to its right.

    stones   irregular flagstones that fit each other like a puzzle: the cells of a weighted Voronoi pattern
             (rows of one to a few stones, small ones pushed in at the edges), pulled apart by the joint, their
             corners broken off. Bending the plan along the curve keeps the joints even round a bend.
    slabs    rectangles across the path, kept square (never bent), spaced by the gap. In a bend the gap opens just
             enough that their inner corners don't touch, and it is evened out so the last slab ends the path.

Each piece is then set on the ground as one rigid stone: the height and slope under it come from the curve or from
the scene below. No undersides: the edges go into the ground.
"""

import math
import random

import bpy
from mathutils import Vector

from ..buildings.bridge_path import BEZIER_SAMPLES, WATERY, Path, _bezier

DOWN = Vector((0.0, 0.0, -1.0))
MAX_PIECES = 6000


# --------------------------------------------------------------------------
# Curve
# --------------------------------------------------------------------------

class GardenPath(Path):
    """A spline measured by distance, with the curve's radius (Alt+S) as a width factor along it. A closed
    (cyclic) one goes round: s runs on past either end."""

    def __init__(self, pts, radii, closed=False):
        super().__init__(pts)
        self.closed = closed
        self.radii = [radii[0]]
        last = Vector(pts[0])
        for p, r in zip(pts[1:], radii[1:]):            # the same points Path keeps
            if (Vector(p) - last).length > 1e-4:
                last = Vector(p)
                self.radii.append(r)

    def _seg(self, s):
        return super()._seg(s % self.length if self.closed else s)

    def point(self, s):
        return super().point(s % self.length if self.closed else s)

    def tangent(self, s, d=0.25):
        if not self.closed:
            return super().tangent(s, d)
        d = min(d, self.length / 4)
        t = self.point(s + d) - self.point(s - d)
        return t.normalized() if t.length > 1e-9 else Vector((0.0, 1.0, 0.0))

    def radius(self, s):
        i, s = self._seg(s)
        seg = self.cum[i + 1] - self.cum[i]
        t = (s - self.cum[i]) / seg if seg > 0 else 0.0
        return self.radii[i] * (1 - t) + self.radii[i + 1] * t


def curve_paths(ob, context=None):
    """One GardenPath per spline of the curve (world space)."""
    out, M = [], ob.matrix_world
    for sp in ob.data.splines:
        pts, rad = [], []
        if sp.type == "BEZIER":
            bp = sp.bezier_points
            n = len(bp)
            if n < 2:
                continue
            for i in range(n if sp.use_cyclic_u else n - 1):
                a, b = bp[i], bp[(i + 1) % n]
                pts += _bezier(M @ a.co, M @ a.handle_right, M @ b.handle_left, M @ b.co, BEZIER_SAMPLES)
                rad += [a.radius + (b.radius - a.radius) * k / BEZIER_SAMPLES for k in range(BEZIER_SAMPLES)]
            e = bp[0 if sp.use_cyclic_u else n - 1]
            pts.append(M @ e.co)
            rad.append(e.radius)
        else:
            src = list(sp.points)
            if len(src) < 2:
                continue
            if sp.type == "NURBS":                      # close enough for a path: smooth through its points
                P, n = [M @ p.co.to_3d() for p in src], len(src)
                near = (lambda i: i % n) if sp.use_cyclic_u else (lambda i: min(max(i, 0), n - 1))
                for i in range(n if sp.use_cyclic_u else n - 1):
                    a, c, b, j = P[near(i - 1)], P[near(i + 1)], P[near(i + 2)], near(i + 1)
                    pts += _bezier(P[i], P[i] + (c - a) / 6, c - (b - P[i]) / 6, c, 24)
                    rad += [src[i].radius + (src[j].radius - src[i].radius) * k / 24 for k in range(24)]
            else:
                pts = [M @ p.co.to_3d() for p in (src if sp.use_cyclic_u else src[:-1])]
                rad = [p.radius for p in (src if sp.use_cyclic_u else src[:-1])]
            end = src[0 if sp.use_cyclic_u else -1]
            pts.append(M @ end.co.to_3d())
            rad.append(end.radius)
        if sum((b - a).length for a, b in zip(pts, pts[1:])) > 0.05:
            out.append(GardenPath(pts, rad, sp.use_cyclic_u))
    return out


# --------------------------------------------------------------------------
# Plan: flagstones
# --------------------------------------------------------------------------

def _cut(poly, nx, ny, d):
    """Keep the part of a convex polygon where nx*s + ny*x <= d."""
    out = []
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        da, db = nx * ax + ny * ay - d, nx * bx + ny * by - d
        if da <= 0:
            out.append((ax, ay))
        if (da < 0 < db) or (db < 0 < da):
            t = da / (da - db)
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return out


def area(poly):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2


def _clean(poly, least):
    """Merge corners closer than `least`."""
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > least:
            out.append(p)
    while len(out) > 3 and math.dist(out[0], out[-1]) <= least:
        out.pop()
    return out


def _chip(poly, rng, size, rough):
    """Break the corners off and knock the long edges about a little."""
    out, n = [], len(poly)
    for i, p in enumerate(poly):
        a, b = poly[i - 1], poly[(i + 1) % n]
        la, lb = math.dist(p, a), math.dist(p, b)
        ka = min(0.34, size * rng.uniform(0.07, 0.17) / la)
        kb = min(0.34, size * rng.uniform(0.07, 0.17) / lb)
        if rng.random() < 0.85:
            out.append((p[0] + (a[0] - p[0]) * ka, p[1] + (a[1] - p[1]) * ka))
            out.append((p[0] + (b[0] - p[0]) * kb, p[1] + (b[1] - p[1]) * kb))
        else:
            out.append(p)
        if lb > size * 0.55:                            # a long edge: one knock in (never out, the joint stays)
            t, k = rng.uniform(0.4, 0.6), rng.uniform(0.0, 0.055) * size * rough
            ex, ey = (b[0] - p[0]) / lb, (b[1] - p[1]) / lb
            out.append((p[0] + (b[0] - p[0]) * t - ey * k, p[1] + (b[1] - p[1]) * t + ex * k))
    return out


def plan_stones(path, g, rng):
    """[(outline, plain outline)] of flagstones in (s, x), counter-clockwise."""
    L, size, half = path.length, g.stone, g.width / 2
    closed = path.closed
    seeds, start = [], size * 0.25
    s, stop = start, start + L - size * 0.5 if closed else L - size * 0.1
    while s < stop and len(seeds) < MAX_PIECES:
        hw = half * path.radius(s)
        k = 2 * hw / size
        n = max(1, int(k) + (1 if rng.random() < k - int(k) - 0.12 else 0))
        if n > 1 and rng.random() < 0.28 * g.irregular:          # now and then one big stone across
            n -= 1
        pitch = size * rng.uniform(1 - 0.28 * g.irregular, 1 + 0.18 * g.irregular) * (0.82 if n == 1 and k > 1.4 else 1)
        shift = rng.uniform(-0.2, 0.2) * g.irregular
        for i in range(n):
            x = ((i + 0.5 + shift * (n > 1)) / n - 0.5) * 2 * hw
            seeds.append((s + rng.uniform(-0.28, 0.28) * pitch * g.irregular * (n > 1),
                          x + rng.uniform(-0.2, 0.2) * g.irregular * 2 * hw / n, 0.0))
        if rng.random() < g.small:
            seeds.append((s + pitch * rng.uniform(0.35, 0.65), rng.choice((-1, 1)) * hw * rng.uniform(0.62, 0.95),
                          -(size * rng.uniform(0.28, 0.42)) ** 2))
        s += pitch
    out, j0 = [], 0
    reach = size * 2.6 + g.width
    ghosts = []
    if closed:                                          # the rows just go round: the last ones meet the first
        k = L / (s - start) if s >= stop and s > start else 1.0
        seeds = [((q - start) * k, x, w) for q, x, w in seeds]
        ghosts = [(q + n * L, x, w, False) for m in range(1, math.ceil(reach * 2 / L) + 2) for n in (m, -m)
                  for q, x, w in seeds if -reach * 2 < q + n * L < L + reach * 2]
    seeds = sorted([(*q, True) for q in seeds] + ghosts)
    for i, (si, xi, wi, real) in enumerate(seeds):
        if not real:
            continue
        hw = half * path.radius(si)
        far = size * 1.6
        a, b = (si - far, si + far) if closed else (max(0.0, si - far), min(L, si + far))
        poly = [(a, -hw * 2), (b, -hw * 2), (b, hw * 2), (a, hw * 2)]
        for sg in (1, -1):                              # ragged outer edges
            lean = rng.uniform(-0.12, 0.12) * g.irregular
            d = hw * (1 - rng.uniform(0, 0.14) * g.irregular)
            poly = _cut(poly, lean, sg, d + lean * si)
        while seeds[j0][0] < si - reach:
            j0 += 1
        for j in range(j0, len(seeds)):
            sj, xj, wj, _ = seeds[j]
            if sj > si + reach or not poly:
                break
            D = math.hypot(sj - si, xj - xi)
            if j == i or D < 1e-6:
                continue
            nx, ny = (sj - si) / D, (xj - xi) / D
            d = (D * D + wi - wj) / (2 * D) - g.joint / 2
            poly = _cut(poly, nx, ny, nx * si + ny * xi + d)
        poly = _clean(poly, size * 0.06) if len(poly) >= 3 else []
        if len(poly) < 3 or area(poly) < (size * 0.14) ** 2:
            continue
        out.append((_chip(poly, rng, math.sqrt(area(poly)), g.irregular), poly))
    return out


# --------------------------------------------------------------------------
# Plan: slabs
# --------------------------------------------------------------------------

def _march(path, g, gap, limit):
    """Slab centres from the start of the path, and where the last slab ends."""
    half, s, out = g.slab / 2, g.slab / 2, [g.slab / 2]

    def step_from(s):
        hw = g.width / 2 * path.radius(s)
        step = g.slab + gap
        for _ in range(3):                              # a bend brings the inner corners together: step further
            a, b = path.tangent(s).xy, path.tangent(s + step).xy
            turn = abs(a.angle(b, 0.0)) if a.length > 1e-6 and b.length > 1e-6 else 0.0
            step = max(g.slab + gap, g.slab + gap * 0.35 + turn * hw)
        return step

    step = step_from(s)
    while len(out) < limit:
        after = step_from(s + step)
        room = after - half if path.closed else half    # round a ring: room for the gap to the first slab
        if s + step + room > path.length + 1e-4:
            break
        s += step
        out.append(s)
        step = after
    return out, out[-1] + half


def plan_slabs(path, g, rng):
    """[(s, across, along, turn, shift)]"""
    if path.length < g.slab:
        return []
    cen, _ = _march(path, g, g.gap, MAX_PIECES)
    lo, hi = g.gap, g.gap * 1.8 + 0.1                   # widen the gap until the same slabs just reach the end
    for _ in range(18):
        mid = (lo + hi) / 2
        c, _ = _march(path, g, mid, MAX_PIECES)
        if len(c) >= len(cen):
            lo, cen = mid, c
        else:
            hi = mid
    k = g.irregular
    return [(s, g.width * path.radius(s) * (1 + rng.uniform(-0.04, 0.04) * k), g.slab * (1 + rng.uniform(-0.05, 0.05) * k),
             rng.uniform(-0.05, 0.05) * k, rng.uniform(-0.04, 0.04) * k * g.width) for s in cen]


# --------------------------------------------------------------------------
# Ground
# --------------------------------------------------------------------------

class Ground:
    """Height under a spot: the curve's own, or whatever the scene has below it."""

    def __init__(self, context, mode):
        self.scene = context.scene
        self.dg = context.evaluated_depsgraph_get() if mode == "SCENE" else None

    @staticmethod
    def _passes(ob):
        if ob is None or ob.get("lod", 0) != 0 or ob.get("garden_path_part"):
            return True
        names = [ob.name.lower()] + [m.name.lower() for m in getattr(ob.data, "materials", []) if m]
        return any(w in n for n in names for w in WATERY)

    def z(self, p, default):
        if self.dg is None:
            return default
        o = Vector((p.x, p.y, default + 2.0))
        for _ in range(24):
            hit, loc, n, _i, ob, _m = self.scene.ray_cast(self.dg, o, DOWN, distance=60.0)
            if not hit:
                return default
            if not self._passes(ob) and abs(n.z) > 0.3:
                return loc.z
            o = loc + DOWN * 0.005
        return default


class Bed:
    """The plane one piece lies on: z(p) over its whole outline."""

    def __init__(self, ground, path, s, centre, along, across):
        _, t, r = path.frame(s)
        t2 = Vector((t.x, t.y, 0.0))
        t2 = t2.normalized() if t2.length > 1e-6 else Vector((0.0, 1.0, 0.0))
        a, b = max(along, 0.05), max(across, 0.05)
        pz = lambda q: path.point(q).z
        z0 = ground.z(centre, pz(s))
        za, zb = ground.z(centre + t2 * a, pz(s + a)), ground.z(centre - t2 * a, pz(s - a))
        zr, zl = ground.z(centre + r * b, pz(s)), ground.z(centre - r * b, pz(s))
        lim = lambda v: max(-1.0, min(1.0, v))
        self.c, self.t, self.r = centre, t2, r
        self.kt, self.kr = lim((za - zb) / (2 * a)), lim((zr - zl) / (2 * b))
        self.z0 = (z0 * 2 + za + zb + zr + zl) / 6 if ground.dg is not None else z0

    def z(self, p):
        d = p - self.c
        return self.z0 + (d.x * self.t.x + d.y * self.t.y) * self.kt + (d.x * self.r.x + d.y * self.r.y) * self.kr


# --------------------------------------------------------------------------
# Meshes
# --------------------------------------------------------------------------

class Geo:
    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def ring(self, pts):
        b = len(self.v)
        self.v += pts
        return list(range(b, b + len(pts)))

    def face(self, idx, uvs):
        self.f.append(idx)
        self.uv += uvs


def _piece(geo, far, outline, plain, centre, bed, rise, embed, bevel, rng, rough, uv_turn, dome):
    """One stone. outline / plain: world (x, y) corners, counter-clockwise; rough 0 = a cut slab."""
    cs, sn = math.cos(uv_turn), math.sin(uv_turn)
    ou, ov = rng.random() * 8, rng.random() * 8

    def uv(p, out=0.0):                                 # the sides carry on the top's picture over the edge
        d = p.xy - centre.xy
        if out:
            d = d * (1 + out / max(d.length, 1e-4))
        return (d.x * cs - d.y * sn + ou, d.x * sn + d.y * cs + ov)

    tilt = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.022 * rough
    top = lambda p: bed.z(p) + rise + (p.x - centre.x) * tilt.x + (p.y - centre.y) * tilt.y
    lo, mid, hi, tu, mu, lu = [], [], [], [], [], []
    for p in outline:
        p = Vector((p[0], p[1], 0.0))
        d = centre - p
        d.z = 0.0
        k = bevel * (1 + rng.uniform(-0.35, 0.6) * rough)
        q = p + d.normalized() * min(k * 1.15, d.length * 0.4)
        lo.append(Vector((p.x, p.y, bed.z(p) - embed)))
        mid.append(Vector((p.x, p.y, max(top(p) - k, bed.z(p) + 0.003))))
        hi.append(Vector((q.x, q.y, top(q) + rng.uniform(-0.007, 0.005) * rough)))
        tu.append(uv(q))
        mu.append(uv(p))
        lu.append(uv(p, embed + rise - bevel))
    n = len(outline)
    a, b, c = geo.ring(lo), geo.ring(mid), geo.ring(hi)
    for i in range(n):
        j = (i + 1) % n
        geo.face([a[i], a[j], b[j], b[i]], [lu[i], lu[j], mu[j], mu[i]])
        geo.face([b[i], b[j], c[j], c[i]], [mu[i], mu[j], tu[j], tu[i]])
    if dome and n > 4:
        m = geo.ring([Vector((centre.x, centre.y, top(centre) + rng.uniform(-0.010, 0.012) * rough))])[0]
        for i in range(n):
            j = (i + 1) % n
            geo.face([c[i], c[j], m], [tu[i], tu[j], uv(centre)])
    else:
        geo.face(c, tu)
    flat = [Vector((p[0], p[1], 0.0)) for p in plain]   # far stand-in: only the top
    far.face(far.ring([Vector((p.x, p.y, top(p))) for p in flat]), [uv(p) for p in flat])


def _ccw(pts):
    s = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return pts if s > 0 else pts[::-1]


def _covered(c, earlier):
    """Is this spot on a path already laid (a fork or a crossing of the same curve)?"""
    for pts, half in earlier:
        for p in pts:
            if abs(p.x - c.x) < half and abs(p.y - c.y) < half and (p.x - c.x) ** 2 + (p.y - c.y) ** 2 < half * half:
                return True
    return False


def build(context, curve, g):
    """-> (near Geo, far Geo, pieces, total length, warnings), in world space."""
    geo, far, count, total, warn = Geo(), Geo(), 0, 0.0, []
    ground = Ground(context, g.ground)
    earlier = []
    for k, path in enumerate(curve_paths(curve, context)):
        rng = random.Random(g.seed * 7919 + k)
        total += path.length
        if g.style == "STONES":
            todo = []
            for outline, plain in plan_stones(path, g, rng):
                s = sum(p[0] for p in plain) / len(plain)
                x = sum(p[1] for p in plain) / len(plain)
                w = lambda pts: _ccw([tuple(path.at(q, v).xy) for q, v in pts])
                half_s = (max(p[0] for p in plain) - min(p[0] for p in plain)) / 2
                half_x = (max(p[1] for p in plain) - min(p[1] for p in plain)) / 2
                todo.append((s, path.at(s, x), w(outline), w(plain), half_s * 0.7, half_x * 0.7, rng.uniform(0, 6.283)))
        else:
            todo = []
            for s, across, along, turn, shift in plan_slabs(path, g, rng):
                p, t, r = path.frame(s)
                r2 = Vector((r.x * math.cos(turn) - r.y * math.sin(turn), r.x * math.sin(turn) + r.y * math.cos(turn), 0.0))
                t2 = Vector((-r2.y, r2.x, 0.0))
                c = p + r * shift
                q = [tuple((c + r2 * (i * across / 2) + t2 * (j * along / 2)).xy)
                     for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                todo.append((s, c, _ccw(q), _ccw(q), along * 0.4, across * 0.4, -math.atan2(r2.y, r2.x)))
        tight = False
        for s, c, outline, plain, hs, hx, turn in todo:
            if earlier and _covered(c, earlier):
                continue
            if count >= MAX_PIECES:
                warn.append(f"stopped at {MAX_PIECES} pieces")
                break
            bed = Bed(ground, path, s, c, hs, hx)
            stones = g.style == "STONES"
            rise = g.rise * (rng.uniform(0.75, 1.15) if stones else 1 + rng.uniform(-0.12, 0.12) * g.irregular)
            bevel = min(g.rise * 0.45, 0.016) if stones else min(0.007, g.rise * 0.4)
            _piece(geo, far, outline, plain, c, bed, rise, g.embed, bevel, rng, 1.0 if stones else 0.0, turn, stones)
            count += 1
        for q in range(1, int(path.length / 0.5)):      # a bend tighter than half the path's width folds stones
            a, b = path.tangent(q * 0.5 - 0.25).xy, path.tangent(q * 0.5 + 0.25).xy
            if a.length > 1e-6 and b.length > 1e-6 and a.angle(b, 0.0) / 0.5 * g.width / 2 * path.radius(q * 0.5) > 1.0:
                tight = True
        if tight:
            warn.append("a bend is tighter than half the path's width")
        step = max(1, int(len(path.pts) / max(1, path.length / 0.15)))
        earlier.append((path.pts[::step], g.width / 2 * 0.98))
    return geo, far, count, total, warn


def fill(me, geo, origin, crease=None):
    """Put the geometry into an existing mesh (its materials stay)."""
    me.clear_geometry()
    me.from_pydata([tuple(v - origin) for v in geo.v], [], geo.f)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for p in geo.uv for c in p])
    if crease is not None:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(crease))
    me.update()


def triangles(geo):
    return sum(len(f) - 2 for f in geo.f)
