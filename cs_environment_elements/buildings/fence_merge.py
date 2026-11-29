"""Low-poly fence meshes: every straight run as one piece (user, 2026-11-28: "all the horizontal elements
should be 1 element along the whole side", "every pole is 3 sections ... make these elements 1 element",
the joints "should be lines in the material with normals": a game for low-end PCs).

The builders make one piece per bay (slats, the frame's top and bottom tubes, plinth boxes, old-fence
rails). Pieces of the same material and profile on one line, that touch or whose gap is hidden inside a
post or pillar, become one piece running through it. Pillars built as stacked blocks (fences from before)
become one box the same way, upwards. Slopes (bays stepping down), corners and openings break a run, since
the pieces no longer line up or nothing hides the gap. Anything left wholly inside a merged piece (the dark
joint slabs and pillar cores of old fences) goes.

How a rebuilt piece is mapped comes from its material:
  "block"  (material["fence_uv"], C_fence_block): fence_geom.block_uv, joints in the texture
  "slat"   (C_fence_slat_*): fence_geom.slat_uv, a board texture repeating along the whole slat
  plank    (the fence.png sheet, old fences' boards and rails): one plank per piece, so these merge up
           to WOOD_MAX only (a longer board would stretch its grain)
  metric   anything else (steel, render): metres
Pieces on "block" / "slat" materials are always rebuilt, so their UVs follow those rules.

upgrade_materials() moves a modern fence built before onto the low-poly materials first.
Runs after every build (fence_build.build) and on fences already in a file (fence.FENCEGEN_OT_merge).
"""

import os
import random

import bmesh
from mathutils import Vector

from . import fence_geom as fg

WOOD_MAX = 6.5          # m, longest merged plank-sheet board (~3x grain stretch)
TOL = 0.001             # m, pieces closer than this touch
COVER_TOL = 0.016       # m, a gap point this near a solid counts as hidden (old 1.2 cm block joints)
STEP = 0.01             # m between gap samples
UV_TAG = "fence_uv"


def uv_kind(mat):
    if mat is None:
        return "metric"
    if mat.get(UV_TAG) in ("block", "slat"):
        return mat[UV_TAG]
    if mat.use_nodes and mat.node_tree and any(
            n.type == "TEX_IMAGE" and n.image and os.path.basename(n.image.filepath).lower() == "fence.png"
            for n in mat.node_tree.nodes):
        return "plank"
    return "metric"


# Modern fences built before the low-poly materials: old name -> (new name, kind)
_UPGRADE = {"C_fence_concrete": ("C_fence_block", "block"),
            "C_fence_cedar": ("C_fence_slat_cedar", "slat"),
            "C_fence_old_wood": ("C_fence_slat_weathered", "slat")}


def upgrade_materials(me):
    """A modern fence mesh (slot 3 = C_fence_shadow) from before: concrete -> C_fence_block, plank-sheet
    slats -> the repeating slat materials. Old board fences are left alone. -> True if changed."""
    mats = list(me.materials)
    if len(mats) < 4 or mats[3] is None or not mats[3].name.startswith("C_fence_shadow"):
        return False
    from .fence_modern import tagged
    changed = False
    for i, m in enumerate(mats):
        key = m and m.name.split(".")[0]
        if key in _UPGRADE and not (key == "C_fence_concrete" and i != 0):
            me.materials[i] = tagged(*_UPGRADE[key])
            changed = True
    return changed


# --------------------------------------------------------------------------
# Solids: the boxes / prisms the mesh is made of
# --------------------------------------------------------------------------

def _solids(bm):
    """Faces grouped into solids: by shared vertices, and loose faces (Parts.poly, e.g. old plinth
    prisms) also by shared positions."""
    parent = {f.index: f.index for f in bm.faces}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    by_vert = {}
    for f in bm.faces:
        for v in f.verts:
            if v.index in by_vert:
                union(f.index, by_vert[v.index])
            else:
                by_vert[v.index] = f.index
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.index), []).append(f)
    by_pos = {}
    for g in groups.values():
        if len(g) == 1:
            for v in g[0].verts:
                k = tuple(round(c, 4) for c in v.co)
                if k in by_pos:
                    union(g[0].index, by_pos[k])
                else:
                    by_pos[k] = g[0].index
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.index), []).append(f)
    return list(groups.values())


