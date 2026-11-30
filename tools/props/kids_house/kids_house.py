"""Kids garden house. Front is -Y, metres, origin on the ground in the middle of the cabin.

One front gable only: it rises off the main roof and runs forward over the porch onto the two posts.
"""
import math
from mathutils import Vector
import layout as L
from kit import Mesh, MAT_CUT, MAT_GLASS, strip_v

# ------------------------------------------------------------------ dimensions
HW, HD = .95, .65                # half width / half depth of the cabin
Z0, ZF, ZW = .12, .26, 1.62      # wall bottom, floor, wall top
T = .03                          # wall thickness
TAN = 1.11                       # roof pitch, about 48 degrees
OV = .10                         # eave overhang
LX = HW + .12                    # roof half length
E = (HD + OV) / 9                # plan depth of one shingle course (9 on the main roof)
DROP = E                         # front gable ridge is one course below the main ridge
YP = -1.20                       # porch post line
YF = -1.31                       # front of the gable roof
SLAB = .045
CW = HD + OV - DROP              # half width of the front gable at the eave
XP = .47                         # porch posts
PORCH = -1.25                    # front edge of the deck

DOOR = (.27, .265, 1.43, .862)   # half width, bottom, top, split
WIN = (.61, .19, .88, 1.46)      # centre x, half width, bottom, top (clear opening)


def z_main(y):
    """Underside of the main roof."""
    return ZW + (HD - abs(y)) * TAN


def z_cross(x):
    """Underside of the front gable."""
    return ZW + (HD - DROP - abs(x)) * TAN


# ------------------------------------------------------------------ roof
def slope(m, pos, smax, a0, a1, lo_is_zero=True):
    """One roof slope. pos(s, a, dz) gives a point on the underside plane raised by dz;
    s = plan distance from the ridge, a = distance along the ridge, a0(s)..a1(s) the limits."""
    n = round(smax / E)
    y0, rows, px = L.STRIPS["shingle"]
    ctr = pos(smax * .5, (a0(smax) + a1(smax)) / 2, 0)
    sgn = (pos(smax, 0, 0) - pos(0, 0, 0)).cross(pos(0, 1, 0) - pos(0, 0, 0)).z
    for i in range(n):
        s0, s1 = i * E, (i + 1) * E
        row = (n - i + (7 if lo_is_zero else 2)) % rows
        v0, v1 = (y0 + row * px + 2) / L.SIZE, (y0 + (row + 1) * px - 2) / L.SIZE
        off = m.r.random()
        u = lambda a: a * L.PPM / L.SIZE + off
        hi, lo = SLAB + .002, SLAB + .018
        p = [pos(s1, a0(s1), lo), pos(s1, a1(s1), lo), pos(s0, a1(s0), hi), pos(s0, a0(s0), hi)]
        t = [(u(a0(s1)), v0), (u(a1(s1)), v0), (u(a1(s0)), v1), (u(a0(s0)), v1)]
        if (p[1] - p[0]).cross(p[3] - p[0]).z < 0:
            p.reverse(), t.reverse()
        m.face(p, t)
        last = i == n - 1
        base = SLAB - .012 if last else SLAB + .002
        q = [pos(s1, a0(s1), base), pos(s1, a1(s1), base), pos(s1, a1(s1), lo), pos(s1, a0(s1), lo)]
        vb = v0 + (10 if last else 5) / L.SIZE
        t = [(u(a0(s1)), vb), (u(a1(s1)), vb), (u(a1(s1)), v0), (u(a0(s1)), v0)]
        nn = (q[1] - q[0]).cross(q[3] - q[0])
        out = pos(1, 0, 0) - pos(0, 0, 0)
        out.z = 0
        if nn.dot(out) < 0:
            q.reverse(), t.reverse()
        m.face(q, t)
        if last:                                            # eave board under the bottom course
            q = [pos(s1, a0(s1), 0), pos(s1, a1(s1), 0), pos(s1, a1(s1), base), pos(s1, a0(s1), base)]
            nn = (q[1] - q[0]).cross(q[2] - q[0])
            m.poly(q, "ridge", q[1] - q[0], flip=nn.dot(out) < 0)
    # underside boards, one slice per repeat of the soffit strip
    y0, rows, px = L.STRIPS["soffit"]
    k = max(1, round(smax / math.cos(math.atan(TAN)) / .30))
    for i in range(k):
        s0, s1 = smax * i / k, smax * (i + 1) / k
        v0, v1 = (y0 + 1) / L.SIZE, (y0 + rows * px - 1) / L.SIZE
        off = m.r.random()
        u = lambda a: a * L.PPM / L.SIZE + off
        p = [pos(s1, a0(s1), 0), pos(s1, a1(s1), 0), pos(s0, a1(s0), 0), pos(s0, a0(s0), 0)]
        t = [(u(a0(s1)), v0), (u(a1(s1)), v0), (u(a1(s0)), v1), (u(a0(s0)), v1)]
        if (p[1] - p[0]).cross(p[3] - p[0]).z > 0:
            p.reverse(), t.reverse()
        m.face(p, t)


