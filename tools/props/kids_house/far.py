"""Far versions of the kids house: the stand-ins its LOD2 and LOD3 are made from."""
import math

from mathutils import Vector

import kids_house as kh
import layout as L
from kit import MAT_GLASS, Mesh, strip_v


def flat_slope(m, pos, smax, a0, a1, lo_is_zero=True):
    """kids_house.slope without the steps between the courses: one quad per run of the shingle strip's rows."""
    n = round(smax / kh.E)
    y0, rows, px = L.STRIPS["shingle"]
    row = lambda i: (n - i + (7 if lo_is_zero else 2)) % rows
    z = kh.SLAB + .018
    off = m.r.random()
    u = lambda a: a * L.PPM / L.SIZE + off
    i = 0
    while i < n:
        j = i
        while j + 1 < n and row(j) > 0:
            j += 1
        s0, s1 = i * kh.E, (j + 1) * kh.E
        v0, v1 = (y0 + row(j) * px + 2) / L.SIZE, (y0 + (row(i) + 1) * px - 2) / L.SIZE
        p = [pos(s1, a0(s1), z), pos(s1, a1(s1), z), pos(s0, a1(s0), z), pos(s0, a0(s0), z)]
        t = [(u(a0(s1)), v0), (u(a1(s1)), v0), (u(a1(s0)), v1), (u(a0(s0)), v1)]
        if (p[1] - p[0]).cross(p[3] - p[0]).z < 0:
            p.reverse(), t.reverse()
        m.face(p, t)
        i = j + 1
    under = [pos(smax, a0(smax), 0), pos(smax, a1(smax), 0), pos(0, a1(0), 0), pos(0, a0(0), 0)]
    if (under[1] - under[0]).cross(under[3] - under[0]).z > 0:
        under.reverse()
    m.poly(under, "soffit", pos(smax, 1, 0) - pos(smax, 0, 0))
    q = [pos(smax, a0(smax), 0), pos(smax, a1(smax), 0), pos(smax, a1(smax), z), pos(smax, a0(smax), z)]
    out = pos(1, 0, 0) - pos(0, 0, 0)
    out.z = 0
    m.poly(q, "ridge", q[1] - q[0], flip=(q[1] - q[0]).cross(q[2] - q[0]).dot(out) < 0)


def flat_end(m, sx):
    """kids_house.end_wall without the hole: the round window is a dark disc in a flat white ring on the wall."""
    zc, n, x = 1.27, 10, sx * kh.HW
    m.wall((0, 1, 0), (x, -kh.HD, 0), (sx, 0, 0), 2 * kh.HD, kh.Z0, kh.ZW, kh.T, [], kh.Z0, inside=False)
    kh.siding_poly(m, [(x, -kh.HD, kh.ZW), (x, kh.HD, kh.ZW), (x, 0, kh.z_main(0))], (0, 1, 0), kh.ZW, sx < 0)
    P = lambda r, i: Vector((x + sx * .022, sx * math.cos(i / n * 2 * math.pi) * r,
                             zc + math.sin(i / n * 2 * math.pi) * r))
    va, vb = strip_v("white_s")
    for i in range(n):
        m.face([P(.157, i), P(.215, i), P(.215, i + 1), P(.157, i + 1)],
               [(i * .03, va), (i * .03, vb), (i * .03 + .03, vb), (i * .03 + .03, va)])
    m.face([P(.157, i) for i in range(n)], [(0, 0)] * n, MAT_GLASS)


def frames():
    """LOD3 only: the window and door frames as flat white strips on the wall."""
    m = Mesh(9)
    y, f = -kh.HD - .012, .052
    wc, ww, w0, w1 = kh.WIN
    dw, _, d1, _ = kh.DOOR
    for x0, x1, z0, z1, sill in ((wc - ww, wc + ww, w0, w1, True), (-wc - ww, -wc + ww, w0, w1, True),
                                 (-dw, dw, kh.ZF, d1, False)):
        bars = [(x0 - f, x0, z0, z1), (x1, x1 + f, z0, z1), (x0 - f, x1 + f, z1, z1 + f)]
        if sill:
            bars.append((x0 - f, x1 + f, z0 - f, z0))
        for a, b, c, d in bars:
            m.poly([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], "white_s", (1, 0, 0) if b - a > d - c else (0, 0, 1))
    return m


def shell():
    m = Mesh(7)
    full, end, kh.slope, kh.end_wall = kh.slope, kh.end_wall, flat_slope, flat_end
    try:
        kh.roof(m)
        kh.trims_roof(m)
        kh.walls(m)
    finally:
        kh.slope, kh.end_wall = full, end
    for s in (1, -1):
        glass_only(m, s * kh.WIN[0])
    kh.deck(m)
    kh.porch_posts(m)
    kh.chimney(m)
    kh.chalkboard(m)
    for leaf in (kh.door_top(True), kh.door_bottom(True)):
        add(m, leaf)
    return m


def glass_only(m, cx):
    _, ww, w0, w1 = kh.WIN
    y = -kh.HD + .004
    m.face([(cx - ww, y, w0), (cx + ww, y, w0), (cx + ww, y, w1), (cx - ww, y, w1)], [(0, 0)] * 4, MAT_GLASS)


def details():
    """LOD2 only: what still shows at that distance but not at LOD3's."""
    m = Mesh(9)
    for s in (1, -1):
        kh.window(m, s * kh.WIN[0])
    kh.door_frame(m)
    kh.porch_rails(m, balusters=False)
    boxes = Mesh(9)
    for cx, seed in ((kh.WIN[0], 3), (-kh.WIN[0], 8)):
        kh.flower_box(boxes, cx, seed)
    add(m, boxes, lambda mat: mat == 0)
    drop(m, MAT_GLASS)                                  # the shell has the panes
    return m


def add(m, other, wanted=lambda mat: True):
    for f, mat, s in zip(other.f, other.m, other.smooth):
        if wanted(mat):
            m.face([other.v[i] for i in f], [other.uv[i] for i in f], mat, s)


def drop(m, mat):
    keep = [(([m.v[i] for i in f]), [m.uv[i] for i in f], k, s) for f, k, s in zip(m.f, m.m, m.smooth) if k != mat]
    m.v, m.f, m.uv, m.m, m.smooth = [], [], [], [], []
    for face in keep:
        m.face(*face)
