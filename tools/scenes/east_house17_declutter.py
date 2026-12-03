"""East house 17's yard, things standing in each other (user, 2026-12-03, from in-game pictures; the same in Blender):

    blender -b --factory-startup "<East Side>/houses/east-house-17.blend" --python east_house17_declutter.py [-- dry]

1. The two wheelie bins stood inside the dog house (the dog house is moved; the bins stay by the gate); the crate in the raised beds and the greenhouse; the wheelbarrow in the
   raised beds; garden lamp 7 on path 7 and lamp 9 in the fire-pit lounge; shrub-5 in the square pergola; shrub-6 on path 7 (removed).
   Each is moved to the nearest free spot (free_spot: no mesh overlap with anything solid, CLEAR m round it, no tree trunk
   within TRUNK m, inside the lot).
2. Path 7 (house -> kitchen garden) ran on over the gravel bed, on top of the gravel's own stepping stones: its slabs past
   the gravel's edge removed (its hidden _Far strip shortened to match).
3. Path joins: path 4 (to the round gazebo) stood half on path 3's last slab: put on path 2's line, and path 3 given two
   slabs more so the corner where paths 2, 3 and 4 meet is paved. Paths 4-6 start JOIN m further from path 3 (their first
   slab touched path 3's).
4. Every flower-bed plant under something solid removed (east_house7_declutter.clear_plants).
Backup once: East Side/backups/east-house-17_before_declutter_2026-12-03.blend.
"""
import math
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import east_house7_declutter as h7     # noqa: E402  (registers the add-on)

MOVE = ["dog-house-new-1", "crate-old-1", "wheelbarrow-old-1", "lamp-new-garden-7",
        "lamp-new-garden-9", "shrub-5"]
REMOVE = ["shrub-6"]                              # moved, it only blocked the way into the kitchen garden
NOT_OBSTACLE = ("gravel-", "tree-", "rock-")     # standing on gravel is fine; trees: TRUNK
CLEAR, TRUNK, REACH, STEP = 0.08, 0.7, 3.0, 0.1
LOT = (-14.4, 16.8, -9.2, 19.2)                   # x0, x1, y0, y1 inside the hedges / fences
GRAVEL_EDGE = 14.57                               # gravel-kitchen-garden's south edge (y)
JOIN = 0.04


def lod0(o):
    return [c for c in [o] + list(o.children_recursive)
            if c.type == "MESH" and c.visible_get() and not c.name.endswith(("_LOD1", "_LOD2", "_LOD3"))]


def world_tris(o, dg):
    verts, polys = [], []
    for c in lod0(o):
        e = c.evaluated_get(dg)
        m = e.to_mesh()
        n = len(verts)
        verts += [c.matrix_world @ v.co for v in m.vertices]
        polys += [[n + i for i in p.vertices] for p in m.polygons]
        e.to_mesh_clear()
    return verts, polys


def free_spot(o, tops, dg, trunks):
    """Moves top object o to the nearest place (rings round it) where it overlaps nothing solid."""
    others = [t for t in tops if t is not o and not t.name.startswith(NOT_OBSTACLE)]
    ov, op = [], []
    for t in others:
        v, p = world_tris(t, dg)
        n = len(ov)
        ov += v
        op += [[n + i for i in q] for q in p]
    obst = BVHTree.FromPolygons(ov, op)
    v0, p0 = world_tris(o, dg)
    lo = Vector((min(v.x for v in v0), min(v.y for v in v0)))
    hi = Vector((max(v.x for v in v0), max(v.y for v in v0)))
    lift = Vector((0, 0, 0.01))                   # standing on the ground is not an overlap

    def ok(d):
        if lo.x + d.x < LOT[0] or hi.x + d.x > LOT[1] or lo.y + d.y < LOT[2] or hi.y + d.y > LOT[3]:
            return False
        for tx, ty in trunks:
            cx = min(max(tx, lo.x + d.x), hi.x + d.x)
            cy = min(max(ty, lo.y + d.y), hi.y + d.y)
            if math.hypot(tx - cx, ty - cy) < TRUNK:
                return False
        for e in ((0, 0), (CLEAR, 0), (-CLEAR, 0), (0, CLEAR), (0, -CLEAR)):
            s = d + Vector((e[0], e[1], 0)) + lift
            if obst.overlap(BVHTree.FromPolygons([v + s for v in v0], p0)):
                return False
        return True

    r = 0.0
    while r <= REACH + 1e-6:
        k = max(1, int(2 * math.pi * r / STEP))
        for i in range(k):
            a = 2 * math.pi * i / k
            d = Vector((r * math.cos(a), r * math.sin(a), 0))
            if ok(d):
                o.location += d
                bpy.context.view_layer.update()
                print("   %-22s moved %.2f m to (%.2f, %.2f)" % (o.name, r, o.location.x, o.location.y))
                return
        r += STEP
    print("   %-22s NO free spot within %.1f m: left" % (o.name, REACH))


