"""Dog house (after the user's picture): cedar cabin, shingle roof with its ridge along X, arched door, a little porch
over the window on the right, on a base of stone pavers. Front is -Y, metres, origin on the ground.

meshes()  the near version: (house, flower cards)          far()  the stand-in from LOD2 on
"""
import math
import random

from mathutils import Vector

import layout as L
from kit import MAT_CUT, MAT_GLASS, Mesh, strip_v

HW, HD = .66, .46                # half width / half depth of the cabin
Z0, ZW = .20, 1.12               # top of the base (the floor), wall top
T = .025                         # wall thickness
TAN = 1.0                        # roof pitch
OV, LX = .10, HW + .09           # eave overhang, roof half length
SLAB = .035
COURSES = 8
DOOR = (-.27, .235, .78, .94)    # centre x, half width, springing, crown
WIN = (.385, .115, .62, .92)     # centre, half width, bottom, top
WIN_END = (0.0, .115, .62, .92)
PX = (.15, .68)                  # porch: outer faces of its posts
PY, PYE = -.82, -.90             # porch: post line, roof edge
PTAN, PY0 = .34, -.40            # porch roof: pitch, where it leaves the main roof
BASE = (-.80, .80, -.92, .58)
PAD_T = .065                     # porch deck thickness
FRONT, LEFT = "front", "left"


def z_roof(y):
    """Underside of the main roof."""
    return ZW + (HD - abs(y)) * TAN


def at(side, a, d, z):
    """a along the wall (seen from outside, to the right), d out of it."""
    return Vector((a, -HD - d, z)) if side == FRONT else Vector((-HW - d, -a, z))


def box(m, side, a, d, z, strip, grain=None, skip=()):
    """A box given along / out of / up a wall; skip names: 'back', 'ends', 'top', 'bottom'."""
    p, q = at(side, a[0], d[0], z[0]), at(side, a[1], d[1], z[1])
    lo, hi = Vector(map(min, p, q)), Vector(map(max, p, q))
    along, out = ("x", "y") if side == FRONT else ("y", "x")
    names = {"back": ["+" + out], "ends": ["-" + along, "+" + along], "top": ["+z"], "bottom": ["-z"]}
    m.box(lo, hi, strip, {"along": "xyz".index(along), "up": 2, None: None}[grain],
          [n for s in skip for n in names[s]])


# ------------------------------------------------------------------ roof
def shingle_slope(m, pos, smax, a0, a1, n, flat=False, under=True):
    """Courses down a slope. pos(s, a, dz): s = plan distance from the top, dz above the underside plane. flat: the
    courses without their steps, one quad per repeat of the strip."""
    y0, rows, px = L.STRIPS["shingle"]
    hi, lo = SLAB + .002, SLAB + (.018 if not flat else .012)
    out = pos(1, 0, 0) - pos(0, 0, 0)
    out.z = 0

    def put(p, t, up=None):
        nn = (p[1] - p[0]).cross(p[2] - p[0])
        if (nn.z if up else nn.dot(out)) < 0:
            p, t = p[::-1], t[::-1]
        m.face(p, t)
    i = 0
    while i < n:
        k = min(rows, n - i) if flat else 1
        row = 0 if flat else (n - i) % rows
        s0, s1 = smax * i / n, smax * (i + k) / n
        v0, v1 = (y0 + row * px + 2) / L.SIZE, (y0 + (row + k) * px - 2) / L.SIZE
        off = m.r.random()
        u = lambda a: a * L.PPM / L.SIZE + off
        uv = [(u(a0), v0), (u(a1), v0), (u(a1), v1), (u(a0), v1)]
        top = lo if flat else hi
        put([pos(s1, a0, lo), pos(s1, a1, lo), pos(s0, a1, top), pos(s0, a0, top)], uv, up=True)
        last = i + k >= n
        base = SLAB - .012 if last else hi
        if not flat or last:
            vb = v0 + (8 if last else 4) / L.SIZE
            put([pos(s1, a0, base), pos(s1, a1, base), pos(s1, a1, lo), pos(s1, a0, lo)],
                [(u(a0), vb), (u(a1), vb), (u(a1), v0), (u(a0), v0)])
        i += k
    if under:
        q = [pos(smax, a0, 0), pos(smax, a1, 0), pos(0, a1, 0), pos(0, a0, 0)]
        m.poly(q, "siding", q[1] - q[0], flip=(q[1] - q[0]).cross(q[2] - q[0]).z > 0)


