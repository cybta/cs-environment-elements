"""Geometry helpers for the bridges, on top of fence_geom.Parts (verts, faces, per-loop UVs, material index).

sweep   a cross section (x right, z up, in metres from the path) carried along the path: decks, kerbs, rails,
        lane lines. Its rings share vertices, so a whole deck or rail is ONE connected part: lod.py judges loose
        parts by size and would drop the short pieces of a sweep cut into separate faces.
prism   an upright solid on a ring of points (pier columns), also connected.
eased_solid  a slab on any outline, or a frame round a hole, its top edges eased (the fire pit lounge's caps).
rounded_block  an upright box with its four vertical corners rounded off (stone and concrete blocks: pillars, walls,
        abutments; user, 2026-11-29), the texture running on round the corners without a seam.
flat    one flat n-gon laid on the deck (lane arrows), bending with the path.

UVs are in metres (the materials scale them): U along the path, V round the section.
"""

import math

import bpy
from mathutils import Vector

from .bridge_path import UP

# A seam in U at each bend (see sweep). bmesh's dissolve treats UVs closer than ~0.01 as continuous; in metre
# UVs this is a 1.1 cm shift of the texture, which nobody sees.
BEND_SEAM = 0.011


def _newell(pts):
    n = Vector()
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n


def _add(P, idx, uvs, mat, want=None):
    """Append one face (vertex indices into P.verts), turned to face `want` if given."""
    if want is not None and _newell([Vector(P.verts[i]) for i in idx]).dot(want) < 0:
        idx, uvs = idx[::-1], uvs[::-1]
    P.faces.append(list(idx))
    P.uvs.append(list(uvs))
    P.mats.append(mat)
    return len(P.faces) - 1


def _add_u(uv, du):
    return (uv[0] + du, uv[1])


def _signed_area(prof):
    n = len(prof)
    return sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n)) / 2


