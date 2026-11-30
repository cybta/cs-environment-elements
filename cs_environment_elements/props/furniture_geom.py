"""Shared pieces for the modern garden furniture: cushions, axis boxes, slatted
panels as one box, merging one Parts into another under a transform, and the modern armchair and sofa.

The armchair and sofa (user's pictures, 2026-11-29): chunky square-tube steel side loops with oak armrest pads on the
front of the arms, a steel front seat rail, oak side aprons, a slatted seat, a reclined back in a thick 4-piece oak
border round one thin slatted panel (one box with the slat picture, C_oak_slats: user, "the back as a single box with
just a material, the border thicker than the stripes"), vertical slats on the armchair, level ones and a steel strap
on the sofa; grey seat and back cushions, one pair per seat.

Material slot convention (the furniture's, shared by the fire pit lounge): 0 steel (C_villa_trim), 1 oak
(C_villa_cladding), 2 cushion, 3 slat panels (C_oak_slats).
Used by props/firepit_build.py and tools/props/build_modern_furniture.py.
"""

import math

import bmesh
from mathutils import Matrix, Vector

from ..buildings import fence_geom as fg
from .pergola_build import oak_slat

STEEL, OAK, CUSHION, SLATS = 0, 1, 2, 3
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
TUBE = 0.04                  # square steel tube
SLATS_PER_TILE, SLAT_PITCH = 8, 0.085    # C_oak_slats: tools/make_slat_textures.py
GRAIN_TILE = 1.2             # metres of slat per U tile
BORDER_W, BORDER_T = 0.06, 0.045         # the oak border round a slat panel (twice the panel's thickness)
PANEL_T = 0.02


def block(P, center, size, mat=STEEL):
    """An axis-aligned box: size = (x, y, z), metre UVs."""
    P.box(Vector(center), X, Y, size[0], size[1], size[2], mat, uv="metric")


def soft_box(P, center, a, b, size, r, mat=CUSHION):
    """A cushion: a box (size along a, b, a x b) with all its edges rounded (radius r), shaded smooth."""
    a, b = a.normalized(), b.normalized()
    c = a.cross(b).normalized()
    b = c.cross(a)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, offset_type="OFFSET", segments=3, profile=0.5,
                    affect="EDGES")
    bm.normal_update()
    base = len(P.verts)
    to_world = lambda co: Vector(center) + a * co.x + b * co.y + c * co.z   # noqa: E731
    P.verts += [tuple(to_world(v.co)) for v in bm.verts]
    for f in bm.faces:
        n = (a * f.normal.x + b * f.normal.y + c * f.normal.z).normalized()
        P.smooth.append(len(P.faces))
        P.faces.append([base + v.index for v in f.verts])
        P.uvs.append([fg.metric_uv(to_world(v.co), n) for v in f.verts])
        P.mats.append(mat)
    bm.free()


def merge(dst, src, matrix=Matrix(), mat_map=None):
    """Append Parts `src` to `dst`, its verts moved by `matrix`, material indices through mat_map (dict)."""
    base, first = len(dst.verts), len(dst.faces)
    dst.verts += [tuple(matrix @ Vector(v)) for v in src.verts]
    dst.faces += [[base + i for i in f] for f in src.faces]
    dst.uvs += [list(u) for u in src.uvs]
    dst.mats += [mat_map.get(m, m) if mat_map else m for m in src.mats]
    dst.smooth += [first + i for i in getattr(src, "smooth", [])]


def slat_panel(P, center, a, b, L, W, T, mat=SLATS):
    """A slatted panel as ONE box: L along a (the slats' length), W along b (across them), T thick; its faces show the
    slat picture at true size (slats SLAT_PITCH apart, starting at the panel's -b edge)."""
    first = len(P.faces)
    P.box(Vector(center), a, b, L, W, T, mat, uv="metric")
    a, b = a.normalized(), b.normalized()
    for fi in range(first, len(P.faces)):
        P.uvs[fi] = [((Vector(P.verts[i]) - center).dot(a) / GRAIN_TILE,
                      ((Vector(P.verts[i]) - center).dot(b) + W / 2) / (SLATS_PER_TILE * SLAT_PITCH))
                     for i in P.faces[fi]]


def bordered_panel(P, rng, center, a, b, L, W, slat_mat=SLATS, oak_mat=OAK):
    """A slatted section like the sofa's back: a 4-piece oak border (BORDER_W wide, BORDER_T thick) round one thin
    slat panel (one box, slats along a). L along a, W along b, centred on `center`, thickness along a x b. Used by
    the chaise longue (tools/props/build_modern_furniture.py) and the fire pit lounge's built-in benches."""
    bw = BORDER_W
    for f in (-1, 1):
        oak_slat(P, rng, center + b * f * (W / 2 - bw / 2), a, b, L, bw, BORDER_T, oak_mat)            # long sides
        oak_slat(P, rng, center + a * f * (L / 2 - bw / 2), b, a, W - 2 * bw, bw, BORDER_T, oak_mat)   # the ends
    slat_panel(P, center, a, b, L - 2 * bw + 0.01, W - 2 * bw + 0.01, PANEL_T, slat_mat)