def islands(bm):
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        isl, stack = [], [v]
        seen.add(v.index)
        while stack:
            a = stack.pop()
            isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        out.append(isl)
    return out


def trim_path7():
    o = bpy.data.objects["path-slabs-7_Path"]
    M = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dead = [v for isl in islands(bm) if max((M @ v.co).y for v in isl) > GRAVEL_EDGE for v in isl]
    n = len(islands(bm))
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    bm.to_mesh(o.data)
    left = len(islands(bm))
    end = max((M @ v.co).y for v in bm.verts)
    bm.free()
    far = bpy.data.objects["path-slabs-7_Far"]
    Fi = far.matrix_world.inverted()
    for v in far.data.vertices:
        w = far.matrix_world @ v.co
        if w.y > end:
            w.y = end
            v.co = Fi @ w
    print("   path-slabs-7: %d -> %d slabs, ends at y %.2f (gravel from %.2f)" % (n, left, end, GRAVEL_EDGE))


def path_joins():
    p2 = bpy.data.objects["path-slabs-2_Path"]
    x2 = [(p2.matrix_world @ v.co).x for v in p2.data.vertices]
    mid2 = (min(x2) + max(x2)) / 2
    p4 = bpy.data.objects["path-slabs-4"]
    m4 = bpy.data.objects["path-slabs-4_Path"]
    x4 = [(m4.matrix_world @ v.co).x for v in m4.data.vertices]
    dx = mid2 - (min(x4) + max(x4)) / 2
    p4.location.x += dx
    print("   path-slabs-4 moved %.2f m onto path 2's line (x %.2f)" % (dx, mid2))
    o = bpy.data.objects["path-slabs-3_Path"]
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    isl = islands(bm)
    xs = sorted(isl, key=lambda i: max((M @ v.co).x for v in i))
    last, prev = xs[-1], xs[-2]
    pitch = min((M @ v.co).x for v in last) - min((M @ v.co).x for v in prev)
    x_end = max(x2)
    k = 0
    while max((M @ v.co).x for v in last) + pitch * (k + 1) <= x_end + 0.02:
        k += 1
        geom = bmesh.ops.duplicate(bm, geom=list({f for v in last for f in v.link_faces}))["geom"]
        sh = Mi.to_3x3() @ Vector((pitch * k, 0, 0))
        bmesh.ops.translate(bm, verts=[g for g in geom if isinstance(g, bmesh.types.BMVert)], vec=sh)
    bm.to_mesh(o.data)
    bm.free()
    print("   path-slabs-3: %d slabs added (pitch %.2f) to pave the corner up to x %.2f" % (k, pitch, x_end))
    for n in ("path-slabs-4", "path-slabs-5", "path-slabs-6", "path-slabs-7"):
        bpy.data.objects[n].location.y += JOIN
    bpy.context.view_layer.update()


def main():
    src = bpy.data.filepath
    dry = "dry" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
    folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
    backup = os.path.join(folder, "east-house-17_before_declutter_2026-12-03.blend")
    if not dry and not os.path.exists(backup):
        shutil.copy2(src, backup)
    for n in REMOVE:
        h7.remove(n)
    trim_path7()
    path_joins()
    dg = bpy.context.evaluated_depsgraph_get()
    tops = [o for o in bpy.context.scene.objects if o.parent is None and lod0(o)]
    trunks = [(o.location.x, o.location.y) for o in tops if o.name.startswith("tree-")]
    for n in MOVE:
        free_spot(bpy.data.objects[n], tops, dg, trunks)
        dg = bpy.context.evaluated_depsgraph_get()
    h7.clear_plants()
    if dry:
        print("DRY RUN: not saved")
        return
    bpy.ops.wm.save_mainfile()
    print("SAVED", src)


if __name__ == "__main__":
    main()