def roof(m):
    sm = HD + OV
    top = ZW + HD * TAN
    zc = top - DROP * TAN
    back = lambda s, a, dz: Vector((a, s, top - s * TAN + dz))
    front = lambda s, a, dz: Vector((a, -s, top - s * TAN + dz))
    slope(m, back, sm, lambda s: -LX, lambda s: LX)
    slope(m, front, sm, lambda s: max(0, s - DROP), lambda s: LX)
    slope(m, front, sm, lambda s: -LX, lambda s: min(0, DROP - s))
    for sg in (1, -1):
        cross = lambda s, a, dz, sg=sg: Vector((sg * s, a, zc - s * TAN + dz))
        slope(m, cross, CW, lambda s: YF, lambda s: -(s + DROP), False)
    # ridge caps
    h, w, zt = .014, .075, SLAB + .012
    def cap(axis, a0, a1, zr):
        P = (lambda s, a, z: Vector((a, s, z))) if axis == 'x' else (lambda s, a, z: Vector((s, a, z)))
        for sg in (1, -1):
            prof = [P(0, a0, zr + zt + h), P(sg * w, a0, zr + zt + h - w * TAN),
                    P(sg * w, a0, zr + zt - w * TAN - h * .6), P(0, a0, zr + zt - h * .6)]
            m.prism(prof, P(0, a1, 0) - P(0, a0, 0), "ridge")
    cap('x', -LX - .005, LX + .005, top)
    cap('y', YF - .005, -DROP + .02, zc)


def barge(m, pos, smax, t, depth=.115, strip="white"):
    """Two gable boards meeting at the ridge. pos(s, z) is a point on the gable plane at signed
    plan distance s from the ridge and height z above the roof's underside plane."""
    up = SLAB + .030
    for sg in (1, -1):
        end = smax + .035
        prof = [pos(0, up), pos(sg * end, up), pos(sg * (end - .035), up - depth * 1.22), pos(0, up - depth * 1.30)]
        m.prism(prof, t, strip, u_dir=prof[1] - prof[0])


def trims_roof(m):
    top = ZW + HD * TAN
    zc = top - DROP * TAN
    for sx in (1, -1):
        barge(m, lambda s, z, sx=sx: Vector((sx * LX, s, top - abs(s) * TAN + z)), HD + OV, (sx * .028, 0, 0))
        # rafter trim against the gable wall
        for sg in (1, -1):
            f = lambda s, z: Vector((sx * HW, s, top - abs(s) * TAN + z))
            m.prism([f(0, -.004), f(sg * (HD - .002), -.004), f(sg * (HD - .002), -.075), f(0, -.085)],
                    (sx * .014, 0, 0), "white_s", u_dir=f(sg, 0) - f(0, 0))
    barge(m, lambda s, z: Vector((s, YF, zc - abs(s) * TAN + z)), CW, (0, -.028, 0))
    for sg in (1, -1):
        f = lambda s, z: Vector((s, -HD, zc - abs(s) * TAN + z))
        e = CW - OV
        m.prism([f(0, -.004), f(sg * e, -.004), f(sg * e, -.075), f(0, -.085)], (0, -.014, 0), "white_s",
                u_dir=f(sg, 0) - f(0, 0))


# ------------------------------------------------------------------ walls
def siding_poly(m, pts, u_dir, zref, flip):
    m.poly(pts, "siding", u_dir, (0, 0, 1), v0=zref, flip=flip)


