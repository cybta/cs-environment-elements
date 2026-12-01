"""The flower plants' geometry (nature/flowers.py places them), all on one picture (tools/make_flower_textures.py).

Four shapes of each plant, the same seed giving the same plant:
  0  near   cupped blooms, every leaf
  1  mid    fewer, bigger leaves, flatter blooms
  2  coarse fewer, bigger cards; tulips and shrubs: three crossed pictures (and the shrubs' top blooms): 6-32
  3  poster two crossed cards with a picture of the plant (tools/bake_flower_far.py), each with a front and a back (a
          one-sided material: a two-sided card turns its normals over and goes dark from behind): 8 triangles, of
          which half are drawn
A bloom is a fan of 5 triangles: the pentagon fits both blooms within 12 %, so few empty pixels are drawn.
Every leaf takes the normal of the plant's round shape rather than its own, so a plant shades as one soft mass.
"""

import math
import random

from mathutils import Matrix, Vector

UP = Vector((0, 0, 1))
GOLDEN = math.pi * (3 - math.sqrt(5))
# x0, y0, x1, y1 in the picture, pixels from its top left (tools/make_flower_textures.py)
CELLS = {"hibiscus": (0, 0, 384, 384), "petunia": (384, 0, 768, 384), "tulip_leaf": (768, 0, 896, 512),
         "red": (896, 0, 1024, 192), "yellow": (896, 192, 1024, 384),
         "hib_leaf": (0, 384, 384, 704), "pet_leaf": (384, 384, 768, 704),
         "stem": (896, 384, 960, 448), "gold": (960, 384, 1024, 448), "dark": (896, 448, 960, 512),
         "crimson": (960, 448, 1024, 512),
         "far_TULIP_RED": (0, 768, 256, 1024), "far_TULIP_YELLOW": (256, 768, 512, 1024),
         "far_HIBISCUS": (512, 768, 768, 1024), "far_PETUNIA": (768, 768, 1024, 1024)}
# bloom -> (a pentagon corner's angle in the picture, corners' distance and the bloom's own radius, of half the cell)
BLOOMS = {"hibiscus": (24.0, 0.98, 0.876), "petunia": (18.0, 0.983, 0.896)}
FAR_SIZE = {"TULIP_RED": 0.5, "TULIP_YELLOW": 0.5, "HIBISCUS": 0.8, "PETUNIA": 0.5}      # metres the far picture shows
REACH = {"TULIP_RED": 0.13, "TULIP_YELLOW": 0.13, "HIBISCUS": 0.26, "PETUNIA": 0.2}      # the plants' radius, for spacing
POSTER = 3
OWN_POSTER = set()             # kinds whose builder makes its poster too (flower_climbers)
STRIP = [(0.3, 0.2), (0.7, 0.2), (0.7, 0.8), (0.3, 0.8)]


def uv(cell, u, v):
    """0..1 in a cell (v up) -> picture UV."""
    x0, y0, x1, y1 = CELLS[cell]
    return (x0 + u * (x1 - x0)) / 1024.0, 1.0 - (y1 - v * (y1 - y0)) / 1024.0


def azimuth(a, elev):
    return Vector((math.cos(a) * math.cos(elev), math.sin(a) * math.cos(elev), math.sin(elev)))