def barge(m, sx):
    """The two boards up a gable."""
    top, up, end = z_roof(0), SLAB + .024, HD + OV + .02
    f = lambda y, z: Vector((sx * LX, y, top - abs(y) * TAN + z))
    for sg in (1, -1):
        prof = [f(0, up), f(sg * end, up), f(sg * (end - .02), up - .115), f(0, up - .125)]
        m.prism(prof, (sx * .024, 0, 0), "cedar", u_dir=prof[1] - prof[0])


def roof(m, flat=False):
    sm, top = HD + OV, z_roof(0)
    for sg in (1, -1):
        shingle_slope(m, lambda s, a, dz, sg=sg: Vector((a, sg * s, top - s * TAN + dz)), sm, -LX, LX, COURSES, flat)
        y0, y1 = sorted((sg * (sm - .022), sg * sm))          # eave board
        z = top - sm * TAN
        m.box((-LX, y0, z - .055), (LX, y1, z + SLAB - .012), "cedar", 0, ("+z", "-x", "+x"))
    h = SLAB + .020                                                     # ridge shingles
    n = 1 if flat else 7
    for k in range(n):
        x0, x1 = -LX - .01 + (2 * LX + .02) * k / n, -LX - .01 + (2 * LX + .02) * (k + 1) / n
        lift = 0 if flat else .006 * (k % 2) + .004
        for sg in (1, -1):
            P = lambda y, dz: Vector((x0, sg * y, top - y * TAN + h + dz + lift))
            m.prism([P(0, .012), P(.085, .012), P(.085, -.004), P(0, -.008)], (x1 - x0, 0, 0), "ridge",
                    u_dir=(1, 0, 0), skip=(2, 3))
    for sx in (1, -1):
        barge(m, sx)
    # porch roof: shallower, from the main roof's surface out over the posts
    x0, x1 = PX[0] - .06, PX[1] + .06
    z0 = z_roof(PY0) + .022
    smax = PY0 - PYE
    pos = lambda s, a, dz: Vector((a, PY0 - s, z0 - s * PTAN + dz))
    shingle_slope(m, pos, smax, x0, x1, 5, flat)
    for x, sx in ((x0, -1), (x1, 1)):                                   # its side boards
        prof = [pos(.0, x, SLAB + .022), pos(smax + .01, x, SLAB + .022), pos(smax + .01, x, -.045), pos(.12, x, -.045)]
        m.prism(prof, (sx * .022, 0, 0), "cedar", u_dir=prof[1] - prof[0])
    e = pos(smax, 0, 0)
    m.box((x0, PYE, e.z - .045), (x1, PYE + .022, e.z + SLAB - .012), "cedar", 0, ("+z", "-x", "+x"))


# ------------------------------------------------------------------ walls
def arc(n=10):
    """The door's arch, left to right: a circle through the springings and the crown."""
    cx, w, zs, zc = DOOR
    rise = zc - zs
    r = (w * w + rise * rise) / (2 * rise)
    a = math.asin(w / r)
    return [(cx + r * math.sin(-a + 2 * a * i / n), zc - r + r * math.cos(-a + 2 * a * i / n)) for i in range(n + 1)], r


def same_grain(m, strip, fn):
    keep = m.r.random
    m.r.random = lambda: m.panel_off[strip]
    fn()
    m.r.random = keep