def ring(m, sx, zc, r0, r1, n=14):
    """Round window in an end wall: white ring, glass, reveal."""
    X = sx * HW
    P = lambda r, i, x: Vector((x, math.cos(i / n * 2 * math.pi) * r, zc + math.sin(i / n * 2 * math.pi) * r))
    va, vb = strip_v("white_s")
    x1 = X + sx * .022
    for i in range(n):
        j = i + 1
        u0, u1 = i * .03, j * .03
        for q, v in (
            ([P(r0, i, x1), P(r1, i, x1), P(r1, j, x1), P(r0, j, x1)], (va, vb)),
            ([P(r1, i, x1), P(r1, i, X), P(r1, j, X), P(r1, j, x1)], (va, va + .006)),
            ([P(r0, i, X - sx * T), P(r0, i, x1), P(r0, j, x1), P(r0, j, X - sx * T)], (va, va + .012)),
        ):
            uv = [(u0, v[0]), (u0, v[1]), (u1, v[1]), (u1, v[0])]
            if sx < 0:
                q.reverse(), uv.reverse()
            m.face(q, uv)
    m.face([P(r0, i if sx > 0 else -i, X - sx * .006) for i in range(n)], [(0, 0)] * n, MAT_GLASS)


def end_wall(m, sx):
    """Gable wall: rectangle with a square window cell, round infill, then the triangle above."""
    zc, r = 1.27, .165
    cell = .20
    o = Vector((sx * HW, -HD, 0))
    m.wall((0, 1, 0), o, (sx, 0, 0), 2 * HD, Z0, ZW, T,
           [(HD - cell, HD + cell, zc - cell, zc + cell)], Z0, reveal="siding")
    # remove the square reveal (4 quads just added) and fill the cell round the window
    for _ in range(4):
        f = m.f.pop()
        del m.v[-4:], m.uv[-4:]
        m.m.pop(), m.smooth.pop()
    n = 14
    for side, strip in ((0, "siding"), (1, "deck")):
        X = sx * (HW - T * side)
        rim = [Vector((X, math.cos(i / n * 2 * math.pi) * r, zc + math.sin(i / n * 2 * math.pi) * r)) for i in range(n)]
        def square(p):
            d = Vector((0, p.y, p.z - zc))
            k = cell / max(abs(d.y), abs(d.z))
            return Vector((X, d.y * k, zc + d.z * k))
        rep = .8 if side == 0 else .36
        zref = Z0
        for i in range(n):
            a, b = rim[i], rim[(i + 1) % n]
            sa, sb = square(a), square(b)
            pts = [a, sa, sb, b]
            ca, cb = (abs(abs(sa.y) - cell) < 1e-6), (abs(abs(sb.y) - cell) < 1e-6)
            if ca != cb:
                pts.insert(2, Vector((X, math.copysign(cell, (sa if ca else sb).y),
                                      zc + math.copysign(cell, (sb if ca else sa).z - zc))))
            keep = m.r.random
            m.r.random = lambda: m.panel_off[strip]
            # the cell straddles one strip repeat: split on it
            for zlo, zhi in bands(zc - cell, zc + cell, zref, rep):
                q = clip(pts, zlo, zhi)
                if len(q) >= 3:
                    nn = (q[1] - q[0]).cross(q[2] - q[0])
                    out = sx if side == 0 else -sx
                    m.poly(q, strip, (0, 1, 0), (0, 0, 1), v0=zref + rep * math.floor(((zlo + zhi) / 2 - zref) / rep),
                           flip=nn.x * out < 0)
            m.r.random = keep
    tri = lambda x: [Vector((x, -HD, ZW)), Vector((x, HD, ZW)), Vector((x, 0, z_main(0)))]
    siding_poly(m, tri(sx * HW), (0, 1, 0), ZW, sx < 0)
    for zlo, zhi in bands(ZW, z_main(0), ZW, .36):
        q = clip(tri(sx * (HW - T)), zlo, zhi)
        m.poly(q, "deck", (0, 1, 0), (0, 0, 1), v0=zlo, flip=sx > 0)
    ring(m, sx, zc, r - .008, .215, n)


def bands(z0, z1, zref, rep):
    out, k = [], zref + rep * math.floor((z0 - zref) / rep + 1e-6)
    while k < z1 - 1e-6:
        out.append((max(k, z0), min(k + rep, z1)))
        k += rep
    return out