def _canon(v):
    """One sign per direction: up-pointing, or else its first clear component positive."""
    if abs(v.z) > 1e-3:
        return v if v.z > 0 else -v
    return v if next(x for x in v if abs(x) > 1e-4) > 0 else -v


class Line:
    """A solid seen as a straight profile along unit `a`: cross axes b (nearest to up) and c,
    half sizes hb / hc, cross position cb / cc, extent lo..hi along a."""

    def __init__(self, a, b, pts):
        a, b = _canon(a), _canon(b)
        self.a, self.b, self.c = a, b, a.cross(b)
        bs, cs, along = [p.dot(self.b) for p in pts], [p.dot(self.c) for p in pts], [p.dot(a) for p in pts]
        self.cb, self.cc = (min(bs) + max(bs)) / 2, (min(cs) + max(cs)) / 2
        self.hb, self.hc = (max(bs) - min(bs)) / 2, (max(cs) - min(cs)) / 2
        self.cross = self.b * self.cb + self.c * self.cc      # the line's position across
        self.lo, self.hi = min(along), max(along)
        self.ok = all(abs(abs(x - self.cb) - self.hb) < TOL for x in bs) and \
            all(abs(abs(x - self.cc) - self.hc) < TOL for x in cs)


class Solid:
    """A solid's oriented box (orthonormal axes from its face normals) and its straight-profile Line, if
    any: along its longest axis when that lies flat and is clearly the longest (slats, tubes, rails,
    plinths), or upwards for a stack on a "block" material (old pillars)."""

    def __init__(self, faces, kinds):
        self.faces = faces
        self.mat = faces[0].material_index
        self.kind = kinds.get(self.mat, "metric")
        self.line = self.up = None
        self.box = False
        dirs = []
        for f in faces:
            n = f.normal
            if n.length > 0.5 and not any(abs(n.dot(d)) > 0.999 for d in dirs):
                dirs.append(n.normalized())
        if len(dirs) != 3 or any(abs(dirs[i].dot(dirs[j])) > 1e-3 for i in range(3) for j in range(i)):
            return
        self.box = True
        self.pts = pts = [v.co.copy() for f in faces for v in f.verts]
        # Exactly orthonormal axes from what is measured best: the longest edge (a tiny end face's float32
        # normal is off by ~4e-4: a millimetre at the far end of a 5 m slat), the biggest face's normal
        # made square to it, and their cross product. axes[0] is the longest.
        edge = max((lp.vert.co - lp.link_loop_next.vert.co for f in faces for lp in f.loops), key=lambda e: e.length)
        d0 = edge.normalized()
        big = max(faces, key=lambda f: f.calc_area()).normal
        if abs(big.dot(d0)) > 0.5:
            big = next(d for d in dirs if abs(d.dot(d0)) < 0.5)
        d1 = (big - d0 * big.dot(d0)).normalized()
        self.axes = [d0, d1, d0.cross(d1)]
        ext = [(min(p.dot(d) for p in pts), max(p.dot(d) for p in pts)) for d in self.axes]
        self.centre = sum((d * (lo + hi) / 2 for d, (lo, hi) in zip(self.axes, ext)), Vector())
        self.half = [(hi - lo) / 2 for lo, hi in ext]
        if any(f.material_index != self.mat for f in faces):
            return
        up = max(range(3), key=lambda i: abs(self.axes[i].z))
        k = 0
        rest = [i for i in range(3) if i != k]
        if k != up and self.half[k] >= 1.5 * max(self.half[i] for i in rest):
            line = Line(self.axes[k], self.axes[max(rest, key=lambda i: abs(self.axes[i].z))], pts)
            self.line = line if line.ok else None
        self.up = Line(self.axes[up], self.axes[next(i for i in range(3) if i != up)], pts) \
            if self.kind == "block" else None

    def inside(self, p, tol):
        q = p - self.centre
        return all(abs(q.dot(d)) <= h + tol for d, h in zip(self.axes, self.half))

    def aabb(self):
        return (Vector((min(p.x for p in self.pts), min(p.y for p in self.pts), min(p.z for p in self.pts))),
                Vector((max(p.x for p in self.pts), max(p.y for p in self.pts), max(p.z for p in self.pts))))