def front_wall(m, inside=True):
    cx, w, _zs, zc = DOOR
    wx, ww, w0, w1 = WIN
    m.wall((1, 0, 0), (-HW, -HD, 0), (0, -1, 0), 2 * HW, Z0, ZW, T,
           [(HW + cx - w, HW + cx + w, Z0, zc), (HW + wx - ww, HW + wx + ww, w0, w1)], Z0, inside)
    pts, _r = arc()
    for y, strip, fl in ((-HD, "siding", False), (-HD + T, "deck", True)):
        if y > -HD and not inside:
            continue

        def fill():
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):                # the corners above the arch
                q = [(xa, y, za), (xb, y, zb), (xb, y, zc), (xa, y, zc)]
                q = [p for k, p in enumerate(q) if not (k == 3 and zc - za < 1e-6) and not (k == 2 and zc - zb < 1e-6)]
                rep = .4 if strip == "siding" else .36
                m.poly(q, strip, (1, 0, 0), (0, 0, 1), v0=Z0 + rep * math.floor((pts[0][1] - Z0) / rep + 1e-6), flip=fl)
        same_grain(m, strip, fill)
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):                        # the arch's underside
        m.poly([(xa, -HD, za), (xa, -HD + T, za), (xb, -HD + T, zb), (xb, -HD, zb)], "white_s", (xb - xa, 0, zb - za))