def clip(pts, zlo, zhi):
    """Cut a convex polygon to a height band."""
    for lim, sg in ((zlo, 1), (zhi, -1)):
        res = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = (a.z - lim) * sg, (b.z - lim) * sg
            if da >= -1e-9:
                res.append(a)
            if (da > 1e-9 and db < -1e-9) or (da < -1e-9 and db > 1e-9):
                res.append(a + (b - a) * (da / (da - db)))
        pts = res
    return pts


def walls(m):
    dw, d0, d1, _ = DOOR
    wc, ww, w0, w1 = WIN
    holes = [(HW - wc - ww, HW - wc + ww, w0, w1), (HW - dw, HW + dw, d0 - .005, d1 + .004),
             (HW + wc - ww, HW + wc + ww, w0, w1)]
    m.wall((1, 0, 0), (-HW, -HD, 0), (0, -1, 0), 2 * HW, Z0, ZW, T, holes, Z0)
    m.wall((1, 0, 0), (-HW, HD, 0), (0, 1, 0), 2 * HW, Z0, ZW, T, [], Z0)
    e = CW - OV
    tri = [Vector((-e, -HD, ZW)), Vector((e, -HD, ZW)), Vector((0, -HD, z_cross(0)))]
    siding_poly(m, tri, (1, 0, 0), ZW, False)
    for zlo, zhi in bands(ZW, z_cross(0), ZW, .36):
        m.poly(clip([p + Vector((0, T, 0)) for p in tri], zlo, zhi), "deck", (1, 0, 0), (0, 0, 1), v0=zlo, flip=True)
    for sx in (1, -1):
        end_wall(m, sx)
        # corner posts and the band under the gable
        for sy in (1, -1):
            x0, x1 = sorted((sx * (HW - .045), sx * (HW + .016)))
            y0, y1 = sorted((sy * (HD - .05), sy * (HD + .016)))
            m.box((x0, y0, Z0 - .02), (x1, y1, ZW - .005), "white", skip=('+z',))
        x0, x1 = sorted((sx * HW, sx * (HW + .013)))
        m.box((x0, -HD + .05, ZW - .065), (x1, HD - .05, ZW), "white_s", skip=('-x' if sx > 0 else '+x', '-y', '+y'))
    m.box((-HW + .045, -HD - .013, ZW - .075), (HW - .045, -HD, ZW - .012), "white_s", skip=('+y', '-x', '+x'))
    m.box((-HW + .045, HD, ZW - .075), (HW - .045, HD + .013, ZW - .012), "white_s", skip=('-y', '-x', '+x'))


def window(m, cx):
    _, ww, w0, w1 = WIN
    y0, y1, f = -HD - .022, -HD, .052
    for x0, x1 in ((cx - ww - f, cx - ww + .004), (cx + ww - .004, cx + ww + f)):
        m.box((x0, y0, w0 - f), (x1, y1, w1 + f), "white_s", skip=('+y',))
    for z0, z1 in ((w0 - f, w0 + .004), (w1 - .004, w1 + f)):
        m.box((cx - ww + .004, y0 + .002, z0), (cx + ww - .004, y1, z1), "white_s", grain=0, skip=('+y', '-x', '+x'))
    zm = (w0 + w1) / 2
    m.box((cx - .012, -HD - .008, w0), (cx + .012, -HD + .012, w1), "white_s", skip=('-z', '+z'))
    for a, b in ((cx - ww, cx - .012), (cx + .012, cx + ww)):
        m.box((a, -HD - .006, zm - .012), (b, -HD + .010, zm + .012), "white_s", grain=0, skip=('-x', '+x'))
    m.face([(cx - ww, -HD + .004, w0), (cx + ww, -HD + .004, w0), (cx + ww, -HD + .004, w1), (cx - ww, -HD + .004, w1)],
           [(0, 0)] * 4, MAT_GLASS)


def door_frame(m):
    dw, d0, d1, _ = DOOR
    y0, f = -HD - .024, .055
    for x0, x1 in ((-dw - f, -dw), (dw, dw + f)):
        m.box((x0, y0, ZF), (x1, -HD, d1 + f), "white_s", skip=('+y', '-z'))
    m.box((-dw, y0 + .002, d1 + .004), (dw, -HD, d1 + f), "white_s", skip=('+y', '-x', '+x'))