def sweep(P, path, stations, profile, mats, closed=True, caps=True, uvfn=None, smooth=None, smooth_edges=()):
    """Carry `profile` [(x, z)] along `path` through `stations` (distances). mats: one material index per edge
    (edge i runs from point i to point i + 1; a closed profile has one more, back to the start). A closed
    profile may go either way round. An open one faces to the right of its direction of travel (x right,
    z up): list a level strip from right to left to face it up. caps: close the two ends (closed only).
    uvfn(s, x, z, v) -> (u, v) overrides the metre UVs (v = distance round the section).
    smooth_edges: edge indices shaded smooth (their face indices go into `smooth`)."""
    n = len(profile)
    edges = n if closed else n - 1
    flip = closed and _signed_area(profile) < 0
    vlen = [0.0]
    for i in range(edges):
        a, b = profile[i], profile[(i + 1) % n]
        vlen.append(vlen[-1] + ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
    uv = uvfn or (lambda s, x, z, v: (s, v))
    frames = [path.frame(s) for s in stations]
    # At each bend the U of the stretches after it toggles by BEND_SEAM (0 / BEND_SEAM / 0 ...): lod.py merges
    # coplanar faces with continuous UVs, and a level road's whole curved top would become one n-gon whose long
    # triangles smear the texture across the bend. Straight stretches still merge.
    nudge = [0.0] * len(stations)
    for k in range(1, len(stations) - 1):
        d0, d1 = frames[k][0] - frames[k - 1][0], frames[k + 1][0] - frames[k][0]
        bend = d0.length > 1e-6 and d1.length > 1e-6 and d0.angle(d1) > 0.0035
        nudge[k] = (BEND_SEAM - nudge[k - 1]) if bend else nudge[k - 1]
    rings = []
    for (p, _t, r) in frames:
        rings.append(len(P.verts))
        P.verts += [tuple(p + r * x + UP * z) for x, z in profile]
    first = len(P.faces)
    for k in range(len(stations) - 1):
        s0, s1 = stations[k], stations[k + 1]
        du = nudge[k]
        r = (frames[k][2] + frames[k + 1][2]).normalized()
        A, B = rings[k], rings[k + 1]
        for i in range(edges):
            j = (i + 1) % n
            (x0, z0), (x1, z1) = profile[i], profile[j]
            if abs(x1 - x0) + abs(z1 - z0) < 1e-6:
                continue
            nx, nz = (z1 - z0), -(x1 - x0)
            if flip:
                nx, nz = -nx, -nz
            want = r * nx + UP * nz
            v0, v1 = vlen[i], vlen[i + 1]
            fi = _add(P, [A + i, A + j, B + j, B + i],
                      [_add_u(uv(s0, x0, z0, v0), du), _add_u(uv(s0, x1, z1, v1), du),
                       _add_u(uv(s1, x1, z1, v1), du), _add_u(uv(s1, x0, z0, v0), du)],
                      mats[i], want)
            if smooth is not None and i in smooth_edges:
                smooth.append(fi)
    if closed and caps:
        for k, sign in ((0, -1.0), (len(stations) - 1, 1.0)):
            p, t, r = frames[k]
            fwd = Vector((t.x, t.y, 0.0)).normalized() * sign
            idx = [rings[k] + i for i in range(n)]
            uvs = [(x, z) for x, z in profile]
            _add(P, idx, uvs, mats[0] if len(set(mats)) == 1 else cap_mat(mats), fwd)
    return first


def cap_mat(mats):
    """The end of a section takes the material most of its edges have (concrete for a deck)."""
    return max(set(mats), key=list(mats).count)


def prism(P, ring, z0, z1, mat, smooth=None, round_edges=(), top=True, bottom=False):
    """An upright solid on `ring` (world xy points, either way round) from z0 to z1, its faces connected.
    round_edges: side indices shaded smooth. Metre UVs: U round the ring, V up."""
    ring = [Vector((p[0], p[1], 0.0)) for p in ring]
    n = len(ring)
    lo, hi = len(P.verts), len(P.verts) + n
    P.verts += [(p.x, p.y, z0) for p in ring] + [(p.x, p.y, z1) for p in ring]
    ccw = sum(ring[i].x * ring[(i + 1) % n].y - ring[(i + 1) % n].x * ring[i].y for i in range(n)) > 0
    u = 0.0
    for i in range(n):
        j = (i + 1) % n
        d = ring[j] - ring[i]
        want = Vector((d.y, -d.x, 0.0)) if ccw else Vector((-d.y, d.x, 0.0))
        fi = _add(P, [lo + i, lo + j, hi + j, hi + i], [(u, z0), (u + d.length, z0), (u + d.length, z1), (u, z1)],
                  mat, want)
        u += d.length
        if smooth is not None and i in round_edges:
            smooth.append(fi)
    if top:
        _add(P, [hi + i for i in range(n)], [(p.x, p.y) for p in ring], mat, UP)
    if bottom:
        _add(P, [lo + i for i in range(n)], [(p.x, p.y) for p in ring], mat, -UP)


def rounded_ring(center, a, b, L, W, r=0.04, segs=2):
    """Footprint of a box (L along a, W along b, centred on center) with its corners rounded to radius r in `segs`
    steps -> (counter-clockwise points, indices of the rounded sides)."""
    hx, hy = L / 2, W / 2
    r = min(r, hx * 0.45, hy * 0.45)
    if r < 0.002:
        r, segs = 0.0, 0
    pts, rounds = [], []
    for k, (sx, sy, a0) in enumerate(((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180))):
        cx, cy = sx * (hx - r), sy * (hy - r)
        for i in range(segs + 1):
            t = math.radians(a0 + 90 * i / max(segs, 1))
            pts.append(Vector(center) + a * (cx + r * math.cos(t)) + b * (cy + r * math.sin(t)))
            if i < segs:
                rounds.append(k * (segs + 1) + i)
    return pts, rounds


def rounded_block(P, center, a, b, L, W, z0, z1, mat, r=0.04, segs=2, top=True, bottom=False):
    """An upright box (L along horizontal a, W along b, z0..z1) with its four vertical corners rounded: one connected
    solid, U running on round it (no texture seam at the corners), the rounded sides shaded smooth."""
    a, b = Vector(a).normalized(), Vector(b).normalized()
    ring, rounds = rounded_ring(Vector((center[0], center[1], 0.0)), a, b, L, W, r, segs)
    prism(P, ring, z0, z1, mat, getattr(P, "smooth", None), set(rounds), top, bottom)


def _inset(poly, d):
    """A counter-clockwise outline moved d inward (negative: outward), corners kept on their bisectors."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((-e1.y, e1.x, 0.0)), Vector((-e2.y, e2.x, 0.0))      # inward (left) normals
        out.append(b + (n1 + n2) * (d / max(1.0 + n1.dot(n2), 1e-3)))
    return out


def eased_solid(P, outer, inner, z0, z1, mat, e=0.01):
    """A slab on a counter-clockwise outline (any shape, concave too) from z0 to z1, its top edges chamfered by e;
    `inner` (counter-clockwise, as many points as outer, one by one opposite them) cuts a hole through it (a frame).
    Metre UVs: the top, bottom and chamfers seen from above, the sides round the perimeter."""
    rings = [(outer, 1.0)] + ([(inner, -1.0)] if inner else [])
    made = []                                        # per ring: (bottom, under the chamfer, top) vertex indices
    for poly, side in rings:
        poly = [Vector((p.x, p.y, 0.0)) for p in poly]
        top = _inset(poly, e * side)                  # the top shrinks away from the edge it eases
        idx = []
        for pts, z in ((poly, z0), (poly, z1 - e), (top, z1)):
            idx.append(len(P.verts))
            P.verts += [(p.x, p.y, z) for p in pts]
        made.append((idx, len(poly), side))
        u = 0.0
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            d = poly[j] - poly[i]
            out = Vector((d.y, -d.x, 0.0)).normalized() * side       # away from the slab's body
            lo, mid, hi = idx
            _add(P, [lo + i, lo + j, mid + j, mid + i], [(u, z0), (u + d.length, z0), (u + d.length, z1 - e),
                                                          (u, z1 - e)], mat, out)
            _add(P, [mid + i, mid + j, hi + j, hi + i],
                 [tuple(Vector(P.verts[k]).xy) for k in (mid + i, mid + j, hi + j, hi + i)], mat, (out + UP).normalized())
            u += d.length
    o_idx, n, _s = made[0]
    xy = lambda k: tuple(Vector(P.verts[k]).xy)       # noqa: E731
    if not inner:
        _add(P, [o_idx[2] + i for i in range(n)], [xy(o_idx[2] + i) for i in range(n)], mat, UP)
        _add(P, [o_idx[0] + i for i in range(n)], [xy(o_idx[0] + i) for i in range(n)], mat, -UP)
        return
    i_idx = made[1][0]
    for i in range(n):                               # a frame: its top and bottom in quads between the two rings
        j = (i + 1) % n
        for lvl, want in ((2, UP), (0, -UP)):
            q = [o_idx[lvl] + i, o_idx[lvl] + j, i_idx[lvl] + j, i_idx[lvl] + i]
            _add(P, q, [xy(k) for k in q], mat, want)


def flat(P, path, s, pts, z, mat):
    """One face lying on the deck: pts [(along, across)] in metres from the spot s along the path, `z` above
    it, bending with the path. Facing up."""
    P.verts += [tuple(path.at(s + a, x, z)) for a, x in pts]
    base = len(P.verts) - len(pts)
    return _add(P, list(range(base, base + len(pts))), [(a, x) for a, x in pts], mat, UP)


def to_object(P, name, mats, coll, root, smooth=(), origin=Vector()):
    """The parts as one mesh object under `root` (parts built in world space; moved so `origin` is the
    root's spot)."""
    if origin.length:
        P.verts = [(v[0] - origin.x, v[1] - origin.y, v[2] - origin.z) for v in P.verts]
    me = P.mesh(name)
    for m in mats:
        me.materials.append(m)
    flags = [False] * len(me.polygons)
    for i in smooth:
        flags[i] = True
    me.polygons.foreach_set("use_smooth", flags)
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = root
    ob["roomgen_bridge_part"] = True
    return ob
