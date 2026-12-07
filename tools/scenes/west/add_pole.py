"""One more old electric pole on the West Side road file, where two lots meet (user, 2026-12-06: "put one more Electric
poll between cottage-painted-9 and cottage-timber-4", lots 12 and 13): the street's line ended at
pole-old-electric-2arm-1 by lot 10, and the cottages past it had a long service cable or none.

  the pole   a 2-arm old pole like the end one, on the road side of the front fences near the two lots' shared corner
             (its surface 0.2 m off the fence, as drawn_street puts them; not on the corner post, clear of the gates)
  wires      a sagging span from the line's end pole to it, on both arms (appended to "power-lines")
  drops      the two cottages' service cables from the new pole (the old long one to lot 12 taken out of
             "service-drops"), under the eaves on the pole's side, as street.service_drops makes them

    blender -b "<West Side>/West Side Road and env.blend" --python west/add_pole.py -- <mode> [dry]

modes (MODES): 12-13 (done 2026-12-06: pole-old-electric-2arm-8), 13-end (near the far end of lot 13's front fence,
wired from 2arm-8, lot 13's cable from it).

Opened without --factory-startup (the installed add-on places the pole). Backs the file up once, saves over it (dry:
a copy in %TEMP%).
"""
import math
import os
import random
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from old_neighborhood.lots import place                                   # noqa: E402
from old_neighborhood.street import R0, insulators, sag, tube_mesh, wire_material   # noqa: E402
from cs_environment_elements.props import CATALOG as PROPS                 # noqa: E402

# mode: the lots (A, B: their shared front corner), where on A's front fence, the pole the wires come from, the cottages
# whose service cable comes from the new pole
MODES = {
    "12-13": dict(lots=("lot-12-outline", "lot-13-outline"), where="corner", from_pole="pole-old-electric-2arm-1",
                  cottages=("cottage-painted-9", "cottage-timber-4")),
    # user, 2026-12-06: "one more at the end of the cottage-timber-4 lot so it can give it electricity"
    "13-end": dict(lots=("lot-13-outline", "lot-12-outline"), where="end", from_pole="pole-old-electric-2arm-8",
                   cottages=("cottage-timber-4",)),
}
KEY = "pole_old_2arm"
OFF = 0.06 + 0.20 + R0                 # fence line -> pole axis (drawn_street: FENCE_HALF + POLE_GAP + R0)


def ring(name):
    o = bpy.data.objects[name]
    me, mw = o.data, o.matrix_world
    nb = {v.index: [] for v in me.vertices}
    for e in me.edges:
        a, b = e.vertices
        nb[a].append(b)
        nb[b].append(a)
    order, prev, cur = [0], None, 0
    while True:
        nxt = [k for k in nb[cur] if k != prev]
        if not nxt or nxt[0] == 0:
            break
        prev, cur = cur, nxt[0]
        order.append(cur)
    return [(mw @ me.vertices[i].co).to_2d() for i in order]


def ground(p, only=None):
    """The highest ground (terrain, roads, paths, patches) under p, from their meshes (they may be hidden here);
    only: object names to look at (None: all of them). None where there is none."""
    from mathutils.bvhtree import BVHTree
    best = None
    for o in [bpy.data.objects["terrain-preview"]] + list(bpy.data.collections["ON Ground"].objects):
        if only is not None and o.name not in only:
            continue
        if o.type != "MESH":
            continue
        mw = o.matrix_world
        bb = [mw @ Vector(c) for c in o.bound_box]
        if not (min(q.x for q in bb) <= p.x <= max(q.x for q in bb) and min(q.y for q in bb) <= p.y <= max(q.y for q in bb)):
            continue
        t = BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
        hit, *_ = t.ray_cast(Vector((p.x, p.y, 300.0)), Vector((0, 0, -1)))
        if hit is not None and (best is None or hit.z > best):
            best = hit.z
    if best is None and only is None:
        raise RuntimeError("no ground at %s" % (tuple(p),))
    return best


ROADS = ("dirt-roads", "road-to-bridge")


def _road_outside(mid, out):
    """Is the dirt road just outside this fence (a front fence), checked 1.5 .. 4 m out?"""
    return any(ground(mid + out * d, ROADS) is not None for d in (1.5, 2.5, 4.0))