# ------------------------------------------------------------------ door leaves
def hinge(m, x, y, z):
    """Strap hinge, knuckle at x, strap running +X on the face y."""
    m.box((x - .010, y - .012, z - .030), (x + .006, y + .001, z + .030), "metal", skip=('+y',))
    prof = [(x + .004, y - .005, z - .017), (x + .085, y - .005, z - .007), (x + .098, y - .005, z),
            (x + .085, y - .005, z + .007), (x + .004, y - .005, z + .017)]
    m.prism(prof, (0, .006, 0), "metal", u_dir=(1, 0, 0), skip=('back',))


def leaf_frame(m, z0, z1, rails, x0, x1, y0, y1, w=.058):
    g = .004
    for a, b in ((x0 + g, x0 + w), (x1 - w, x1 - g)):
        m.box((a, y0, z0), (b, y1, z1), "yellow")
    for a, b in rails:
        m.box((x0 + w, y0 + .001, a), (x1 - w, y1 - .001, b), "yellow", grain=0, skip=('-x', '+x'))


def door_top(plain=False):
    m = Mesh(41)
    dw, _, d1, sp = DOOR
    y0, y1 = -HD - .012, -HD + .022
    z0, z1 = sp + .003, d1
    leaf_frame(m, z0, z1, [(z0, z0 + .060), (z1 - .060, z1)], -dw, dw, y0, y1)
    a0, a1, b0, b1 = -dw + .058, dw - .058, z0 + .060, z1 - .060
    zm = (b0 + b1) / 2
    m.box((-.013, y0 + .005, b0), (.013, y1 - .005, b1), "yellow", skip=('-z', '+z'))
    for p, q in ((a0, -.013), (.013, a1)):
        m.box((p, y0 + .006, zm - .013), (q, y1 - .006, zm + .013), "yellow", grain=0, skip=('-x', '+x'))
    for y, fl in (((y0 + y1) / 2, False),):
        m.face([(a0, y, b0), (a1, y, b0), (a1, y, b1), (a0, y, b1)], [(0, 0)] * 4, MAT_GLASS)
    if not plain:                                           # plain: the far version
        hinge(m, -dw, y0, z1 - .032)
        hinge(m, -dw, y0, z0 + .034)
    return m


def door_bottom(plain=False):
    m = Mesh(43)
    dw, d0, _, sp = DOOR
    y0, y1 = -HD - .012, -HD + .022
    z0, z1 = d0, sp - .003
    leaf_frame(m, z0, z1, [(z0, z0 + .075), (z1 - .070, z1)], -dw, dw, y0, y1)
    a0, a1, b0, b1 = -dw + .058, dw - .058, z0 + .075, z1 - .070
    ny = 2
    for k in range(ny):                                     # boards run upright, strip used twice
        p, q = a0 + (a1 - a0) * k / ny, a0 + (a1 - a0) * (k + 1) / ny
        for y, fl in ((y0 + .010, False), (y1 - .010, True)):
            m.poly([(p, y, b0), (q, y, b0), (q, y, b1), (p, y, b1)], "tongue", (0, 0, 1), flip=fl)
    if plain:
        return m
    # little shelf on top of the lower leaf
    m.box((-dw + .004, y0 - .020, z1 - .014), (dw - .004, y0, z1), "yellow", skip=('+y',))
    hinge(m, -dw, y0, z1 - .050)
    hinge(m, -dw, y0, z0 + .040)
    # latch
    x = dw - .032
    m.box((x - .020, y0 - .005, z1 - .115), (x + .020, y0, z1 - .020), "metal", skip=('+y',))
    m.box((x - .007, y0 - .030, z1 - .075), (x + .007, y0 - .005, z1 - .061), "metal", skip=('+y',))
    m.box((x - .060, y0 - .036, z1 - .074), (x + .009, y0 - .026, z1 - .062), "metal")
    m.box((x - .012, y0 - .014, z1 - .108), (x + .030, y0 - .005, z1 - .094), "metal", skip=('+y',))
    return m


