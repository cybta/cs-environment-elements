"""The game's workshop (houses/workshop.blend, import_workshop.py) put on the West Side road file near cottage-timber-4
(user, 2026-12-07: "import it here West Side Road and env.blend it should be near cottage-timber-4 I can rotate it later
how I want no fences needed"). Linked like the cottages (library //houses/workshop.blend, collection "workshop") and
shown by an instance empty "workshop" in "ON Cottages".

Where: the free spot nearest lot 13 (its footprint 1.5 m clear of every lot outline, off the dirt road, clear of the
rocks, trees and poles round it, 4 m clear before its door), its door turned toward the road's end by lot 13
(pole-old-electric-2arm-9) and as near it as it goes, on the lowest ground under it.

    blender -b "<West Side>/West Side Road and env.blend" --python west/place_workshop.py -- [dry]
"""
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FOOT = (-4.57, 4.57, -8.68, 6.30)          # the workshop's footprint (local; door to -Y), import_workshop.py
NEAR = "lot-13-outline"
FACE = Vector((-249.28, -113.39))          # the road's end by lot 13 (pole-old-electric-2arm-9)
LOT_GAP = 1.5


def poly(name):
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


def inside(p, P):
    hit = False
    for k in range(len(P)):
        a, b = P[k - 1], P[k]
        if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y):
            hit = not hit
    return hit


def seg_dist(p, a, b):
    e = b - a
    t = max(0.0, min(1.0, (p - a).dot(e) / e.length_squared))
    return (p - (a + e * t)).length


def bvh(o):
    mw = o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])


def main():
    dry = "dry" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    lots = [poly(o.name) for o in bpy.data.collections["ON Lot Outlines"].objects if o.type == "MESH"]
    lot13 = poly(NEAR)
    obstacles = [(o.location.to_2d(), 1.2) for cn in ("ON Trees", "ON Rocks", "ON Street")
                 for o in bpy.data.collections[cn].all_objects if o.parent is None and o.type in ("MESH", "EMPTY")
                 and o.name != "power-lines" and o.name != "service-drops"]
    roads = [bvh(bpy.data.objects[n]) for n in ("dirt-roads", "road-to-bridge") if n in bpy.data.objects]
    ground = [bvh(o) for o in [bpy.data.objects["terrain-preview"]] + list(bpy.data.collections["ON Ground"].objects)
              if o.type == "MESH"]
    c0 = bpy.data.objects["cottage-timber-4"].location.to_2d()
    best = None
    for i in range(-36, 37):
        for j in range(-36, 37):
            c = c0 + Vector((i, j))
            if inside(c, lot13):
                continue
            f = FACE - c
            rz = math.atan2(f.x, -f.y)                       # local -Y (the door) toward FACE
            cs, sn = math.cos(rz), math.sin(rz)
            pts = [c + Vector((x * cs - y * sn, x * sn + y * cs))
                   for x in [FOOT[0] + (FOOT[1] - FOOT[0]) * k / 6 for k in range(7)]
                   for y in [FOOT[2] + (FOOT[3] - FOOT[2]) * k / 8 for k in range(9)]]
            if any(inside(p, P) for p in pts for P in lots):
                continue
            edge = min(seg_dist(p, P[k - 1], P[k]) for p in pts for P in lots for k in range(len(P)))
            if edge < LOT_GAP:
                continue
            if any((p - q).length < r for p in pts for q, r in obstacles):
                continue
            if any(t.ray_cast(Vector((p.x, p.y, 300)), Vector((0, 0, -1)))[0] is not None for p in pts for t in roads):
                continue
            apron = [c + Vector((x * cs - y * sn, x * sn + y * cs)) for x in (-2.0, 0.0, 2.0)
                     for y in (FOOT[2] - 1.0, FOOT[2] - 2.5, FOOT[2] - 4.0)]       # 4 m clear before the door
            if any(inside(p, P) for p in apron for P in lots) or                     any((p - q).length < r for p in apron for q, r in obstacles):
                continue
            d = min(seg_dist(p, lot13[k - 1], lot13[k]) for p in pts for k in range(len(lot13)))
            door = c + Vector((-FOOT[2] * sn, FOOT[2] * cs))
            score = d + 0.5 * (door - FACE).length                                # by lot 13, near the road's end
            if best is None or score < best[0]:
                best = (score, c, rz, pts, d)
    if best is None:
        raise SystemExit("no free spot near lot 13")
    _s, c, rz, pts, d = best
    zs = []
    for p in pts:
        hs = [t.ray_cast(Vector((p.x, p.y, 300)), Vector((0, 0, -1)))[0] for t in ground]
        hs = [h.z for h in hs if h is not None]
        if hs:
            zs.append(max(hs))
    z = min(zs)
    print("SPOT %.2f %.2f z %.2f (ground %.2f .. %.2f under it), door turned %.0f deg, %.1f m from lot 13's fence"
          % (c.x, c.y, z, min(zs), max(zs), math.degrees(rz), d))

    src = bpy.data.filepath
    lib = "//houses\\workshop.blend"
    if "workshop" not in bpy.data.collections:
        with bpy.data.libraries.load(bpy.path.abspath(lib), link=True, relative=True) as (s, t):
            t.collections = ["workshop"]
    coll = bpy.data.collections["workshop"]
    old = bpy.data.objects.get("workshop")
    if old is not None and old.instance_collection == coll:
        bpy.data.objects.remove(old)
    inst = bpy.data.objects.new("workshop", None)
    inst.instance_type, inst.instance_collection = "COLLECTION", coll
    inst.location = (c.x, c.y, z)
    inst.rotation_euler.z = rz
    bpy.data.collections["ON Cottages"].objects.link(inst)
    print("PLACED", inst.name, "from", coll.library.filepath if coll.library else "local")
    if dry:
        out = os.path.join(os.environ.get("TEMP", "."), "road_workshop_dry.blend")
        bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
    else:
        backup = os.path.join(os.path.dirname(src), "backups", "West Side Road and env_before_workshop_2026-12-07.blend")
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
            print("backup", backup)
        out = src
        bpy.ops.wm.save_mainfile()
    print("saved", out)


main()
