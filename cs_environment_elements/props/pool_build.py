"""Intex-style above-ground frame pool, with a polygon plan (8 sides by default) and a set diameter.

  - wall: PVC fabric (the colour picked; the inside a lighter tint of it), bowing out a little between the legs
    where the water pushes it (Bulge)
  - frame: a steel top rail in a fabric sleeve along the top of the wall, plastic T-joints at every leg, a
    vertical steel leg on a plastic foot at each corner (and between the corners on long sides)
  - water at Fill of the wall height, the liner floor under it, a ground cloth round the pool
  - an A-frame ladder over the wall on the -Y side, a filter pump with its two hoses beside it

Diameter is across the corners (the frame's top rail sits just outside them). Origin = the middle, on the ground;
a side faces -Y (the ladder's side).

Meshes, by what the LODs (buildings/lod.py) do with them: "Pool" (wall, water, floor, ground cloth: every level),
"Frame" (sleeves, joints, legs: kept whole up to LOD2, gone at LOD3), "Ladder" and "Pump" (same).
"""

import colorsys
import math

import bpy
from mathutils import Vector

from ..buildings import bridge_geom as bg
from ..buildings import fence_geom as fg
from ..buildings import quay_build as qb

UP = Vector((0.0, 0.0, 1.0))
FABRIC, LINER, FRAME, PLASTIC, WATER, CLOTH = range(6)

WALL_T = 0.015          # fabric wall thickness (two layers + mesh)
RAIL_OUT = 0.035        # the top rail's line, outside the wall
SLEEVE_R = 0.038
LEG_R = 0.024
CLOTH_T = 0.025         # ground cloth + underlay: the pool stands on it
CLOTH_PAST = 0.3        # ground cloth reaches this far past the corners
MAX_BAY = 2.2           # a leg at least every this far along a side
SEG = 0.35              # wall cut into pieces about this wide (for the bulge)


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------

def _linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def _hex(c):
    return "".join(f"{round(max(0.0, min(1.0, x)) * 255):02x}" for x in c)


def _plastic(name, rgb, rough, metal=0.0, nor=None, nor_scale=1.0):
    from ..core import neighborhood_materials as nm
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat, nt, bsdf = nm._new(name, rgb, rough)
    bsdf.inputs["Metallic"].default_value = metal
    img = nm._image(nor, True) if nor else None
    if img is not None:                       # a light weave in the PVC (the shop awnings' canvas)
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (nor_scale, nor_scale, 1.0)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.35
        nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        for i, node in enumerate((coord, mapping, tex, nmap)):
            node.location = (-1000 + 250 * i, -300)
    return mat


def materials(color):
    """[fabric, liner, frame, plastic, water, ground cloth]; the fabric in the picked sRGB colour (one material
    per colour, so pools of other colours keep theirs), the liner a lighter tint of it."""
    h, l, s = colorsys.rgb_to_hls(*color)
    inner = colorsys.hls_to_rgb(h, min(0.85, l + (1.0 - l) * 0.45), s * 0.85)
    return [
        _plastic(f"C_pool_fabric_{_hex(color)}", _linear(color), 0.5, nor="shop_canvas_nor.jpg", nor_scale=2.0),
        _plastic(f"C_pool_liner_{_hex(color)}", _linear(inner), 0.45, nor="shop_canvas_nor.jpg", nor_scale=2.0),
        _plastic("C_pool_frame", (0.22, 0.24, 0.27), 0.45, metal=0.6),        # grey powder-coated steel
        _plastic("C_pool_plastic", (0.05, 0.055, 0.06), 0.6),                 # joints, feet, steps, pump
        _plastic("C_pool_water", (0.06, 0.32, 0.42), 0.04),                   # opaque: no sorting in the game
        _plastic("C_pool_groundcloth", (0.16, 0.16, 0.16), 0.9, nor="shop_canvas_nor.jpg", nor_scale=1.0),
    ]


def parts():
    import random
    P = fg.Parts(random.Random(0))
    P.smooth = []
    return P


# --------------------------------------------------------------------------
# Builder
# --------------------------------------------------------------------------