# ------------------------------------------------------------------ porch
def deck(m):
    rep = L.STRIPS["deck"][1] * .09
    x, e = -HW, .015
    while x < HW - 1e-6:                                    # boards run front to back
        x1 = min(x + rep, HW)
        y0, n, px = L.STRIPS["deck"]
        a = (y0 + 1) / L.SIZE
        b = (y0 + min(1, (x1 - x) / rep) * n * px - 1) / L.SIZE
        for ya, yb, z in ((PORCH - e, -HD, ZF), (-HD, HD, ZF)):
            u = lambda y: y * L.PPM / L.SIZE + x
            m.face([(x, ya, z), (x1, ya, z), (x1, yb, z), (x, yb, z)], [(u(ya), a), (u(ya), b), (u(yb), b), (u(yb), a)])
        x = x1
    m.box((-HW - e, PORCH - e, ZF - .022), (HW + e, PORCH, ZF), "white_s", skip=('+y', '+z'))
    for sx in (1, -1):
        lo, hi = sorted((sx * HW, sx * (HW + e)))
        m.box((lo, PORCH, ZF - .022), (hi, -HD - .016, ZF), "white_s", skip=('-x' if sx > 0 else '+x', '+y', '-y'))
        lo, hi = sorted((sx * (HW - .02), sx * HW))
        one_board(m, (lo, PORCH + .02, Z0), (hi, -HD, ZF - .022), 1)
        for y in (PORCH + .05, -HD - .06, HD - .12):
            lo, hi = sorted((sx * (HW - .11), sx * (HW - .02)))
            one_board(m, (lo, y, 0), (hi, y + .09, Z0 + .02), 2)
    one_board(m, (-HW, PORCH, Z0), (HW, PORCH + .02, ZF - .022), 0)
    m.poly([(-HW, PORCH, Z0 + .03), (-HW, HD, Z0 + .03), (HW, HD, Z0 + .03), (HW, PORCH, Z0 + .03)], "box", (1, 0, 0))


def one_board(m, lo, hi, grain):
    """Teal timber: the box strip mapping, squeezed onto a single siding board."""
    k = len(m.uv)
    m.box(lo, hi, "siding", grain=grain)
    y0, n, px = L.STRIPS["siding"]
    a, b = strip_v("siding")
    r0, r1 = (y0 + 2 * px + 7) / L.SIZE, (y0 + 3 * px - 7) / L.SIZE
    for i in range(k, len(m.uv)):
        u, v = m.uv[i]
        m.uv[i] = (u, r0 + (r1 - r0) * (v - a) / (b - a))


def porch_posts(m):
    p = .0325
    for sx in (1, -1):
        x = sx * XP
        m.box((x - p, YP - p, ZF), (x + p, YP + p, z_cross(XP + p) + .004), "white_s", skip=('-z', '+z'))
        # side beam from the wall to the post, carries the gable roof
        ze = z_cross(XP + .022) - .002
        m.box((x - .022, YF + .02, ze - .062), (x + .022, -HD, ze), "white_s", skip=('+y',))


def porch_rails(m, balusters=True):
    p = .0325
    for sx in (1, -1):
        x = sx * XP
        c = sx * (HW - .03)
        rp, zt = .027, ZF + .48
        m.box((c - rp, YP - rp, ZF), (c + rp, YP + rp, zt), "white_s", skip=('-z', '+z'))
        yb = -HD - .016
        m.box((c - rp, yb - .04, ZF), (c + rp, yb, zt), "white_s", skip=('-z', '+z', '+y'))
        lo, hi = sorted((x + sx * p, c + sx * .038))
        m.box((lo, YP - .034, zt), (hi, YP + .034, zt + .028), "white_s", grain=0)
        m.box((c - .038, YP + .034, zt), (c + .038, yb, zt + .028), "white_s", grain=1, skip=('-y', '+y'))
        lo, hi = sorted((x + sx * p, c - sx * rp))
        m.box((lo, YP - .014, ZF + .055), (hi, YP + .014, ZF + .095), "white_s", grain=0, skip=('-x', '+x'))
        m.box((c - .014, YP + rp, ZF + .055), (c + .014, yb - .04, ZF + .095), "white_s", grain=1, skip=('-y', '+y'))
        for k in range(4 if balusters else 0):
            q = lo + (hi - lo) * (k + 1) / 5
            m.box((q - .018, YP - .009, ZF + .095), (q + .018, YP + .009, zt), "white_s", skip=('-z', '+z'))
        ya, yb2 = YP + rp, yb - .04
        for k in range(5 if balusters else 0):
            q = ya + (yb2 - ya) * (k + 1) / 6
            m.box((c - .009, q - .018, ZF + .095), (c + .009, q + .018, zt), "white_s", skip=('-z', '+z'))
    # step
    for sx in (1, -1):
        x0, x1 = sorted((sx * .43, sx * .468))
        y = PORCH - .015
        prof = [(x0, y, .235), (x0, y - .07, .235), (x0, y - .30, .075), (x0, y - .30, 0), (x0, y - .22, 0), (x0, y, .08)]
        m.prism(prof, (x1 - x0, 0, 0), "white", u_dir=(0, 1, -.55))
    m.box((-.43, PORCH - .285, .118), (.43, PORCH - .075, .146), "white", skip=('-x', '+x'))