class Plant:
    """One plant's faces: [(points, uvs, normals)], standing on the origin."""

    def __init__(self):
        self.faces = []
        self.far = set()                                           # faces in the one-sided far material

    def face(self, cell, pts, uvs, nors):
        """One face, turned to face along its normals."""
        if not isinstance(nors, list):
            nors = [nors] * len(pts)
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(sum(nors, Vector())) < 0:
            pts, uvs, nors = pts[::-1], uvs[::-1], nors[::-1]
        self.faces.append((pts, [uv(cell, *c) for c in uvs], [k.normalized() for k in nors]))

    def stem(self, a, b, r, cell="stem", tip=0.7):
        """Three sides, open ends (6 triangles)."""
        x = (b - a).orthogonal().normalized()
        y = (b - a).normalized().cross(x)
        d = [x * math.cos(k * math.tau / 3) + y * math.sin(k * math.tau / 3) for k in range(3)]
        for k in range(3):
            p, q = d[k], d[(k + 1) % 3]
            self.face(cell, [a + p * r, a + q * r, b + q * r * tip, b + p * r * tip], STRIP, [p, q, q, p])

    def blade(self, cell, rows, vs):
        """A strip: rows of (left, right, normal) at heights vs of the cell, two triangles between rows."""
        for (a, b, n), (c, d, m), v0, v1 in zip(rows, rows[1:], vs, vs[1:]):
            self.face(cell, [a, b, d, c], [(0, v0), (1, v0), (1, v1), (0, v1)], [n, n, m, m])

    def bloom(self, cell, at, facing, radius, depth, roll=0.0, curl=0.0, flat=False):
        """A cupped bloom, its middle `depth` behind the rim: 5 triangles (10 with `curl`, the rim's corners bent
        back by it; 3 with `flat`, a plain pentagon). -> the middle"""
        a0, corner, own = BLOOMS[cell]
        R = radius / own * corner
        rot = facing.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(roll, 3, "Z")
        mid, rim, n = at - facing * depth, [], (10 if curl else 5)
        for k in range(n):
            a = math.radians(a0 + k * 360.0 / n)
            s = 1.0 if n == 5 or k % 2 == 0 else math.cos(math.pi / 5)        # on the pentagon's sides
            d = Vector((math.cos(a), math.sin(a), 0.0))
            back = curl * (1.0 if k % 2 == 0 else -0.4)
            rim.append((at + rot @ (d * R * s) - facing * back,
                        (0.5 + d.x * corner * s / 2, 0.5 + d.y * corner * s / 2), facing + rot @ d * 0.5))
        if flat:
            self.face(cell, [p[0] for p in rim], [p[1] for p in rim], [p[2] for p in rim])
            return mid
        for k in range(n):
            p, q = rim[k], rim[(k + 1) % n]
            self.face(cell, [mid, p[0], q[0]], [(0.5, 0.5), p[1], q[1]], [facing, p[2], q[2]])
        return mid


# --------------------------------------------------------------------------
# Tulips: three stems, each a closed cup of petals and two long leaves
# --------------------------------------------------------------------------

def tulip(colour, rng, lod):
    P = Plant()
    a0 = rng.uniform(0, math.tau)
    for i in range(3):
        r = random.Random(rng.random())                           # its own: LOD1 has the same stems
        a = a0 + i * math.tau / 3 + r.uniform(-0.3, 0.3)
        foot = azimuth(a, 0.0) * r.uniform(0.035, 0.06)
        top = foot + UP * r.uniform(0.3, 0.38) + azimuth(a + r.uniform(-0.6, 0.6), 0.0) * r.uniform(0.02, 0.07)
        axis = (top - foot).normalized()
        if lod == 0:
            P.stem(foot, top + axis * 0.004, 0.0055)
        else:                                                      # a thin flat strip
            s = azimuth(a + 1.57, 0.0) * 0.007
            P.face("stem", [foot - s, foot + s, top + s, top - s], STRIP, azimuth(a, 0.5))
        turn, size = r.uniform(0, math.tau), r.uniform(0.85, 1.1)
        for k in range(2):
            tulip_leaf(P, r, foot, turn + k * math.pi + r.uniform(-0.5, 0.5), r.uniform(0.24, 0.31), lod)
        tulip_head(P, r, colour, top, axis, size, lod)
    return P


def tulip_head(P, rng, colour, at, axis, size, lod):
    """Three outer petals bulging round the axis, three inner ones in the gaps (LOD1: the outer three, wider)."""
    L, R = 0.08 * size, 0.026 * size
    x = axis.orthogonal().normalized()
    y = axis.cross(x)
    turn, opened = rng.uniform(0, math.tau), rng.uniform(0.35, 0.85)
    for ring in range(1 if lod else 2):
        for k in range(3):
            a = turn + (k + ring * 0.5) * math.tau / 3
            d = x * math.cos(a) + y * math.sin(a)
            s = axis.cross(d)
            out_r, w = (R, 0.029 * size * (1.1 if lod else 1.0)) if ring == 0 else (R * 0.82, 0.026 * size)

            def row(h, out):
                p = at + axis * (L * h) + d * (out_r * out)
                return p - s * w, p + s * w, d + axis * (0.3 if h < 0.5 else 0.6)
            if ring == 0:                                          # base, belly, tip: 4 triangles
                P.blade(colour, [row(-0.04, 0.12), row(0.4, 1.0), row(1.0, opened * 0.75)], [0.0, 0.42, 1.0])
            else:                                                  # only its tip shows: 2 triangles
                P.blade(colour, [row(0.2, 0.6), row(1.03, opened * 0.7)], [0.2, 1.0])