class Pool:
    def __init__(self, g):
        self.g = g
        self.n = g.sides
        self.R = g.diameter / 2
        self.H = g.wall_height
        self.base = CLOTH_T if g.ground_cloth else 0.0
        self.half = math.pi / self.n
        # corners: a side centred on -Y (side 0 runs from corner 0 to corner 1)
        self.corners = [self._polar(self.R, -math.pi / 2 - self.half + 2 * self.half * i) for i in range(self.n)]
        self.side_len = (self.corners[1] - self.corners[0]).length
        self.bays = max(1, math.ceil(self.side_len / MAX_BAY - 1e-6))
        self.water_z = self.base + self.H * g.fill
        self.P, self.frame, self.ladder_p, self.pump_p = parts(), parts(), parts(), parts()

    @staticmethod
    def _polar(r, a):
        return Vector((r * math.cos(a), r * math.sin(a), 0.0))

    def side(self, i):
        """(start corner, end corner, unit along, outward normal) of side i."""
        a, b = self.corners[i % self.n], self.corners[(i + 1) % self.n]
        d = (b - a).normalized()
        return a, b, d, Vector((d.y, -d.x, 0.0))

    def bulge(self, t, z):
        """How far the wall bows out at fraction t along a side, height z above the base: none at the legs,
        at the bottom seam and under the top rail."""
        u = (t * self.bays) % 1.0
        h = min(max(z / self.H, 0.0), 1.0)
        return self.g.bulge * math.sin(math.pi * u) * math.sin(math.pi * h) ** 0.7

    def wall_point(self, i, t, z, inner=False):
        a, b, d, nrm = self.side(i)
        p = a.lerp(b, t) + nrm * self.bulge(t, z)
        if inner:
            if t < 1e-6:                                         # a corner: mitre
                p = p - p.normalized() * (WALL_T / math.cos(self.half))
            else:
                p = p - nrm * WALL_T
        return Vector((p.x, p.y, self.base + z))

    def build(self):
        self.wall()
        self.frame_parts()
        if self.g.ground_cloth:
            self.cloth()
        if self.g.ladder:
            self.ladder()
        if self.g.pump:
            self.pump()
        self.objects = [("Pool", self.P, {}), ("Frame", self.frame, {"lod_to": 2, "lod_keep": True})]
        if self.g.ladder:
            self.objects.append(("Ladder", self.ladder_p, {"lod_to": 2, "lod_keep": True}))
        if self.g.pump:
            self.objects.append(("Pump", self.pump_p, {"lod_to": 2, "lod_keep": True}))
        return self

    # -- wall, water --------------------------------------------------------------
    def wall(self):
        P, H = self.P, self.H
        per_bay = max(2, math.ceil(self.side_len / self.bays / SEG))
        cols = [(i, k / (self.bays * per_bay)) for i in range(self.n) for k in range(self.bays * per_bay)]
        wz = self.water_z - self.base
        rows = sorted({0.0, 0.15 * H, 0.35 * H, 0.55 * H, 0.8 * H, H} | ({wz} if self.g.water else set()))
        rows = [z for k, z in enumerate(rows) if k == 0 or z - rows[k - 1] > 0.02]
        nc, nr = len(cols), len(rows)
        outer = len(P.verts)
        P.verts += [tuple(self.wall_point(i, t, z)) for z in rows for i, t in cols]
        inner = len(P.verts)
        P.verts += [tuple(self.wall_point(i, t, z, inner=True)) for z in rows for i, t in cols]
        perim = [0.0]
        for c in range(nc):
            a, b = Vector(P.verts[outer + c]), Vector(P.verts[outer + (c + 1) % nc])
            perim.append(perim[-1] + (b - a).length)
        for c in range(nc):
            c2 = (c + 1) % nc
            nrm = self.side(cols[c][0])[3]
            u0, u1 = perim[c], perim[c + 1]
            for r in range(nr - 1):
                z0, z1 = rows[r], rows[r + 1]
                uv = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
                o = [outer + r * nc + c, outer + r * nc + c2, outer + (r + 1) * nc + c2, outer + (r + 1) * nc + c]
                bg._add(P, o, uv, FABRIC, nrm)
                bg._add(P, [x - outer + inner for x in o], uv, LINER, -nrm)
            top = (nr - 1) * nc
            bg._add(P, [outer + top + c, outer + top + c2, inner + top + c2, inner + top + c],
                    [(u0, 0.0), (u1, 0.0), (u1, WALL_T), (u0, WALL_T)], FABRIC, UP)
        floor = [Vector(P.verts[inner + c]) for c in range(nc)]
        self.flat_ring(floor, 0.005, LINER)
        if self.g.water:
            r = min(range(nr), key=lambda k: abs(rows[k] - wz))
            self.flat_ring([Vector(P.verts[inner + r * nc + c]) for c in range(nc)], 0.0, WATER, shrink=0.003)

    def cloth(self):
        """The ground cloth as a band from under the wall out to CLOTH_PAST beyond the corners (top + outer
        edge). Not one polygon under the whole pool: the LODs' visibility rays from its middle would all hit the
        pool, and the band would go."""
        P = self.P
        ang = [-math.pi / 2 - self.half + 2 * self.half * i for i in range(self.n)]
        inner = [self._polar(self.R - 0.08, a) for a in ang]
        outer = [self._polar(self.R + CLOTH_PAST, a) for a in ang]
        b = len(P.verts)
        P.verts += [(p.x, p.y, CLOTH_T) for p in inner] + [(p.x, p.y, CLOTH_T) for p in outer] + \
                   [(p.x, p.y, 0.0) for p in outer]
        n = self.n
        for i in range(n):
            j = (i + 1) % n
            bg._add(P, [b + i, b + j, b + n + j, b + n + i],
                    [(p.x, p.y) for p in (inner[i], inner[j], outer[j], outer[i])], CLOTH, UP)
            d = outer[j] - outer[i]
            bg._add(P, [b + n + i, b + n + j, b + 2 * n + j, b + 2 * n + i],
                    [(0.0, CLOTH_T), (d.length, CLOTH_T), (d.length, 0.0), (0.0, 0.0)], CLOTH,
                    Vector((d.y, -d.x, 0.0)))

    def flat_ring(self, ring, lift, mat, shrink=0.0):
        P = self.P
        base = len(P.verts)
        for p in ring:
            q = p - Vector((p.x, p.y, 0.0)).normalized() * shrink
            P.verts.append((q.x, q.y, p.z + lift))
        bg._add(P, list(range(base, base + len(ring))), [(p.x, p.y) for p in ring], mat, UP)

    # -- frame ---------------------------------------------------------------------
    def posts(self):
        """Every leg: (point on the rail line at the ground, unit along the rail there)."""
        out = []
        apo = self.R * math.cos(self.half) + RAIL_OUT
        for i in range(self.n):
            a, b, d, nrm = self.side(i)
            for j in range(self.bays):
                t = j / self.bays
                p = a.lerp(b, t) + nrm * RAIL_OUT
                if j == 0:                                       # corner: on the rail polygon's corner
                    p = a.normalized() * (apo / math.cos(self.half))
                    d = Vector((-a.y, a.x, 0.0)).normalized()
                out.append((p, d))
        return out

    def frame_parts(self):
        F, H, base = self.frame, self.H, self.base
        posts = self.posts()
        top = base + H + 0.01
        for k, (p, d) in enumerate(posts):
            q = posts[(k + 1) % len(posts)][0]
            run = (q - p).normalized()
            a, b = p + run * 0.075, q - run * 0.075
            a.z = b.z = top
            qb.tube(F, None, F.smooth, [a, b], SLEEVE_R, segs=10, mat=FABRIC)            # rail in its sleeve
            nrm = Vector((d.y, -d.x, 0.0))
            F.box(Vector((p.x, p.y, top)), d, nrm, 0.15, 0.1, 0.11, PLASTIC, uv="metric")     # T-joint
            qb.tube(F, None, F.smooth, [Vector((p.x, p.y, base + 0.03)), Vector((p.x, p.y, top - 0.05))],
                    LEG_R, segs=8, mat=FRAME)
            foot = p + nrm * 0.03                                     # outward, clear of the wall
            F.box(Vector((foot.x, foot.y, base + 0.02)), d, nrm, 0.1, 0.12, 0.04, PLASTIC, uv="metric")

    # -- ladder, pump -----------------------------------------------------------------
    def ladder_spot(self):
        """Fraction along side 0 for the ladder: the middle, or the middle of a bay if a leg is there."""
        if self.bays % 2:
            return 0.5
        return (self.bays // 2 + 0.5) / self.bays

    def ladder(self):
        L, H, base = self.ladder_p, self.H, self.base
        a, b, d, nrm = self.side(0)
        w = a.lerp(b, self.ladder_spot())
        w = Vector((w.x, w.y, 0.0))
        top = base + H + 0.17
        reach = 0.55 * H + 0.12
        steps = max(2, round(H / 0.27))
        rails = {}
        for sgn, z0 in ((1, base), (-1, base + 0.006)):              # outside, inside (on the floor)
            for off in (-0.27, 0.27):
                lo = w + nrm * (sgn * reach) + d * off
                lo.z = z0
                hi = w + nrm * (sgn * (0.14 + WALL_T)) + d * off
                hi.z = top - 0.03
                qb.tube(L, None, L.smooth, [lo, hi], 0.022, segs=8, mat=FRAME)
                rails[(sgn, off)] = (lo, hi)
            for j in range(1, steps):
                f = j / steps
                lo, hi = rails[(sgn, -0.27)]
                c = lo.lerp(hi, f) + d * 0.27
                L.box(c, d, nrm, 0.6, 0.13, 0.03, PLASTIC, uv="metric")
        L.box(w + UP * top, d, nrm, 0.66, 0.36, 0.04, PLASTIC, uv="metric")       # platform over the wall
        for off in (-0.3, 0.3):                                       # hand rails: a hoop over the top
            o_lo, o_hi = rails[(1, math.copysign(0.27, off))]
            i_lo, i_hi = rails[(-1, math.copysign(0.27, off))]
            p0 = o_lo.lerp(o_hi, 0.45) + d * (off * 0.1)
            p3 = i_lo.lerp(i_hi, 0.45) + d * (off * 0.1)
            p1 = w + nrm * 0.22 + d * off
            p2 = w - nrm * 0.22 + d * off
            p1.z = p2.z = top + 0.75
            qb.tube(L, None, L.smooth, qb.fillet([p0, p1, p2, p3], 0.18), 0.02, segs=8, mat=FRAME)

    def pump(self):
        """Cartridge filter pump on the ground beside the ladder, its two hoses into the wall low down."""
        U, H, base = self.pump_p, self.H, self.base
        a, b, d, nrm = self.side(0)
        t = 0.5 / self.bays * 0.45
        spot = a.lerp(b, t) + nrm * 0.65
        U.box(Vector((spot.x, spot.y, base + 0.17)), d, nrm, 0.3, 0.26, 0.34, PLASTIC, uv="metric")
        qb.tube(U, None, U.smooth, [Vector((spot.x, spot.y, base + 0.34)), Vector((spot.x, spot.y, base + 0.5))],
                0.085, segs=12, mat=LINER)                              # cartridge housing
        for k, (off, zw) in enumerate(((-0.07, 0.12), (0.07, 0.32))):
            start = spot - nrm * 0.13 + d * off
            start.z = base + 0.08 + 0.1 * k
            end = self.wall_point(0, t + 0.03 + 0.05 * k, H * zw) + nrm * 0.03
            mid = start.lerp(end, 0.5)
            mid.z = base + 0.04
            qb.tube(U, None, U.smooth, qb.fillet([start, mid, end], 0.12), 0.019, segs=8, mat=PLASTIC)
            U.box(end, d, nrm, 0.07, 0.07, 0.04, PLASTIC, uv="metric")     # wall fitting

    def summary(self):
        across = 2 * self.R * math.cos(self.half)
        area = 0.5 * self.n * self.R ** 2 * math.sin(2 * self.half)
        litres = area * (self.water_z - self.base) * 1000 if self.g.water else 0
        return (f"{self.n} sides, {self.g.diameter:.2f} m across the corners ({across:.2f} m across the sides), "
                f"{self.H:.2f} m deep, {litres / 1000:.1f} m3 of water")


def build(g):
    return Pool(g).build()