# ------------------------------------------------------------------ details
def chimney(m):
    cx, hx, hy = .50, .125, .10
    z0, z1 = 2.08, 2.53
    for n, a, b in (((0, -1), (-hx, -hy), (hx, -hy)), ((0, 1), (hx, hy), (-hx, hy)),
                    ((1, 0), (hx, -hy), (hx, hy)), ((-1, 0), (-hx, hy), (-hx, -hy))):
        pts = [(cx + a[0], a[1], z0), (cx + b[0], b[1], z0), (cx + b[0], b[1], z1), (cx + a[0], a[1], z1)]
        m.poly(pts, "siding", (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1), v0=z0 - .04)
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((cx + sx * (hx - .026), cx + sx * (hx + .009)))
            y0, y1 = sorted((sy * (hy - .026), sy * (hy + .009)))
            m.box((x0, y0, z0), (x1, y1, z1), "white_s", skip=('-z', '+z'))
    a, b, i, c = hx + .030, hy + .030, hx - .03, hy - .03
    for lo, hi in (((-a, -b), (a, -c)), ((-a, c), (a, b)), ((-a, -c), (-i, c)), ((i, -c), (a, c))):
        m.box((cx + lo[0], lo[1], z1), (cx + hi[0], hi[1], z1 + .055), "white_s",
              skip=() if lo[0] == -a and hi[0] == a else ('-y', '+y'))
    m.poly([(cx - i, -c, z1 + .005), (cx + i, -c, z1 + .005), (cx + i, c, z1 + .005), (cx - i, c, z1 + .005)], "metal", (1, 0, 0))