def tulip_leaf(P, rng, foot, a, L, lod):
    d, s = azimuth(a, 0.0), azimuth(a + math.pi / 2, 0.0)
    e0, bend = math.radians(rng.uniform(76, 86)), math.radians(rng.uniform(20, 60))
    w, n = L * 0.11, (2 if lod == 0 else 1)
    p, rows = foot - UP * 0.005, []
    for k in range(n + 1):
        e = e0 - bend * ((k / n) if n > 1 else 0.3)
        rows.append((p - s * w, p + s * w, UP * 0.7 + d * 0.4))
        p = p + (d * math.cos(e) + UP * math.sin(e)) * (L / n)
    P.blade("tulip_leaf", rows, [k / n for k in range(n + 1)])


# --------------------------------------------------------------------------
# Hibiscus: an upright bush of leaf sprigs, open blooms with their column, buds on top
# --------------------------------------------------------------------------

def sprig(P, at, d, up, L, shape):
    """A three-leaf sprig growing along d from `at`: 2 triangles."""
    w = d.cross(up).normalized() * (L * 0.6)
    root, tip = at - d * (L * 0.08), at + d * L
    tip.z += max(0.0, 0.005 + abs(w.z) - tip.z)                    # not into the ground
    P.face("hib_leaf", [root - w, root + w, tip + w, tip - w], [(0, 0), (1, 0), (1, 1), (0, 1)], shape)


def bud(P, at, d, L):
    """Three-sided, pointed at both ends: 6 triangles, red above, green below."""
    x = d.orthogonal().normalized()
    y = d.cross(x)
    mid = at + d * (L * 0.45)
    r = [mid + (x * math.cos(k * math.tau / 3) + y * math.sin(k * math.tau / 3)) * (L * 0.2) for k in range(3)]
    for k in range(3):
        a, b = r[k], r[(k + 1) % 3]
        n = ((a + b) / 2 - mid).normalized()
        P.face("crimson", [a, b, at + d * L], [(0.3, 0.3), (0.7, 0.3), (0.5, 0.7)], n + d * 0.3)
        P.face("stem", [b, a, at], [(0.3, 0.7), (0.7, 0.7), (0.5, 0.3)], n - d * 0.2)


def hibiscus(_colour, rng, lod):
    P = Plant()
    H, a0 = rng.uniform(0.54, 0.6), rng.uniform(0, math.tau)
    top = Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), H))
    leaf_rng, rng = random.Random(rng.random()), random.Random(rng.random())
    if lod == 0:
        P.stem(Vector((0, 0, -0.01)), top, 0.009, "dark", 0.4)
    else:
        for s in (Vector((0.01, 0, 0)), Vector((0, 0.01, 0)))[:3 - lod]:
            P.face("dark", [-s, s, top + s * 0.4, top - s * 0.4], STRIP, Vector((s.y, -s.x, 0.005)))
    count = (22, 12, 7)[lod]                                # big and hanging below, small above
    for k in range(count):
        r, t = leaf_rng, (k + 0.5) / count
        a = a0 + k * GOLDEN + r.uniform(-0.2, 0.2)
        d = azimuth(a, math.radians(-34 + 78 * t ** 1.4 + r.uniform(-12, 12)))
        L = (0.2 - 0.08 * t) * r.uniform(0.85, 1.1) * (1.0, 1.25, 1.5)[lod]
        at = top * (0.2 + 0.76 * t) + azimuth(a, 0.0) * r.uniform(0.02, 0.07) * (1.15 - t)
        up = Matrix.Rotation(r.uniform(-0.5, 0.5), 3, d) @ (UP - d * UP.dot(d)).normalized()
        sprig(P, at, d, up, L, azimuth(a, 0.0) * 0.5 + UP * (0.6 + 0.4 * t))
    for k in range(3):
        a = a0 + 0.5 + k * math.tau / 3 + rng.uniform(-0.3, 0.3)
        face = azimuth(a, math.radians(rng.uniform(12, 38)))
        at = top * (0.62 + 0.13 * k) + azimuth(a, 0.0) * rng.uniform(0.11, 0.15)
        R = rng.uniform(0.072, 0.086)
        mid = P.bloom("hibiscus", at, face, R, 0.03, rng.uniform(-0.5, 0.5), 0.014 if lod == 0 else 0.0,
                      flat=lod > 0)
        if lod == 0:                                               # the column: a 3-sided spike
            x = face.orthogonal().normalized()
            y = face.cross(x)
            tip = mid + (face + UP * 0.25).normalized() * (R * 0.85)
            o = [(x * math.cos(j * math.tau / 3) + y * math.sin(j * math.tau / 3)) * 0.006 for j in range(3)]
            for j in range(3):
                p, q = o[j], o[(j + 1) % 3]
                P.face("gold", [mid, tip + p, tip + q], [(0.5, 0.2), (0.3, 0.8), (0.7, 0.8)], (p + q) * 100 + face)
    if lod == 0:
        for k in range(2):
            bud(P, top - UP * 0.015, azimuth(a0 + k * 2.6, math.radians(74)), rng.uniform(0.06, 0.075))
    return P


