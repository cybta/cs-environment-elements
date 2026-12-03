"""East shop rows (user, 2026-12-02): (1) their sidewalks flush with the road's sidewalk and the parking lots, (2) realistic plants instead of the
low-poly leaf blobs. Run per shop file:

    blender -b --factory-startup "<East Side>/shops/east-shops-1-3.blend" --python east_shop_touchups.py

1. <row>_Sidewalk (front, with the kerb and a half step at each door) and <row>_SidewalkRing (sides, back) are lowered to local z -0.065 (world 43.095:
   the road's raised sidewalk is 43.092, the parking lots 43.095); each door's half step becomes two steps (to 0.045, then the floor at 0.15).
2. <row>_Props keeps its terracotta pots and black window boxes; its leaf blobs (C_hedge_leaves) go. A clipped shrub (nature/shrubs.py) grows out of
   every door pot, geraniums / petunias / marigolds (nature/flower_*: LODs like the villas' beds) fill every window box; they are filed in
   "<row> Yard" / "<row> Shop Plants". 3. LOD1-3 rebuilt. Backup once: East Side/backups/<row>_before_touchups_2026-12-02.blend.
"""
import os
import random
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

SRC = bpy.data.filepath
ROW = os.path.splitext(os.path.basename(SRC))[0]
kit.VILLA, kit.YARD = ROW, ROW + " Yard"
import villa2_garden as vg     # noqa: E402

WALK_TOP = -0.065
STEP_TOP = 0.045


def sidewalks():
    ob = bpy.data.objects[ROW + "_Sidewalk"]
    me = ob.data
    oz = ob.matrix_world.translation.z                 # the parts are lifted by the row's ground lift: work in its space
    names = [m.name if m else "" for m in me.materials]
    cap = {i for i, n in enumerate(names) if n == "C_wall_cap"}
    cap_verts = {v for p in me.polygons if p.material_index in cap for v in p.vertices}
    walk_top = max(me.vertices[i].co.z for p in me.polygons if p.material_index not in cap for i in p.vertices) + oz
    if walk_top <= WALK_TOP + 1e-4:
        print("sidewalk already lowered")
        return False
    for v in me.vertices:
        if v.index in cap_verts:
            v.co.z = (STEP_TOP if v.co.z + oz > walk_top + 1e-4 else WALK_TOP) - oz
        elif abs(v.co.z + oz - walk_top) < 1e-4:
            v.co.z = WALK_TOP - oz
    me.update()
    rob = bpy.data.objects[ROW + "_SidewalkRing"]
    ring, rz = rob.data, rob.matrix_world.translation.z
    rt = max(v.co.z for v in ring.vertices) + rz
    for v in ring.vertices:
        if abs(v.co.z + rz - rt) < 1e-4:
            v.co.z = WALK_TOP - rz
    ring.update()
    print("sidewalk top %.3f -> %.3f, ring %.3f -> %.3f, door steps -> %.3f" % (walk_top, WALK_TOP, rt, WALK_TOP, STEP_TOP))
    return True


def islands(bm, faces):
    """Connected groups of the given faces (shared vertices)."""
    left, out = set(faces), []
    while left:
        f = left.pop()
        group, stack = [f], [f]
        while stack:
            g = stack.pop()
            for v in g.verts:
                for h in v.link_faces:
                    if h in left:
                        left.remove(h)
                        group.append(h)
                        stack.append(h)
        out.append(group)
    return out


