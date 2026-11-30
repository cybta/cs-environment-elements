"""Geometry of the planters (props/planter.py): a body lofted up a profile on a round or rounded-square footprint, its
wall, rim and planting surface, on the ground, on a recessed plinth or on legs.

  CUBE / TROUGH   square / long box                         TAPER    square, narrower at the foot
  ROUND           cylinder                                  POT      classic pot with a collar
  ROUNDED         bellied pot                               BOWL     low wide bowl

Profiles are [(inset from the widest footprint, height)], bottom to top; one list per stretch that shades as one
(vertices shared inside it, a crease between stretches). Oak: the square ones are level boards between black steel
corner posts under an oak rim, the round ones upright staves with V joints and two steel hoops, every board mapped
onto one board of the oak sheet. LODs: the near body up to LOD1, a plain one (12 sides, no boards) from LOD2.
Origin: the ground, the middle; troughs run along X.
"""

import math
import random

from mathutils import Vector

from ..buildings import bridge_geom as bg
from ..buildings import fence_geom as fg
from . import planter_mats as pm
from .pergola_build import oak_boards, oak_slat

UP = Vector((0, 0, 1))
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
SEGS, SEGS_FAR = 32, 12
SOIL_DOWN = 0.035            # the planting surface under the rim
POST, GAP = 0.032, 0.006     # oak boxes: steel corner posts, the gap between boards
PLINTH_H, PLINTH_IN = 0.03, 0.03
SQUARE = ("CUBE", "TROUGH", "TAPER")


def parts(seed):
    P = fg.Parts(random.Random(seed))
    P.smooth = []
    return P


def is_round(shape):
    return shape not in SQUARE


def dims(g):
    """(length, width, height) of the body."""
    if g.shape == "TROUGH":
        return g.length, g.width, g.height
    return g.size, g.size, g.height