# --------------------------------------------------------------------------
# Petunia: a low mound, blooms all over it
# --------------------------------------------------------------------------

def petunia(_colour, rng, lod):
    P = Plant()
    R, H, a0 = rng.uniform(0.15, 0.17), rng.uniform(0.15, 0.18), rng.uniform(0, math.tau)
    leaf_rng, rng = random.Random(rng.random()), random.Random(rng.random())

    def dome(r, k, n, low, high, off):
        """Spread over the dome: k of n, from the rim (elevation low) to the top (high). -> outward unit"""
        s0, s1 = math.sin(math.radians(low)), math.sin(math.radians(high))
        return azimuth(off + k * GOLDEN + r.uniform(-0.15, 0.15), math.asin(s0 + (s1 - s0) * (k + 0.5) / n))

    leaves = (12, 8, 4)[lod]
    for k in range(leaves):                                        # rosettes lying on the dome, 2 triangles each
        r = leaf_rng
        d = dome(r, k, leaves, -5, 80, a0)
        n = (d + UP * r.uniform(0.0, 0.2)).normalized()
        x = Matrix.Rotation(r.uniform(0, math.tau), 3, n) @ n.orthogonal().normalized()
        L = r.uniform(0.075, 0.095) * (1.0, 1.3, 1.8)[lod]
        c = Vector((d.x * R * 0.74, d.y * R * 0.74, 0.02 + d.z * H * 0.68))
        x, y = x * L, n.cross(x) * (L * 0.83)
        pts = [c - x - y, c + x - y, c + x + y, c - x + y]
        pts = [Vector((p.x, p.y, max(p.z, 0.006))) for p in pts]
        P.face("pet_leaf", pts, [(0, 0), (1, 0), (1, 1), (0, 1)], d + UP * 0.4)
    for k in range(16):
        d = dome(rng, k, 16, 2, 88, a0 + 1.1)
        face = (d + UP * 0.15 + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))).normalized()
        r, turn = rng.uniform(0.045, 0.056) * (1.4 if lod == 2 else 1.0), rng.uniform(0, math.tau)
        if lod == 2 and k % 2:
            continue
        at = Vector((d.x * R, d.y * R, 0.045 + d.z * (H - 0.005)))
        P.bloom("petunia", at, face, r, 0.02, turn, flat=lod > 0)
    return P


def far(kind, rng, cards=2, P=None):
    """Crossed cards (two: the poster), front and back 2 mm apart (or the LODs' weld would join them): 8 triangles."""
    P = P or Plant()
    S, a = FAR_SIZE[kind], rng.uniform(0, math.pi)
    for k in range(cards):
        d = azimuth(a + k * math.pi / cards, 0.0)
        n, d = Vector((-d.y, d.x, 0)), d * (S / 2)
        for sg in (-1, 1):
            o, w = n * (0.001 * sg), [(0.01, 0.01), (0.99, 0.01), (0.99, 0.99), (0.01, 0.99)]
            P.face("far_" + kind, [o - d, o + d, o + d + UP * S, o + UP * S - d], w, n * sg)
            pts, uvs, _n = P.faces[-1]                             # wound to face n, lit from above like the bed
            P.far.add(len(P.faces) - 1)
            P.faces[-1] = pts, uvs, [(UP + n * (0.3 * sg)).normalized()] * 4
    return P


PLANTS = {"TULIP_RED": (tulip, "red"), "TULIP_YELLOW": (tulip, "yellow"), "HIBISCUS": (hibiscus, None),
          "PETUNIA": (petunia, None)}


def plant(kind, seed, lod):
    rng = random.Random(seed)
    if lod == POSTER and kind not in OWN_POSTER:
        return far(kind, rng)
    if lod == 2 and kind.startswith("TULIP"):
        return far(kind, rng, 3)
    fn, colour = PLANTS[kind]
    return fn(colour, rng, lod)