def door_frame(m):
    """White casing: two legs and a ring of the arch."""
    cx, w, zs, _zc = DOOR
    f, d = .055, .024
    for s in (-1, 1):
        box(m, FRONT, sorted((cx + s * w, cx + s * (w + f))), (0, d), (Z0, zs), "white_s", "up", ("back", "bottom", "top"))
    inn, r = arc()
    zc = inn[len(inn) // 2][1] - r
    k = (r + f) / r
    y = -HD - d
    va, vb = strip_v("white_s")
    o = [(cx + (x - cx) * k, zc + (z - zc) * k) for x, z in inn]
    o[0], o[-1] = (cx - w - f, zs), (cx + w + f, zs)                     # square on the legs
    for i in range(len(inn) - 1):
        (a, az), (b, bz), (c, cz), (e, ez) = inn[i], inn[i + 1], o[i + 1], o[i]
        u0, u1 = i * .06, i * .06 + .06
        m.face([(a, y, az), (b, y, bz), (c, y, cz), (e, y, ez)], [(u0, va), (u1, va), (u1, vb), (u0, vb)])
        m.face([(e, y, ez), (c, y, cz), (c, -HD, cz), (e, -HD, ez)], [(u0, va), (u1, va), (u1, va + .01), (u0, va + .01)])
        m.face([(b, y, bz), (a, y, az), (a, -HD, az), (b, -HD, bz)], [(u1, vb), (u0, vb), (u0, vb - .01), (u1, vb - .01)])


def gable(m, sx, inside=True):
    """Upright boards and battens above the beam."""
    n, w = 8, 2 * HD / 8
    for k in range(n):
        ya, yb = -HD + k * w, -HD + (k + 1) * w
        q = [Vector((sx * HW, ya, ZW)), Vector((sx * HW, yb, ZW)), Vector((sx * HW, yb, z_roof(yb))), Vector((sx * HW, ya, z_roof(ya)))]
        q = [p for i, p in enumerate(q) if i < 2 or p.z > ZW + 1e-4]
        m.poly(q, "cedar", (0, 0, 1), flip=sx < 0)
        if inside and 0 < k:                                             # a batten over the joint
            y0, y1 = ya - .016, ya + .016
            x0, x1 = sorted((sx * HW, sx * (HW + .012)))
            c = [[[Vector((x, y, ZW + .03 if i == 0 else z_roof(y))) for i in (0, 1)] for y in (y0, y1)] for x in (x0, x1)]
            m.hexa(c, "cedar", 2, ("-x" if sx > 0 else "+x", "-z", "+z"))
    if inside:
        m.poly([(sx * (HW - T), -HD, ZW), (sx * (HW - T), HD, ZW), (sx * (HW - T), 0, z_roof(0))], "cedar", (0, 1, 0), flip=sx > 0)


def walls(m, near=True):
    front_wall(m, near)
    m.wall((1, 0, 0), (-HW, HD, 0), (0, 1, 0), 2 * HW, Z0, ZW, T, [], Z0, near)
    a, ww, w0, w1 = WIN_END
    m.wall((0, 1, 0), (-HW, -HD, 0), (-1, 0, 0), 2 * HD, Z0, ZW, T, [(HD + a - ww, HD + a + ww, w0, w1)], Z0, near)
    m.wall((0, 1, 0), (HW, -HD, 0), (1, 0, 0), 2 * HD, Z0, ZW, T, [], Z0, near)
    for sx in (1, -1):
        gable(m, sx, near)
        x0, x1 = sorted((sx * (HW - .02), sx * (HW + .02)))
        m.box((x0, -HD + .03, ZW - .035), (x1, HD - .03, ZW + .04), "cedar", 1, ("-x" if sx > 0 else "+x", "-y", "+y"))
        for sy in (1, -1):                                               # corner posts
            x0, x1 = sorted((sx * (HW - .055), sx * (HW + .018)))
            y0, y1 = sorted((sy * (HD - .055), sy * (HD + .018)))
            m.box((x0, y0, Z0), (x1, y1, ZW - .02), "cedar", 2, ("-z", "+z"))
    if near:                                                              # floor
        m.poly([(-HW, -HD, Z0 + .004), (HW, -HD, Z0 + .004), (HW, HD, Z0 + .004), (-HW, HD, Z0 + .004)], "siding", (1, 0, 0))
    else:                                                                 # the doorway: one dark face
        cx, w, _zs, _zc = DOOR
        pts = [(cx - w, -HD + .02, Z0), (cx + w, -HD + .02, Z0)] + [(x, -HD + .02, z) for x, z in reversed(arc()[0])]
        y0, _n, p = L.STRIPS["metal"]
        m.face(pts, [(.5, (y0 + p / 2) / L.SIZE)] * len(pts))


def window(m, side, win, near=True):
    a, ww, w0, w1 = win
    f, d = .045, .02
    for s in (-1, 1):
        box(m, side, sorted((a + s * ww, a + s * (ww + f))), (0, d), (w0 - f, w1 + f), "white_s", "up", ("back",))
    for z in ((w0 - f, w0), (w1, w1 + f)):
        box(m, side, (a - ww, a + ww), (0, d - .001), z, "white_s", "along", ("back", "ends"))
    if near:
        zm = (w0 + w1) / 2
        box(m, side, (a - .010, a + .010), (-.012, .008), (w0, w1), "white_s", "up", ("top", "bottom", "back"))
        box(m, side, (a - ww, a + ww), (-.012, .006), (zm - .010, zm + .010), "white_s", "along", ("ends", "back"))
    q = [at(side, a - ww, -.008, w0), at(side, a + ww, -.008, w0), at(side, a + ww, -.008, w1), at(side, a - ww, -.008, w1)]
    m.face(q, [(0, 0)] * 4, MAT_GLASS)


# ------------------------------------------------------------------ base, porch
def base(m, near=True):
    x0, x1, y0, y1 = BASE
    g = .018                                                              # the lower course stands back
    zt = Z0 - .10
    ring = [Vector((x0, y0, 0)), Vector((x1, y0, 0)), Vector((x1, y1, 0)), Vector((x0, y1, 0))]
    mid = (ring[0] + ring[2]) / 2
    up = lambda p, z: Vector((p.x, p.y, z))
    inset = lambda p, k: Vector((p.x - math.copysign(k, p.x - mid.x), p.y - math.copysign(k, p.y - mid.y), 0))
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        p, q = inset(a, g), inset(b, g)
        m.poly([p, q, up(q, zt), up(p, zt)], "course", b - a)
        if near:
            m.poly([up(p, zt), up(q, zt), up(b, zt), up(a, zt)], "metal", b - a, flip=True)
        else:
            m.poly([up(a, zt), up(b, zt), up(b, Z0), up(a, Z0)], "course", b - a)
    if not near:
        for ya, yb in ((y0, y0 + .24), (y0 + .24, -HD), (HD, y1)):
            m.poly([(x0, ya, Z0), (x1, ya, Z0), (x1, yb, Z0), (x0, yb, Z0)], "course", (1, 0, 0))
        for xa, xb in ((x0, -HW), (HW, x1)):
            m.poly([(xa, -HD, Z0), (xb, -HD, Z0), (xb, HD, Z0), (xa, HD, Z0)], "course", (0, 1, 0))
        return
    D, c = .24, .016

    def block(p, along, inw, ln, depth, outs):
        """A paver: its top with worn-down edges, and the faces that show (outs: its start, outer, end side)."""
        h = m.r.uniform(-.004, .003)
        al, iw = Vector(along), Vector(inw)
        P = lambda s, t, z: p + al * s + iw * t + Vector((0, 0, z))
        e = .002
        top, low = Z0 + h, Z0 + h - c
        lo, hi = [(e, 0), (ln - e, 0), (ln - e, depth), (e, depth)], [(e + c, c), (ln - e - c, c), (ln - e - c, depth - c), (e + c, depth - c)]
        m.poly([P(s, t, top) for s, t in hi], "stone", al)
        for k in range(4):
            j = (k + 1) % 4
            m.poly([P(*lo[k], low), P(*lo[j], low), P(*hi[j], top), P(*hi[k], top)], "stone", al if k % 2 == 0 else iw)
        for k, on in zip((3, 0, 1), outs):
            j = (k + 1) % 4
            if on:
                m.poly([P(*lo[k], zt), P(*lo[j], zt), P(*lo[j], low), P(*lo[k], low)], "stone", al if k == 0 else iw)

    def row(p, along, inw, length, n, depth, ends):
        cuts = [0.0] + [length * (k + m.r.uniform(-.18, .18)) / n for k in range(1, n)] + [length]
        for k in range(n):
            block(Vector(p) + Vector(along) * cuts[k], along, inw, cuts[k + 1] - cuts[k], depth,
                  (ends and k == 0, True, ends and k == n - 1))
    W, H = x1 - x0, y1 - y0
    row((x0, y0, 0), (1, 0, 0), (0, 1, 0), W, 5, D, True)
    B = .155                                                             # the back row goes in under the wall
    row((x1, y1, 0), (-1, 0, 0), (0, -1, 0), W, 5, B, True)
    inner = H - D - B
    row((x1, y0 + D, 0), (0, 1, 0), (-1, 0, 0), inner, 4, D, False)
    row((x0, y1 - B, 0), (0, -1, 0), (1, 0, 0), inner, 4, D, False)
    yb = -HD + .01                                                       # the paving before the door
    m.poly([(x0 + D, y0 + D, Z0 - .006), (x1 - D, y0 + D, Z0 - .006), (x1 - D, yb, Z0 - .006), (x0 + D, yb, Z0 - .006)],
           "course", (1, 0, 0))


def porch(m, near=True):
    x0, x1 = PX
    p, zd = .052, Z0 + PAD_T
    n = 3 if near else 1
    ya, yb = PY - .06, -HD - (.018 if near else 0)
    for k in range(n):                                                   # deck boards along X
        a, b = ya + (yb - ya) * k / n, ya + (yb - ya) * (k + 1) / n - (.006 if near and k < n - 1 else 0)
        m.box((x0 - .04, a, zd - .022), (x1 + .04, b, zd), "cedar", 0, ("-z",))
    m.box((x0 - .02, ya + .015, Z0 - .01), (x1 + .02, yb, zd - .022), "cedar", 0, ("-z", "+z", "+y"))
    z0 = z_roof(PY0) + .022
    top = lambda y: z0 - (PY0 - y) * PTAN
    zb = top(PY) - .004
    for xa in (x0, x1 - p):
        m.box((xa, PY, zd), (xa + p, PY + p, zb - .02), "cedar", 2, ("-z", "+z"))
        m.box((xa + .006, PY + p, zb - .07), (xa + p - .006, -HD, zb - .02), "cedar", 1, ("-y", "+y"))
    m.box((x0 - .03, PY + .004, zb - .065), (x1 + .03, PY + p - .004, zb), "cedar", 0, ("+z",))
    if near:
        for xa, s in ((x0 + p, 1), (x1 - p, -1)):                        # curved brackets
            z = zb - .065
            prof = [(0, 0), (.10, 0), (.10, -.018), (.062, -.030), (.034, -.056), (.020, -.11), (0, -.11)]
            m.prism([Vector((xa + s * a, PY + .012, z + b)) for a, b in prof], (0, .028, 0), "cedar", u_dir=(s, 0, 1))


# ------------------------------------------------------------------ details
def lantern(m):
    cx, z = .075, .80
    y = -HD
    m.box((cx - .03, y - .012, z - .02), (cx + .03, y, z + .08), "metal", skip=("+y",))
    m.box((cx - .008, y - .085, z + .058), (cx + .008, y - .012, z + .074), "metal", skip=("+y",))
    c = Vector((cx, y - .085, 0))

    def frustum(z0, r0, z1, r1, strip, cap=None):
        a = [c + Vector((sx * r0, sy * r0, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        b = [c + Vector((sx * r1, sy * r1, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            j = (k + 1) % 4
            m.poly([a[k], a[j], b[j], b[k]], strip, a[j] - a[k])
        if cap in ("top", "both"):
            m.poly(b, strip, (1, 0, 0))
        if cap in ("bottom", "both"):
            m.poly(a, strip, (1, 0, 0), flip=True)
    frustum(z - .105, .026, z - .09, .038, "metal", "both")
    frustum(z - .09, .030, z + .02, .040, "white_s")                       # milky glass
    for sx in (-1, 1):                                                     # the corner bars
        for sy in (-1, 1):
            q = [[[c + Vector((sx * (r - .008 * (1 - i)), sy * (r - .008 * (1 - j)), zz)) for zz, r in
                   ((z - .09, .033), (z + .02, .043))] for j in (0, 1)] for i in (0, 1)]
            if sx < 0:
                q.reverse()
            if sy < 0:
                q = [k[::-1] for k in q]
            m.hexa(q, "metal", 2, ("-z", "+z"))
    frustum(z + .02, .054, z + .028, .054, "metal", "bottom")
    frustum(z + .028, .054, z + .062, .016, "metal")
    frustum(z + .062, .012, z + .09, .006, "metal", "top")


def cushion(m):
    """A plaid cushion just inside the door."""
    nx, ny = 5, 4
    cx, cy, w, d, h = DOOR[0] + .10, -HD + .30, .56, .44, .13
    y0, _n, p = L.STRIPS["plaid"]
    va, vb = (y0 + 1) / L.SIZE, (y0 + p - 1) / L.SIZE

    def P(i, j):
        s, t = 2 * i / nx - 1, 2 * j / ny - 1
        bulge = ((1 - s ** 4) * (1 - t ** 4)) ** .5
        return Vector((cx + s * w / 2 * (1 - .05 * t * t), cy + t * d / 2 * (1 - .05 * s * s), Z0 + .03 + h * bulge))
    for i in range(nx):
        for j in range(ny):
            u0, u1 = i * w / nx * L.PPM / L.SIZE, (i + 1) * w / nx * L.PPM / L.SIZE
            m.face([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], [(u0, va), (u1, va), (u1, vb), (u0, vb)], smooth=True)


def rect_uv(r):
    w, h = L.DECAL
    return [((r[0] + 1) / w, (r[1] + 1) / h), ((r[2] - 1) / w, (r[1] + 1) / h), ((r[2] - 1) / w, (r[3] - 1) / h), ((r[0] + 1) / w, (r[3] - 1) / h)]


def flower_box(m, cards, side, win, seed, near=True):
    r = random.Random(seed)
    a, _ww, w0, _w1 = win
    hw, d0, d1, zb, zt = .155, .0, .105, w0 - .135, w0 - .045
    box(m, side, (a - hw, a + hw), (d0, d1), (zb, zt), "cedar", "along", ("back", "top"))
    if near:
        i = .012
        for da, db, aa, ab in ((d1 - i, d1, -hw, hw), (d0, d0 + i, -hw, hw), (d0 + i, d1 - i, -hw, -hw + i), (d0 + i, d1 - i, hw - i, hw)):
            q = [at(side, a + aa, db, zt), at(side, a + ab, db, zt), at(side, a + ab, da, zt), at(side, a + aa, da, zt)]
            m.poly(q, "cedar", q[1] - q[0], flip=(q[1] - q[0]).cross(q[2] - q[0]).z < 0)
    q = [at(side, a + s, t, zt - .012) for s, t in ((-hw, d1), (hw, d1), (hw, d0), (-hw, d0))]
    m.poly(q, "metal", q[1] - q[0], flip=(q[1] - q[0]).cross(q[2] - q[0]).z < 0)
    if cards is None:
        return
    put = lambda pts, uv: cards.face([at(side, a + s, t, z) for s, t, z in pts], uv, MAT_CUT)
    fu = rect_uv(L.FOLIAGE)
    for t, lean, h, flip in ((.072, .035, .105, 0), (.04, -.005, .135, 1)):
        z = zt - .015
        uv = [fu[k] for k in ((1, 0, 3, 2) if flip else (0, 1, 2, 3))]
        put([(-hw + .02, t, z), (hw - .02, t, z), (hw + .005, t + lean, z + h), (-hw - .005, t + lean, z + h)], uv)
    k = L.FOLIAGE
    for s in (-.09, .08):
        put([(s, .02, zt - .01), (s, .095, zt - .01), (s * 1.3, .125, zt + .09), (s * 1.3, .01, zt + .09)],
            rect_uv((k[0] + 130, k[1], k[0] + 330, k[3])))
    s = r.uniform(-.06, .06)
    put([(s - .045, d1 + .006, zt - .055), (s + .045, d1 + .006, zt - .055), (s + .045, d1 + .004, zt + .03), (s - .045, d1 + .004, zt + .03)],
        rect_uv(L.TRAIL))
    for i, (s, t, z) in enumerate(((-.105, .07, .085), (-.035, .05, .135), (.055, .06, .125), (.11, .085, .075))):
        s, z, k = s + r.uniform(-.01, .01), zt + z + r.uniform(-.008, .008), r.uniform(.030, .037)
        uv = rect_uv(L.UMBELS[i % 3])
        put([(s - k, t, z - k), (s + k, t, z - k), (s + k, t, z + k), (s - k, t, z + k)], uv)
        put([(s, t - k, z - k), (s, t + k, z - k), (s, t + k, z + k), (s, t - k, z + k)], uv)
        put([(s - k, t + k * .8, z - k * .2), (s + k, t + k * .8, z - k * .2), (s + k, t - k * .8, z + k * .7), (s - k, t - k * .8, z + k * .7)], uv)


# ------------------------------------------------------------------ the versions
def meshes():
    """(house, flower cards): the cards apart, as the LODs treat them differently."""
    m, cards = Mesh(7), Mesh(7)
    base(m)
    roof(m)
    walls(m)
    window(m, FRONT, WIN)
    window(m, LEFT, WIN_END)
    door_frame(m)
    porch(m)
    lantern(m)
    cushion(m)
    flower_box(m, cards, FRONT, WIN, 3)
    flower_box(m, cards, LEFT, WIN_END, 8)
    return m, cards


def far():
    """From LOD2: flat roofs, plain base, no inside."""
    m = Mesh(7)
    base(m, False)
    roof(m, flat=True)
    walls(m, False)
    window(m, FRONT, WIN, False)
    window(m, LEFT, WIN_END, False)
    door_frame(m)
    porch(m, False)
    flower_box(m, None, FRONT, WIN, 3, False)
    flower_box(m, None, LEFT, WIN_END, 8, False)
    return m