def gates():
    out = []
    for o in bpy.data.collections["ON Fences"].all_objects:
        if o.name.endswith(("_Gate", "_Door")):
            w = o.dimensions.x
            r = o.matrix_world.to_euler().z
            h = o.matrix_world.translation.to_2d()
            out.append((h + Vector((math.cos(r), math.sin(r))) * w / 2, w))
    return out


def spot(lots, where, from_pole):
    """The pole's place on the road side of the front fences: by lots A and B's shared front corner ("corner"), or
    near the far end of A's front fence ("end")."""
    A, B = ring(lots[0]), ring(lots[1])
    road = bpy.data.objects[from_pole].location.to_2d()
    shared = sorted(((a - b).length, i, j) for i, a in enumerate(A) for j, b in enumerate(B))
    corners = [(i, j) for d, i, j in shared if d < 0.6]
    i, j = min(corners, key=lambda c: (A[c[0]] - road).length + 0 * c[1])   # the front one: nearer the street
    cands = []
    for poly, k, other in ((A, i, B),) + (((B, j, A),) if where == "corner" else ()):
        c = poly[k]
        for nb in (poly[k - 1], poly[(k + 1) % len(poly)]):
            e = (nb - c)
            if e.length < 1.5 or any((nb - q).length < 0.6 for q in other):
                continue                                   # the edge the two lots share
            t = e.normalized()
            out = Vector((-t.y, t.x))
            mid = c + e / 2
            if _inside(mid + out * 0.3, poly):
                out = -out                                 # away from the lot: the road side
            if not _road_outside(mid, out):
                continue                                   # a side fence (the two lots' fences aren't one line)
            for along in (0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
                if along < e.length - 0.6:
                    if where == "corner":
                        cands.append((along, c + t * along + out * OFF, -out, e.length))
                    else:                                   # from the fence's far end back
                        cands.append((along, nb - t * along + out * OFF, -out, e.length))
    if where == "end":                                      # the lot's front fence: its longest (lot 13 has a short
        top = max(c[3] for c in cands)                      # notch at the corner too)
        cands = [c for c in cands if c[3] == top]
    gs = gates()
    for along, p, facing, _len in sorted(cands, key=lambda c: c[0]):
        if all((p - g).length > w / 2 + 2.2 for g, w in gs):
            return p, facing
    raise RuntimeError("no spot on the front fence")


def _inside(p, poly):
    hit = False
    for k in range(len(poly)):
        a, b = poly[k - 1], poly[k]
        if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y):
            hit = not hit
    return hit


def span(a_key, a_m, b_key, b_m, rng):
    """street.Street._span for two single-sided poles: wire k of each arm to wire k, sagging."""
    ia, ib = insulators(a_key, a_m), insulators(b_key, b_m)
    pa0, pb0 = a_m.translation.to_2d(), b_m.translation.to_2d()
    ab = pb0 - pa0
    across = Vector((-ab.y, ab.x, 0)).normalized()
    droop = 0.25 + 0.012 * ab.length
    out = []
    for arm_a, arm_b in zip(ia, ib):
        pa = sorted((p for _s, p in arm_a), key=lambda p: p.dot(across))
        pb = sorted((p for _s, p in arm_b), key=lambda p: p.dot(across))
        for k, p in enumerate(pa):
            q = pb[round(k * (len(pb) - 1) / max(len(pa) - 1, 1))]
            out.append(sag(p, q, droop * rng.uniform(0.9, 1.15)))
    return out


def append(target, lines, radius):
    """Wires added to the mesh of `target` (one object, as the street script made it)."""
    tmp = tube_mesh("tmp-wires", lines, radius, wire_material(), bpy.data.collections["ON Street"])
    bm = bmesh.new()
    bm.from_mesh(target.data)
    inv = target.matrix_world.inverted()
    m = bmesh.new()
    m.from_mesh(tmp.data)
    m.transform(inv @ tmp.matrix_world)
    vmap = {v: bm.verts.new(v.co) for v in m.verts}
    for f in m.faces:
        bm.faces.new([vmap[v] for v in f.verts])
    m.free()
    bm.to_mesh(target.data)
    bm.free()
    me = tmp.data
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)