def chalkboard(m):
    hy, z0, z1, f, X = .41, .47, .98, .04, HW
    for a, b in ((z0 - f, z0), (z1, z1 + f)):
        m.box((X, -hy - f, a), (X + .024, hy + f, b), "yellow", grain=1, skip=('-x',))
    for a, b in ((-hy - f, -hy), (hy, hy + f)):
        m.box((X, a, z0), (X + .022, b, z1), "yellow", grain=2, skip=('-x', '-z', '+z'))
    x0, y0, x1, y1 = L.CHALK
    w, h = L.DECAL
    u0, v0, u1, v1 = (x0 + 2) / w, (y0 + 2) / h, (x1 - 2) / w, (y1 - 2) / h
    x = X + .009
    m.face([(x, -hy, z0), (x, hy, z0), (x, hy, z1), (x, -hy, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], MAT_CUT)


def rect_uv(rect):
    w, h = L.DECAL
    x0, y0, x1, y1 = rect
    return [((x0 + 1) / w, (y0 + 1) / h), ((x1 - 1) / w, (y0 + 1) / h), ((x1 - 1) / w, (y1 - 1) / h), ((x0 + 1) / w, (y1 - 1) / h)]


def flower_box(m, cx, seed):
    import random
    r = random.Random(seed)
    hw, y1, zb, zt = .235, -HD - .022, .725, .835
    y0 = y1 - .125
    t = .02                                                 # tapered: front and ends lean out
    c = [[[Vector((cx + sx * (hw - (0 if k else t)), (y0 + (0 if k else t)) if sy < 0 else y1, zt if k else zb))
           for k in (0, 1)] for sy in (-1, 1)] for sx in (-1, 1)]
    m.hexa(c, "box", 0, skip=('+z',))
    i = .012
    rim = [Vector((cx - hw, y0, zt)), Vector((cx + hw, y0, zt)), Vector((cx + hw, y1, zt)), Vector((cx - hw, y1, zt))]
    inn = [Vector((cx - hw + i, y0 + i, zt)), Vector((cx + hw - i, y0 + i, zt)), Vector((cx + hw - i, y1 - i, zt)), Vector((cx - hw + i, y1 - i, zt))]
    for k in range(4):
        j = (k + 1) % 4
        m.poly([rim[k], rim[j], inn[j], inn[k]], "box", rim[j] - rim[k])
    m.poly([p + Vector((0, 0, -.006)) for p in inn], "metal", (1, 0, 0))
    yc = (y0 + y1) / 2
    # leaves: three leaning cards along the box and one across it at each end
    fu = rect_uv(L.FOLIAGE)
    for dy, lean, h, flip in ((-.035, -.075, .17, 0), (.0, -.01, .215, 1), (.035, .02, .20, 0)):
        a, b = cx - hw - .020, cx + hw + .020
        a0, b0, z = cx - hw + .03, cx + hw - .03, zt - .02
        q = [(a0, yc + dy * .9, z), (b0, yc + dy * .9, z), (b, yc + dy + lean, z + h), (a, yc + dy + lean, z + h)]
        m.face(q, [fu[k] for k in ((1, 0, 3, 2) if flip else (0, 1, 2, 3))], MAT_CUT)
    for sx in (-1, 1):
        x = cx + sx * .13
        q = [(x, y0 + .015, zt - .01), (x, y1 - .015, zt - .01), (x + sx * .07, y1 - .005, zt + .15), (x + sx * .07, y0 - .03, zt + .15)]
        k = L.FOLIAGE
        m.face(q, rect_uv((k[0] + 130, k[1], k[0] + 330, k[3])), MAT_CUT)
    # trailing sprigs over the front
    for dx in (-.10, .09):
        x = cx + dx + r.uniform(-.02, .02)
        q = [(x - .065, y0 - .012, zt - .085), (x + .065, y0 - .012, zt - .085), (x + .065, y0 - .004, zt + .035), (x - .065, y0 - .004, zt + .035)]
        m.face(q, rect_uv(L.TRAIL), MAT_CUT)
    # flower heads: two crossed cards and a cap
    for k, (dx, dy, dz) in enumerate(((-.205, -.03, .115), (-.115, .015, .205), (-.065, -.055, .115),
                                      (.035, .0, .21), (.115, .02, .215), (.105, -.06, .135), (.195, -.01, .165))):
        p = Vector((cx + dx + r.uniform(-.012, .012), yc + dy, zt + dz + r.uniform(-.012, .012)))
        s = r.uniform(.046, .058)
        uv = rect_uv(L.UMBELS[k % 3])
        a = r.uniform(-.35, .35)
        for ang in (a, a + math.pi / 2):
            d, f = Vector((math.cos(ang), math.sin(ang), 0)) * s, Vector((0, 0, s * .86))
            m.face([p - d - f, p + d - f, p + d + f, p - d + f], uv, MAT_CUT)
        d, f = Vector((math.cos(a), math.sin(a), .0)) * s, Vector((-math.sin(a) * .8, math.cos(a) * .8, .55)) * s
        m.face([p - d - f, p + d - f, p + d + f, p - d + f], uv, MAT_CUT)


def meshes():
    """(House, Flowers, {door leaf: (Mesh, hinge)}): the flower boxes' cards apart, as LODs treat them differently."""
    m, cards = Mesh(7), Mesh(7)
    roof(m)
    trims_roof(m)
    walls(m)
    for s in (1, -1):
        window(m, s * WIN[0])
    door_frame(m)
    deck(m)
    porch_posts(m)
    porch_rails(m)
    chimney(m)
    chalkboard(m)
    boxes = Mesh(7)
    flower_box(boxes, WIN[0], 3)
    flower_box(boxes, -WIN[0], 8)
    for f, k in zip(boxes.f, boxes.m):
        (cards if k == MAT_CUT else m).face([boxes.v[i] for i in f], [boxes.uv[i] for i in f], k)
    hinge_x, hinge_y = -DOOR[0], -HD - .012
    return m, cards, {"DoorTop": (door_top(), (hinge_x, hinge_y, DOOR[3] + .003)),
                      "DoorBottom": (door_bottom(), (hinge_x, hinge_y, DOOR[1]))}