def plants():
    ob = bpy.data.objects[ROW + "_Props"]
    me = ob.data
    names = [m.name if m else "" for m in me.materials]
    if "C_hedge_leaves" not in names:
        print("no leaf blobs left")
        return False
    leaf = names.index("C_hedge_leaves")
    trim = names.index("C_villa_trim") if "C_villa_trim" in names else -1
    M = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    leafs = [f for f in bm.faces if f.material_index == leaf]
    trims = [f for f in bm.faces if f.material_index == trim]
    blobs = []
    for g in islands(bm, leafs):
        vs = {v for f in g for v in f.verts}
        P = [M @ v.co for v in vs]
        blobs.append((sum((p for p in P), Vector()) / len(P), P))
    # group blobs: by pot / window box (same x within 0.5 m and the same height band)
    groups = []
    for c, P in sorted(blobs, key=lambda b: (b[0].z > 1.5, b[0].x)):
        for gr in groups:
            if abs(gr[0][0].x - c.x) < 0.55 and (gr[0][0].z > 1.5) == (c.z > 1.5):
                gr.append((c, P))
                break
        else:
            groups.append([(c, P)])
    trim_boxes = []
    for g in islands(bm, trims):
        P = [M @ v.co for f in g for v in f.verts]
        trim_boxes.append((min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), min(p.z for p in P), max(p.z for p in P)))
    bmesh.ops.delete(bm, geom=leafs, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    from cs_environment_elements.buildings import lod
    lod._drop_unused_materials(me)
    n_sh = n_fl = 0
    for k, gr in enumerate(groups):
        P = [p for _c, pts in gr for p in pts]
        x0, x1 = min(p.x for p in P), max(p.x for p in P)
        y0, y1 = min(p.y for p in P), max(p.y for p in P)
        z0, z1 = min(p.z for p in P), max(p.z for p in P)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if z0 < 1.5:                                       # a door pot: a clipped shrub out of it
            w = max(x1 - x0, y1 - y0)
            kit.gen("Shop Plants", "shrub", cx, cy, (k * 47) % 360, z0 + (z1 - z0) * 0.08, kind="ROUND",
                    width=round(w * 1.05, 2), height=round((z1 - z0) * 1.1, 2), leaf=5.0, light=k % 2 == 1, seed=20 + k)
            n_sh += 1
        else:                                              # a window box: flowers along it, standing on the box's top
            box = [b for b in trim_boxes if b[0] < cx < b[1] and b[2] - 0.3 < cy < b[3] + 0.3 and b[5] < z1]
            top = max(b[5] for b in box) if box else z0 + 0.05
            bx0, bx1 = (min(b[0] for b in box), max(b[1] for b in box)) if box else (x0, x1)
            by = sum((b[2] + b[3]) / 2 for b in box) / len(box) if box else cy
            r = random.Random(100 + k)
            n = max(3, int((bx1 - bx0 - 0.1) / 0.17))
            kinds = ["GERANIUM", "PETUNIA", "GERANIUM", "MARIGOLD"] if k % 2 else ["PETUNIA", "GERANIUM", "PETUNIA", "GERANIUM"]
            pl = [(kinds[i % 4], bx0 + 0.08 + (bx1 - bx0 - 0.16) * (i + 0.5) / n, by + r.uniform(-0.03, 0.03), r.uniform(0, 360),
                   r.uniform(0.62, 0.75), 300 + k * 10 + i) for i in range(n)]
            vg.planted("Shop Plants", "flowers-window-%d" % (k + 1), pl, top - kit.GROUND)
            n_fl += 1
    print("plants: %d shrubs in door pots, %d window boxes planted" % (n_sh, n_fl))
    return True


def main():
    kit.pkg.register()
    bpy.context.scene.roomgen_lod.auto = False
    before = {c.name for c in bpy.data.collections}
    changed = [sidewalks(), plants()]
    if not any(changed):
        print("NOTHING TO DO", ROW)
        return
    from cs_environment_elements.buildings import lod
    root = bpy.data.objects[ROW]
    root["lod_preview"] = 0
    lod.build(root)
    print("LODs rebuilt:", {k: root.get(k) for k in ("lod0_tris", "lod1_tris", "lod2_tris", "lod3_tris")})
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    folder = os.path.join(os.path.dirname(os.path.dirname(SRC)), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, ROW + "_before_touchups_2026-12-02.blend")
    if not os.path.exists(backup):
        shutil.copy2(SRC, backup)
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else SRC
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=out != SRC)
    print("SAVED", out)


main()