def seating(P, rng, W, D, seats, back_slats):
    """An armchair (seats=1) or sofa at the origin, front to -Y. back_slats: "VERTICAL" or "LEVEL"."""
    T = 0.05                                                  # the side loops' tube
    arm, seat = 0.62, 0.36                                    # arm top, seat frame top
    for x in (-(W / 2 - T / 2), W / 2 - T / 2):               # side loops: ground bar, arm bar, two posts
        block(P, (x, 0, T / 2), (T, D, T))
        block(P, (x, 0, arm - T / 2), (T, D, T))
        for y in (-(D / 2 - T / 2), D / 2 - T / 2):
            block(P, (x, y, arm / 2), (T, T, arm - 2 * T + 0.002))
        oak_slat(P, rng, Vector((x, -D / 2 + 0.17, arm + 0.0125)), Y, X, 0.36, 0.075, 0.025)    # armrest pad
    wi = W - 2 * T
    yf, yb = -D / 2 + 0.09, D / 2 - 0.13                      # seat rails
    block(P, (0, yf, seat - 0.035), (wi, T, 0.07))            # steel front rail
    block(P, (0, yb, seat - 0.035), (wi, T, 0.07))            # and back rail
    for x in (-(wi / 2 - 0.0125), wi / 2 - 0.0125):            # oak side aprons
        oak_slat(P, rng, Vector((x, (yf + yb) / 2, seat - 0.035)), Y, Z, yb - yf - T, 0.07, 0.025)
    slat_panel(P, Vector((0, (yf + yb) / 2, seat - 0.012)), Y, X, yb - yf + T, wi - 0.05, 0.02)   # seat slats
    for k in range(1, seats):                                 # a sofa's seat joists between the seats
        block(P, (-wi / 2 + wi * k / seats, (yf + yb) / 2, seat - 0.045), (T, yb - yf - T, 0.05))

    lean = math.radians(14)
    u = Vector((0, math.sin(lean), math.cos(lean)))           # up the back
    nf = X.cross(u)                                           # its front (forward and up)
    z0 = seat - 0.07
    foot = Vector((0, yb + 0.02, z0))
    lb = (0.9 - z0) / math.cos(lean)
    wb, bw, bt = wi - 0.01, 0.06, 0.045                       # back width; border width, thickness
    mid = foot + u * (lb / 2)
    for x in (-(wb / 2 - bw / 2), wb / 2 - bw / 2):           # the border: two stiles up the sides...
        oak_slat(P, rng, mid + X * x, u, X, lb, bw, bt)
    for f in (bw / 2, lb - bw / 2):                           # ... and two rails across
        oak_slat(P, rng, foot + u * f, X, u, wb - 2 * bw, bw, bt)
    inner_l, inner_w = lb - 2 * bw + 0.01, wb - 2 * bw + 0.01  # the panel, thinner, its edges in the border
    if back_slats == "VERTICAL":
        slat_panel(P, mid, u, X, inner_l, inner_w, 0.02)
    else:
        slat_panel(P, mid, X, u, inner_w, inner_l, 0.02)
        straps = max(1, seats - 2)                            # one down the middle of a 2-3 seater
        for x in [-wb / 2 + wb * k / (straps + 1) for k in range(1, straps + 1)]:
            P.beam(foot + X * x - nf * (bt / 2 + 0.006), foot + X * x - nf * (bt / 2 + 0.006) + u * lb, nf, 0.04,
                   0.012, STEEL, uv="metric")                 # steel strap down the back
    cw = wb / seats
    for k in range(seats):                                    # cushions: a seat and a back one per seat
        x = -wb / 2 + cw * (k + 0.5)
        soft_box(P, Vector((x, (yf - 0.03 + yb) / 2, seat + 0.07)), X, Y, (cw - 0.01, yb - yf + 0.03, 0.14), 0.035)
        soft_box(P, foot + X * x + u * 0.43 + nf * (bt / 2 + 0.06), X, u, (cw - 0.02, 0.44, 0.12), 0.035)


def armchair(P, rng):
    """The modern armchair (user's picture): 0.76 x 0.8 m, arms 0.62 m, back 0.9 m, vertical slats in the back."""
    seating(P, rng, 0.76, 0.8, 1, "VERTICAL")