# --------------------------------------------------------------------------
# Runs
# --------------------------------------------------------------------------

def _covered(ln, t0, t1, covers):
    hb, hc = max(ln.hb - TOL, 0.0), max(ln.hc - TOL, 0.0)
    n = max(1, int((t1 - t0) / STEP))
    pts = [ln.a * (t0 + (t1 - t0) * k / n) + ln.b * (ln.cb + db) + ln.c * (ln.cc + dc)
           for k in range(n + 1) for db, dc in ((0, 0), (hb, hc), (hb, -hc), (-hb, hc), (-hb, -hc))]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) - Vector((COVER_TOL,) * 3)
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) + Vector((COVER_TOL,) * 3)
    near = [c for c, (clo, chi) in covers if all(clo[i] <= hi[i] and chi[i] >= lo[i] for i in range(3))]
    return all(any(c.inside(p, COVER_TOL) for c in near) for p in pts)


SAME_DIR = 0.99999      # cos of 0.26 degrees: sides drawn "in line" by hand still count as one line
SAME_POS = 0.01         # m across
SAME_SIZE = 0.002       # m


def _same_line(p, q):
    """q lies on p's line: same material, direction, profile, and q's middle within SAME_POS of p's line."""
    s, a = p
    t, b = q
    if s.mat != t.mat or abs(a.a.dot(b.a)) < SAME_DIR:
        return False
    if any(abs(x - y) > SAME_SIZE for x, y in zip(sorted((a.hb, a.hc)), sorted((b.hb, b.hc)))):
        return False
    v = (b.cross + b.a * (b.lo + b.hi) / 2) - (a.cross + a.a * (a.lo + a.hi) / 2)
    return (v - a.a * v.dot(a.a)).length < SAME_POS


def _runs(items, covers):
    """items: [(solid, line)] -> lists of them that become one piece, in order along the line."""
    lines = []
    for it in items:
        for line in lines:
            if _same_line(line[0], it):
                line.append(it)
                break
        else:
            lines.append([it])
    runs = []
    for line in lines:
        if len(line) > 1:                        # measure the whole line along its first piece
            a = line[0][1].a
            for s, ln in line[1:]:
                along = [p.dot(a) for p in s.pts]
                ln.lo, ln.hi = min(along), max(along)
        cap = WOOD_MAX if line[0][0].kind == "plank" else float("inf")
        line.sort(key=lambda it: it[1].lo)
        run = [line[0]]
        for it in line[1:]:
            prev = run[-1][1]
            ln = it[1]
            joins = (ln.lo - prev.hi <= TOL or _covered(prev, prev.hi, ln.lo, covers)) and \
                max(ln.hi, prev.hi) - run[0][1].lo <= cap
            if joins:
                run.append(it)
            else:
                runs.append(run)
                run = [it]
        runs.append(run)
    return runs


# --------------------------------------------------------------------------
# Rebuild
# --------------------------------------------------------------------------

def _wear_fit(s, ln, wear):
    """(reference point, its WearUV, signed u axis, signed v axis) reproducing the solid's WearUV
    (Parts.box: metres along the grain and across), or None."""
    if wear is None:
        return None
    f = s.faces[0]
    pts = [lp.vert.co.copy() for lp in f.loops]
    ws = [Vector(lp[wear].uv) for lp in f.loops]
    best = None
    for ua in (ln.a, -ln.a):
        for va in (ln.b, -ln.b, ln.c, -ln.c):
            err = sum(abs(w.x - ws[0].x - (p - pts[0]).dot(ua)) + abs(w.y - ws[0].y - (p - pts[0]).dot(va))
                      for p, w in zip(pts, ws))
            if best is None or err < best[0]:
                best = (err, ua, va)
    return (pts[0], ws[0], best[1], best[2]) if best[0] < 1e-3 else None