class Body:
    def __init__(self, g, slots):
        self.g, self.slots = g, slots
        self.L, self.W, self.H = dims(g)
        self.round = is_round(g.shape)
        self.half = min(self.L, self.W) / 2
        self.t = min(pm.SPEC[g.material][5], self.half * 0.25)
        self.wood = g.material in pm.WOODS
        self.z0 = {"NONE": 0.0, "PLINTH": PLINTH_H, "LEGS": g.leg_height}[g.foot]
        self.rng = random.Random(g.seed * 13 + 5)
        self.curve = self._curve()
        self.soil_z = self.z0 + self.H - min(SOIL_DOWN, self.H * 0.2)

    # -- profile -----------------------------------------------------------------------
    def _curve(self):
        """Outer profile stretches [(inset, z above the body's foot)]; the last point is the rim's outer edge."""
        R, H, s = self.half, self.H, self.g.shape
        if s == "TAPER":
            return [[(R * 0.32, 0.0), (0.0, H)]]
        if s == "POT":
            zc = H - min(0.22 * H, 0.12)                   # the collar
            lip = min(0.07 * R, 0.02)
            return [[(R * 0.36, 0.0), (R * 0.1 + lip, zc)], [(R * 0.1 + lip, zc), (R * 0.06, zc)],
                    [(R * 0.06, zc), (0.0, H)]]
        if s == "ROUNDED":
            def r(t):
                if t < 0.58:
                    return 0.6 + 0.4 * math.sin(math.pi / 2 * t / 0.58)
                return 1.0 - 0.2 * (1 - math.cos(math.pi / 2 * (t - 0.58) / 0.42))
            return [[(R * (1 - r(k / 10)), H * k / 10) for k in range(11)]]
        if s == "BOWL":
            return [[(R * (1 - (0.42 + 0.58 * math.sin(math.pi / 2 * (k / 8) ** 0.8))), H * k / 8) for k in range(9)]]
        return [[(0.0, 0.0), (0.0, H)]]

    def inset(self, z):
        """The outer profile's inset at height z above the body's foot."""
        pts = [p for strip in self.curve for p in strip]
        for (f0, z0), (f1, z1) in zip(pts, pts[1:]):
            if z0 <= z <= z1 and z1 > z0:
                return f0 + (f1 - f0) * (z - z0) / (z1 - z0)
        return pts[-1][0]

    def opening(self):
        """Half sizes of the planting surface (along X, along Y)."""
        f = self.inset(self.soil_z - self.z0) + self.t
        return self.L / 2 - f, self.W / 2 - f

    # -- rings --------------------------------------------------------------------------
    def ring(self, f, n=SEGS):
        """Footprint inset by f -> (counter-clockwise points, sides that are part of a curve). Starts at the back."""
        if self.round:
            r = max(self.half - f, 0.005)
            return [Vector((-r * math.sin(math.tau * k / n), r * math.cos(math.tau * k / n), 0.0))
                    for k in range(n)], set(range(n))
        r = 0.004 if self.g.material in pm.METALS else 0.014
        pts, rounds = bg.rounded_ring(Vector(), -X, -Y, self.L - 2 * f, self.W - 2 * f, r, 2 if n >= SEGS else 0)
        return pts, set(rounds)

    def loft(self, P, strip, mat, uv=1.0, n=SEGS, inward=False):
        """Carry the footprint up one profile stretch [(inset, z)], vertices shared. U is the same all the way up (the
        distance round the widest ring), V the distance along the profile; round ones repeat a whole number of times
        round, so there is no seam."""
        rings = [self.ring(f, n) for f, _z in strip]
        curved = rings[0][1]
        m = len(rings[0][0])
        wide = max((r[0] for r in rings), key=lambda pts: sum((pts[i] - pts[i - 1]).length for i in range(m)))
        us = [0.0]
        for i in range(m):
            us.append(us[-1] + (wide[(i + 1) % m] - wide[i]).length)
        k = uv
        if self.round:
            per = pm.tile_u(self.g.material)
            full = math.tau * self.half * uv * per         # repeats round the widest part
            k = uv * max(1, round(full)) / full
            us = [u * (math.tau * self.half) / us[-1] for u in us]
        base = []
        for (pts, _c), (_f, z) in zip(rings, strip):
            base.append(len(P.verts))
            P.verts += [(p.x, p.y, z) for p in pts]
        v = strip[0][1]
        for a in range(len(strip) - 1):
            (f0, z0), (f1, z1) = strip[a], strip[a + 1]
            v1 = v + math.hypot(f1 - f0, z1 - z0)
            for i in range(m):
                j = (i + 1) % m
                mid = (rings[a][0][i] + rings[a][0][j]) / 2
                d = (rings[a][0][j] - rings[a][0][i])
                out = Vector((d.y, -d.x, 0.0)) if d.length > 1e-9 else Vector((mid.x, mid.y, 0.0))
                out.normalize()
                want = out * (z1 - z0) + UP * (f1 - f0)     # outward, tipped with the slope
                fi = bg._add(P, [base[a] + i, base[a] + j, base[a + 1] + j, base[a + 1] + i],
                             [(us[i] * k, v * k), (us[i + 1] * k, v * k), (us[i + 1] * k, v1 * k), (us[i] * k, v1 * k)],
                             mat, -want if inward else want)
                if i in curved:
                    P.smooth.append(fi)
            v = v1

    def flat(self, P, f, z, mat, uv=1.0, up=True, n=SEGS):
        pts, _c = self.ring(f, n)
        b = len(P.verts)
        P.verts += [(p.x, p.y, z) for p in pts]
        bg._add(P, list(range(b, b + len(pts))), [(p.x * uv, p.y * uv) for p in pts], mat, UP if up else -UP)

    # -- body ----------------------------------------------------------------------------
    def lift(self, strip):
        return [(f, z + self.z0) for f, z in strip]

    def rim(self, P, mat, uv, n, e=0.004):
        """Eased rim, its top, and the wall's inside down to just under the planting surface."""
        top = self.z0 + self.H
        f = self.curve[-1][-1][0]
        e = min(e, self.t * 0.3)
        fi = self.inset(self.soil_z - self.z0)
        self.loft(P, [(f, top - e), (f + e, top)], mat, uv, n)
        b_out, _c = self.ring(f + e, n)
        b_in, _c = self.ring(f + self.t, n)
        base = len(P.verts)
        P.verts += [(p.x, p.y, top) for p in b_out] + [(p.x, p.y, top) for p in b_in]
        m = len(b_out)
        for i in range(m):
            j = (i + 1) % m
            q = [base + i, base + j, base + m + j, base + m + i]
            bg._add(P, q, [(P.verts[v][0] * uv, P.verts[v][1] * uv) for v in q], mat, UP)
        self.loft(P, [(fi + self.t, self.soil_z - 0.01), (f + self.t, top)], mat, uv, n, inward=True)

    def surface(self, n):
        """The planting surface, a mesh of its own: the LODs' culling must not judge it (its middle can be under a
        stem and its corners under the rim, and the one face would go)."""
        P = parts(self.g.seed)
        name, uv = next((t[3], t[4]) for t in pm.TOPS if t[0] == self.g.top)
        f = self.inset(self.soil_z - self.z0) + self.t - 0.002
        self.flat(P, f, self.soil_z, self.slots(name), uv, True, n)
        return P

    def plain(self, P, mat, n, uv):
        last = len(self.curve) - 1
        e = min(0.004, self.t * 0.3)
        for k, strip in enumerate(self.curve):
            s = list(strip)
            if k == last:                                   # stop where the eased rim begins
                s[-1] = (s[-1][0], s[-1][1] - e)
            self.loft(P, self.lift(s), mat, uv, n)
        self.rim(P, mat, uv, n, e)
        if self.z0 > 0:
            self.flat(P, self.curve[0][0][0], self.z0, mat, uv, up=False, n=n)

    def build(self):
        """-> the near body (Parts)."""
        P = parts(self.g.seed)
        uv = pm.SPEC[self.g.material][4]
        mat = self.slots.body()
        if not self.wood:
            self.plain(P, mat, SEGS, uv)
        elif self.round:
            self.staves(P, mat)
        else:
            self.boards(P, mat)
        self.feet(P)
        return P

    def build_far(self):
        P = parts(self.g.seed)
        uv, mat = pm.SPEC[self.g.material][4], self.slots.body()
        near = self.curve
        self.curve = [s if len(s) <= 3 else [s[0], s[len(s) // 3], s[2 * len(s) // 3], s[-1]] for s in near]
        if not self.wood:
            self.plain(P, mat, SEGS_FAR, uv)
        elif self.round:
            self.staves(P, mat, far=True)
        else:
            self.boards(P, mat, far=True)
        self.feet(P)
        self.curve = near
        return P

    # -- oak -----------------------------------------------------------------------------
    def board(self, P, quad_out, quad_in, mat, front=False):
        """A board: two quads [low start, low end, high end, high start] (outer and inner face), every face mapped onto
        one board of the oak sheet with the grain along the start-end direction. front: the outer face only."""
        u0, u1 = self.rng.choice(oak_boards())
        off = self.rng.uniform(0.0, 4.0)
        a, b, c, d = quad_out
        e, f, g, h = quad_in
        grain = (b - a).normalized()
        mid = sum(quad_out + quad_in, Vector()) / 8
        faces = (([a, b, c, d], (0, 0, 1, 1)), ([e, f, g, h], (0, 0, 1, 1)), ([a, b, f, e], (0, 0, .2, .2)),
                 ([d, c, g, h], (1, 1, .8, .8)), ([a, d, h, e], (0, 1, 1, 0)), ([b, c, g, f], (0, 1, 1, 0)))
        for pts, across in faces[:1] if front else faces:
            base = len(P.verts)
            P.verts += [tuple(p) for p in pts]
            uvs = [(u0 + (u1 - u0) * w, off + (p - a).dot(grain)) for p, w in zip(pts, across)]
            bg._add(P, list(range(base, base + 4)), uvs, mat, sum(pts, Vector()) / 4 - mid)

    def corner(self, f, sx, sy, z):
        return Vector((sx * (self.L / 2 - f), sy * (self.W / 2 - f), z))

    def boards(self, P, mat, far=False):
        """Square ones: a dark liner, level boards between steel corner posts, an oak rim on top. far: the boards'
        outer faces only, edge to edge, no liner."""
        steel, black = self.slots(pm.STEEL), self.slots(pm.BLACK)
        cap = 0.022
        H, z0, t = self.H, self.z0, self.t
        zb, zt = z0 + 0.012, z0 + H - cap
        f_at = lambda z: self.inset(z - z0)                 # noqa: E731
        gap = 0.0 if far else GAP
        if not far:
            self.loft(P, [(f_at(z0) + t, z0 + 0.004), (f_at(zt) + t, zt)], black)
            self.flat(P, f_at(z0) + t * 0.5, z0 + 0.004, black, up=False)
        n = max(1, round((zt - zb) / 0.115))
        h = (zt - zb) / n
        seq = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for i in range(4):
            s0, s1 = seq[i], seq[(i + 1) % 4]
            d = Vector((s1[0] - s0[0], s1[1] - s0[1], 0)).normalized()
            inn = Vector((-d.y, d.x, 0.0))
            for k in range(n):
                z_lo, z_hi = zb + h * k + gap / 2, zb + h * (k + 1) - gap / 2
                o = [self.corner(f_at(z), s[0], s[1], z) + d * e * (POST - 0.004)
                     for z, s, e in ((z_lo, s0, 1), (z_lo, s1, -1), (z_hi, s1, -1), (z_hi, s0, 1))]
                o = [p + inn * 0.004 for p in o]            # just behind the posts' faces
                self.board(P, o, [p + inn * (t - 0.004) for p in o], mat, front=far)
            lo = self.corner(f_at(z0), s0[0], s0[1], z0)    # the post at this side's start
            hi = self.corner(f_at(zt), s0[0], s0[1], zt)
            self.post(P, lo, hi, s0, steel)
        f = f_at(z0 + H) - 0.006                            # the rim: four oak pieces, a little proud
        w = max(0.05, t + 0.026)
        zc = zt + cap / 2
        for sy in (-1, 1):
            oak_slat(P, self.rng, Vector((0, sy * (self.W / 2 - f - w / 2), zc)), X, Y, self.L - 2 * f, w, cap, mat)
        for sx in (-1, 1):
            oak_slat(P, self.rng, Vector((sx * (self.L / 2 - f - w / 2), 0, zc)), Y, X, self.W - 2 * f - 2 * w, w,
                     cap, mat)

    def post(self, P, lo, hi, s, mat):
        """A square steel post from lo to hi (its outer corner), inside the corner with signs s."""
        q = []
        for p in (lo, hi):
            q.append([p, p - X * s[0] * POST, p - X * s[0] * POST - Y * s[1] * POST, p - Y * s[1] * POST])
        mid = sum(q[0] + q[1], Vector()) / 8
        for i in range(4):
            j = (i + 1) % 4
            pts = [q[0][i], q[0][j], q[1][j], q[1][i]]
            b = len(P.verts)
            P.verts += [tuple(v) for v in pts]
            c = sum(pts, Vector()) / 4
            bg._add(P, list(range(b, b + 4)), [(0.0, v.z) for v in pts], mat, Vector((c.x - mid.x, c.y - mid.y, 0.0)))

    def staves(self, P, mat, far=False):
        """Round ones: upright staves with a V joint between them, two steel hoops. far: 12 staves, no joints."""
        n = SEGS_FAR if far else max(8, round(math.tau * self.half / 0.085))
        segs = SEGS_FAR if far else SEGS
        groove = 0.005
        rows = []
        for strip in self.curve:
            rows.append([(f, z) for f, z in self.lift(strip)])
        half = math.pi / n
        off_a = 0.07 * half
        for s in range(n):
            a0 = math.tau * (s + (0.5 if far else 0.0)) / n      # far: edges on the hoops' and rim's corners
            u0, u1 = self.rng.choice(oak_boards())
            off = self.rng.uniform(0.0, 4.0)

            def at(da, f, z, d=0.0):
                r = max(self.half - f - d, 0.004)
                return Vector((-r * math.sin(a0 + da), r * math.cos(a0 + da), z))

            for strip in rows:
                v = strip[0][1]
                for (f0, z0), (f1, z1) in zip(strip, strip[1:]):
                    v1 = v + math.hypot(f1 - f0, z1 - z0)
                    cols = ((-half, groove, 0.0), (-half + off_a, 0.0, 0.04), (half - off_a, 0.0, 0.96),
                            (half, groove, 1.0))
                    if far:
                        cols = ((-half, 0.0, 0.0), (half, 0.0, 1.0))
                    for (d0, g0, w0), (d1, g1, w1) in zip(cols, cols[1:]):
                        pts = [at(d0, f0, z0, g0), at(d1, f0, z0, g0 if g0 == g1 else g1), at(d1, f1, z1, g1),
                               at(d0, f1, z1, g0)]
                        b = len(P.verts)
                        P.verts += [tuple(p) for p in pts]
                        out = at((d0 + d1) / 2, 0.0, 0.0)
                        out = Vector((out.x, out.y, 0.0)).normalized()
                        want = out * max(z1 - z0, 0.0) + UP * (f1 - f0)
                        bg._add(P, list(range(b, b + 4)),
                                [(u0 + (u1 - u0) * w0, off + v), (u0 + (u1 - u0) * w1, off + v),
                                 (u0 + (u1 - u0) * w1, off + v1), (u0 + (u1 - u0) * w0, off + v1)], mat, want)
                    v = v1
        self.stave_rim(P, mat, segs)
        if self.z0 > 0:
            self.flat(P, self.curve[0][0][0], self.z0, self.slots(pm.BLACK), up=False)
        steel = self.slots(pm.STEEL)
        hh = min(0.03, self.H * 0.1)
        proud = 0.003 + 0.006 * self.half                  # the hoops' flats stay outside the staves' edges
        for at_z in ((0.16, 0.62) if self.g.shape == "POT" else (0.16, 0.8)):
            z = self.H * at_z
            f0, f1 = self.inset(z) - proud, self.inset(z + hh) - proud
            zz = z + self.z0
            self.loft(P, [(f0, zz), (f1, zz + hh)], steel, 1.0, segs)
            if not far:
                self.loft(P, [(f0 + proud + 0.002, zz - 0.0005), (f0, zz)], steel)
                self.loft(P, [(f1, zz + hh), (f1 + proud + 0.002, zz + hh + 0.0005)], steel)

    def stave_rim(self, P, mat, n):
        """The staves' ends and the inside: rim()'s faces, each mapped inside one board of the oak sheet."""
        first = len(P.faces)
        self.rim(P, mat, 1.0, n, 0.002)
        boards = oak_boards()
        for fi in range(first, len(P.faces)):
            pts = [Vector(P.verts[i]) for i in P.faces[fi]]
            c = sum(pts, Vector()) / len(pts)
            a = math.atan2(c.y, c.x)
            s = Vector((-math.sin(a), math.cos(a), 0.0))
            u0, u1 = boards[int((a + math.pi) / math.tau * 16) * 5 % len(boards)]
            hi = max(abs((p - c).dot(s)) for p in pts) or 1.0
            P.uvs[fi] = [(u0 + (u1 - u0) * (0.5 + 0.5 * (p - c).dot(s) / hi), p.z + Vector((p.x, p.y)).length + a * 0.3)
                         for p in pts]

    # -- feet ----------------------------------------------------------------------------
    def feet(self, P):
        if self.g.foot == "PLINTH":
            f = self.curve[0][0][0] + min(PLINTH_IN, self.half * 0.15)
            self.loft(P, [(f, 0.0), (f, PLINTH_H + 0.001)], self.slots(pm.BLACK))
        elif self.g.foot == "LEGS":
            self.legs(P)

    def legs(self, P):
        oak = self.g.leg_material == "OAK"
        mat = self.slots(pm.OAK if oak else pm.STEEL)
        T = 0.04 if oak else 0.025
        h = self.z0

        def bar(c, a, b, L, w, d):
            if oak:
                oak_slat(P, self.rng, c, a, b, L, w, d, mat)
            else:
                P.box(c, a, b, L, w, d, mat, uv="metric")

        f = self.curve[0][0][0]
        if self.round:                                     # four legs on a crossed frame under the foot
            r = max(self.half - f, 0.06) * 0.82
            for k in range(4):
                d = Vector((math.cos(math.pi / 4 + k * math.pi / 2), math.sin(math.pi / 4 + k * math.pi / 2), 0.0))
                s = Vector((-d.y, d.x, 0.0))
                bar(d * r + UP * (h / 2), UP, s, h, T, T)
            for k in range(2):
                d = Vector((math.cos(math.pi / 4 + k * math.pi / 2), math.sin(math.pi / 4 + k * math.pi / 2), 0.0))
                bar(UP * (h - T / 2 - 0.001 * k), d, Vector((-d.y, d.x, 0.0)), 2 * r - T, T, T)
            return
        ex, ey = self.L / 2 - f - 0.02 - T / 2, self.W / 2 - f - 0.02 - T / 2
        xs = [-ex, ex] if self.L < 1.6 else [-ex, 0.0, ex]
        for x in xs:
            for y in (-ey, ey):
                bar(Vector((x, y, h / 2)), UP, X, h, T, T)
        for y in (-ey, ey):                                # rails under the foot
            for x0, x1 in zip(xs, xs[1:]):
                bar(Vector(((x0 + x1) / 2, y, h - T / 2)), X, Y, x1 - x0 - T, T, T)
        for x in xs:
            bar(Vector((x, 0, h - T / 2)), Y, X, 2 * ey - T, T, T)


def build(g):
    """-> (objects for generated.add_meshes, materials, summary)."""
    from . import planter_plants as pp
    slots = pm.Slots(g)
    B = Body(g, slots)
    near = B.build()
    objects = [("Body", near, {"lod_keep": True, "lod_to": 1, "lod_smooth": 40}),
               ("BodyFar", B.build_far(), {"lod_from": 2, "lod_keep": True, "lod_smooth": 40})]
    top = B.surface(SEGS)
    objects += [("Top", top, {"lod_keep": True, "lod_to": 1, "lod_nocull": True}),
                ("TopFar", B.surface(SEGS_FAR), {"lod_from": 2, "lod_keep": True, "lod_nocull": True})]
    plants, near_only, cores, far = pp.build(g, B, slots)
    if plants.faces:
        objects.append(("Plants", plants, {"lod_keep": True, "lod_to": 1, "lod_cutout": True}))
        objects.append(("PlantsFar", far, {"lod_from": 2, "lod_keep": True, "lod_smooth": 75}))
    if near_only.faces:
        objects.append(("PlantsNear", near_only, {"lod_to": 0}))
    if cores.faces:
        objects.append(("PlantsCore", cores, {"lod_keep": True, "lod_to": 1, "lod_smooth": 60}))
    size = f"{B.L:.2f} x {B.W:.2f} m" if g.shape == "TROUGH" else \
        f"{g.size:.2f} m {'across' if B.round else 'square'}"
    tris = sum(len(f) - 2 for P in (near, top, plants, near_only, cores) for f in P.faces)
    return objects, slots.mats, f"{pm.SPEC[g.material][1]}, {size}, {B.z0 + B.H:.2f} m high, {tris:,} triangles"