def sofa(P, rng, seats=3):
    """The modern sofa (user's picture): 3 seats 1.95 m wide, level slats in the back with a steel strap."""
    seating(P, rng, 0.25 + 0.57 * seats, 0.82, seats, "LEVEL")


def garden_table(P, rng, shape, L, W, H, slat_mat=SLATS):
    """A garden table to go with the chairs (user, 2026-11-29): coffee (H 0.4) or dining (H 0.75). Rectangular and
    square: the chairs' chunky square-tube loops at both ends (a bar on the ground, two posts, a bar under the top),
    steel rails along the sides, a cross bar in the middle of a long one, and the top a slat panel in the thick oak
    border (slats along the table). Round: see _round_table. L along X, W along Y, H to the top."""
    if shape == "ROUND":
        _round_table(P, rng, L, H, slat_mat)
        return
    T = 0.05 if H < 0.6 else 0.06
    inset = 0.0 if H < 0.6 else 0.05                           # a dining table's legs sit a little in from its ends
    zb = H - BORDER_T - T / 2                                   # the frame's top bars, right under the top
    xs = (-(L / 2 - T / 2 - inset), L / 2 - T / 2 - inset)
    for x in xs:
        block(P, (x, 0, T / 2), (T, W, T))                      # on the ground
        block(P, (x, 0, zb), (T, W, T))                         # under the top
        for y in (-(W / 2 - T / 2), W / 2 - T / 2):
            block(P, (x, y, (T + zb - T / 2) / 2), (T, T, zb - T / 2 - T + 0.002))    # posts between the bars
    for y in (-(W / 2 - T / 2), W / 2 - T / 2):
        block(P, (0, y, zb), (xs[1] - xs[0] - T, T, T))         # side rails
    if L > 2.2:
        block(P, (0, 0, zb), (T, W - 2 * T, T))                 # a long top's middle bearer
    bordered_panel(P, rng, Vector((0, 0, H - BORDER_T / 2)), X, Y, L, W, slat_mat)


def _round_table(P, rng, D, H, slat_mat):
    """A round dining table: an oak rim (BORDER_W wide, BORDER_T thick, eased edges) round a slat disc, on a steel
    pedestal: a round column, two crossed bars under the top and a crossed foot on the ground."""
    from ..buildings import bridge_geom as bg
    from ..buildings import quay_build as qb
    R, n = D / 2, 48
    ring = lambda r: [Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0))   # noqa
                      for k in range(n)]
    z0 = H - BORDER_T
    first = len(P.faces)
    bg.eased_solid(P, ring(R), ring(R - BORDER_W), z0, H, OAK, e=0.004)                 # the rim
    # the rim follows one board of the oak sheet round the circle (metre UVs would cross the sheet's joints and
    # stripe it): V along the rim, U across the board (up the edge, or across the top)
    from .pergola_build import oak_boards
    u0, u1 = rng.choice(oak_boards())
    for fi in range(first, len(P.faces)):
        pts = [Vector(P.verts[i]) for i in P.faces[fi]]
        upright = abs(bg._newell(pts).normalized().z) < 0.5
        th0 = math.atan2(pts[0].y, pts[0].x)
        uvs = []
        for p in pts:
            th = th0 + (math.atan2(p.y, p.x) - th0 + math.pi) % (2 * math.pi) - math.pi     # no jump at the seam
            f = (p.z - z0) / BORDER_T if upright else (p.xy.length - (R - BORDER_W)) / BORDER_W
            uvs.append((u0 + (u1 - u0) * min(max(f, 0.0), 1.0), th * R))
        P.uvs[fi] = uvs
    zc, r = H - BORDER_T / 2, R - BORDER_W + 0.005                                     # the slat disc in it
    pts = ring(r)
    tile = SLATS_PER_TILE * SLAT_PITCH
    for z, want in ((zc + PANEL_T / 2, Z), (zc - PANEL_T / 2, -Z)):
        base = len(P.verts)
        P.verts += [(p.x, p.y, z) for p in pts]
        bg._add(P, list(range(base, base + n)), [(p.x / GRAIN_TILE, (p.y + r) / tile) for p in pts], slat_mat, want)
    qb.tube(P, rng, P.smooth, [Vector((0, 0, 0.04)), Vector((0, 0, z0 - 0.04))], 0.05, segs=16, mat=STEEL)
    arm, foot = 0.8 * D, min(0.75 * D, 1.0)
    for a, b in ((X, Y), (Y, X)):
        P.box(Vector((0, 0, z0 - 0.02)), a, b, arm, 0.05, 0.04, STEEL, uv="metric")     # under the top
        P.box(Vector((0, 0, 0.02)), a, b, foot, 0.07, 0.04, STEEL, uv="metric")         # the foot