def drop_old(drops, cottage):
    """Takes the service cable that ends at this cottage out of "service-drops"; -> its end there (world) or None."""
    c = bpy.data.objects[cottage].matrix_world.translation
    bm = bmesh.new()
    bm.from_mesh(drops.data)
    bm.verts.ensure_lookup_table()
    mw = drops.matrix_world
    seen, end = set(), None
    for v0 in bm.verts:
        if v0 in seen:
            continue
        part, stack = set(), [v0]
        while stack:
            v = stack.pop()
            if v in part:
                continue
            part.add(v)
            stack += [e.other_vert(v) for e in v.link_edges]
        seen |= part
        near = min(part, key=lambda v: ((mw @ v.co).to_2d() - c.to_2d()).length)
        if ((mw @ near.co).to_2d() - c.to_2d()).length < 8.0:
            end = mw @ near.co
            bmesh.ops.delete(bm, geom=list(part), context="VERTS")
            break
    bm.to_mesh(drops.data)
    bm.free()
    return end


def walls_box(cottage):
    inst = bpy.data.objects[cottage]
    coll = inst.instance_collection
    w = next(o for o in coll.all_objects if o.name.endswith(("_GF_Walls", "_Casings")))
    pts = [w.matrix_world @ Vector(c) - coll.instance_offset for c in w.bound_box]    # the instance's space
    return inst.matrix_world, [min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts),
                               max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    dry = "dry" in argv
    mode = next(a for a in argv if a in MODES)
    cfg = MODES[mode]
    src = bpy.data.filepath
    rng = random.Random(sum(map(ord, mode)))
    p, facing = spot(cfg["lots"], cfg["where"], cfg["from_pole"])
    at = Vector((p.x, p.y, ground(p)))
    end = bpy.data.objects[cfg["from_pole"]]
    lamp = len(end.children) == 0                         # every other pole has a lamp
    pole = place(PROPS, "POLES", KEY, at, math.atan2(facing.y, facing.x), bpy.data.collections["ON Street"],
                 extra=lamp)
    bpy.context.view_layer.update()
    print("POLE %s at %.2f %.2f %.2f, lamp %s, %.1f m from %s" % (pole.name, at.x, at.y, at.z, lamp,
                                                                (at - end.location).length, end.name))
    lines = span(KEY, end.matrix_world.copy(), KEY, pole.matrix_world.copy(), rng)
    append(bpy.data.objects["power-lines"], lines, 0.007)
    print("WIRES %d added to power-lines" % len(lines))

    drops = bpy.data.objects["service-drops"]
    olds = {cot: drop_old(drops, cot) for cot in cfg["cottages"]}     # the old cables go: their ends under the eaves
    ref = next(((cot, e) for cot, e in olds.items() if e is not None), None)
    if ref is not None:
        m0, b0 = walls_box(ref[0])
        loc = m0.inverted() @ ref[1]
        sx = 1 if loc.x > 0 else -1
        dx, yr, zr = sx * loc.x - (b0[1] if sx > 0 else -b0[0]), loc.y - b0[2], loc.z - b0[4]
    else:
        dx, yr, zr = 0.08, 0.5, 2.95
    print("EAVES offsets: out %.2f, from the front %.2f, up %.2f (old drops %s)" % (dx, yr, zr, list(olds)))
    new = []
    for cot in cfg["cottages"]:
        m, b = walls_box(cot)
        to_pole = m.inverted() @ Vector((at.x, at.y, m.translation.z))
        s = 1 if to_pole.x > 0 else -1
        y = b[2] + yr if mode == "12-13" else min(max(to_pole.y, b[2] + yr), b[3] - yr)   # level with the pole
        house = m @ Vector(((b[1] if s > 0 else b[0]) + s * dx, y, b[4] + zr))
        toward = (house.to_2d() - at.to_2d()).normalized()
        pole_pt = pole.matrix_world.translation + Vector((toward.x * 0.13, toward.y * 0.13, 6.2))
        L = (house - pole_pt).length
        new.append(sag(pole_pt, house, 0.25 + 0.01 * L, 10))
        print("DROP %s: %.1f m" % (cot, L))
    append(drops, new, 0.009)

    if dry:
        out = os.path.join(os.environ.get("TEMP", "."), "road_pole_dry.blend")
        bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
    else:
        folder = os.path.join(os.path.dirname(src), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, "West Side Road and env_before_pole%s_2026-12-06.blend"
                              % ("" if mode == "12-13" else "_" + mode))
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
            print("backup", backup)
        out = src
        bpy.ops.wm.save_mainfile()
    print("saved", out)


main()