def merge_bmesh(bm, materials, seed=0):
    """Merge the straight runs of a fence bmesh in place -> (solids replaced, pieces made)."""
    bm.faces.ensure_lookup_table()
    bm.verts.index_update()
    bm.faces.index_update()
    kinds = {i: uv_kind(m) for i, m in enumerate(materials)}
    solids = [Solid(fs, kinds) for fs in _solids(bm)]
    covers = [(s, s.aabb()) for s in solids if s.box]
    # pillars first (block stacks upwards), then everything along its length
    runs = [r for r in _runs([(s, s.up) for s in solids if s.up and s.up.ok], covers) if len(r) > 1]
    taken = {id(s) for r in runs for s, _ in r}
    runs += _runs([(s, s.line) for s in solids if s.line and id(s) not in taken], covers)
    rebuild = [r for r in runs if len(r) > 1 or len(r[0][0].faces) > 6 or r[0][0].kind in ("block", "slat")]
    if not rebuild:
        return 0, 0
    gone = {id(s) for r in rebuild for s, _ in r}
    pieces = []
    for r in rebuild:
        ln = r[0][1]
        pieces.append((r, ln, ln.lo, max(it[1].hi for it in r)))

    def within(pts, piece):
        r, ln, lo, hi = piece
        return all(lo - 0.002 <= p.dot(ln.a) <= hi + 0.002 and abs(p.dot(ln.b) - ln.cb) <= ln.hb + 0.002
                                  and abs(p.dot(ln.c) - ln.cc) <= ln.hc + 0.002 for p in pts)

    for s in solids:                                   # joint slabs / pillar cores inside a merged piece
        if id(s) not in gone and s.box and any(within(s.pts, pc) for pc in pieces):
            gone.add(id(s))
    pieces = [pc for pc in pieces                      # ... also when they merged among themselves
              if not any(q is not pc and within([v for _, ln in pc[0] for v in (ln.a * ln.lo + ln.cross,
                                                                                 ln.a * ln.hi + ln.cross)], q)
                         and q[0][0][0].mat != pc[0][0][0].mat for q in pieces)]
    removed = [s for s in solids if id(s) in gone]

    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.active
    wear = bm.loops.layers.uv.get(fg.WEAR_UV)
    fits = [_wear_fit(r[0][0], ln, wear) if r[0][0].kind == "plank" else None for r, ln, _, _ in pieces]

    bmesh.ops.delete(bm, geom=list({f for s in removed for f in s.faces}), context="FACES")

    parts = fg.Parts(random.Random(seed))
    for (r, ln, lo, hi), fit in zip(pieces, fits):
        kind = r[0][0].kind
        centre = ln.a * (lo + hi) / 2 + ln.b * ln.cb + ln.c * ln.cc
        if kind == "block" or ln.hb >= ln.hc:          # width across: the up-most cross axis (slat faces)
            wdir, W, T = ln.b, 2 * ln.hb, 2 * ln.hc
        else:
            wdir, W, T = ln.c, 2 * ln.hc, 2 * ln.hb
        first = len(parts.faces)
        parts.box(centre, ln.a, wdir, hi - lo, W, T, mat=r[0][0].mat, uv=kind)
        for fi in range(first, len(parts.faces)):
            if fit is not None:
                p0, w0, ua, va = fit
                parts.wear[fi] = [(w0.x + (Vector(parts.verts[vi]) - p0).dot(ua),
                                   w0.y + (Vector(parts.verts[vi]) - p0).dot(va)) for vi in parts.faces[fi]]
            elif kind != "plank":
                parts.wear[fi] = parts.uvs[fi]            # like Parts.poly: WearUV = UVMap
    new_v = [bm.verts.new(co) for co in parts.verts]
    for fi, f in enumerate(parts.faces):
        face = bm.faces.new([new_v[i] for i in f])
        face.material_index = parts.mats[fi]
        for loop, co, wc in zip(face.loops, parts.uvs[fi], parts.wear.get(fi, parts.uvs[fi])):
            if uv is not None:
                loop[uv].uv = co
            if wear is not None:
                loop[wear].uv = wc
    bm.normal_update()
    return len(removed), len(pieces)


def merge_mesh(me, seed=0):
    """Merge a fence mesh's straight runs -> (faces before, faces after)."""
    before = len(me.polygons)
    bm = bmesh.new()
    bm.from_mesh(me)
    try:
        merge_bmesh(bm, list(me.materials), seed)
        bm.to_mesh(me)
    finally:
        bm.free()
    me.update()
    return before, len(me.polygons)
