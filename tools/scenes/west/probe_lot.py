"""Reads one West Side lot out of the road file into the cottage's own space (user, 2026-12-06: furnish the old
neighbourhood's lots C1..C20, one at a time): out/west_lot_<nn>.json with
  cottage      the cottage instance on the lot, its world matrix
  outline      the lot's fence outline (cottage space, x y)
  gates        the fence's gate / door leaves on this lot: name, hinge (x y), size, rotation
  ground       a height grid (cottage space z of the ground: terrain, roads and paths), 0.5 m, over the lot + 6 m
  near         things already there (poles, bins, rocks, paths) within 6 m of the lot
and renders out/west_lot_<nn>_top.png (top view, 1 px = 2.5 cm, cottage space axes: +X right, +Y up).

    blender -b "<West Side>/West Side Road and env.blend" --python west/probe_lot.py -- <lot number>
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
n = int(sys.argv[sys.argv.index("--") + 1])
lot = bpy.data.objects["lot-%02d-outline" % n]
poly = [(lot.matrix_world @ v.co).xy for v in lot.data.vertices]


def inside(p, poly):
    c = False
    for i in range(len(poly)):
        a, b = poly[i], poly[i - 1]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            c = not c
    return c


cot = next(o for o in bpy.data.collections["ON Cottages"].objects if inside(o.matrix_world.translation.xy, poly))
M = cot.matrix_world.copy()
Mi = M.inverted()


def loc(p):
    q = Mi @ Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))
    return q


xs = [p.x for p in poly]
ys = [p.y for p in poly]
box = (min(xs) - 6, max(xs) + 6, min(ys) - 6, max(ys) + 6)

# ground: ray down onto the terrain and the ground meshes (roads, paths, patches); not fences, rocks, props
ground_obs = [bpy.data.objects["terrain-preview"]] + list(bpy.data.collections["ON Ground"].objects)


def _show(lc, wanted):
    """Unhide the view-layer collections holding the ground (a hidden one isn't in the depsgraph: no hits; the user
    hides "Context" at times). The road file isn't saved, so nothing needs putting back."""
    if any(o.name in lc.collection.all_objects for o in wanted):
        lc.hide_viewport = False
        lc.exclude = False
        for c in lc.children:
            _show(c, wanted)


_show(bpy.context.view_layer.layer_collection, ground_obs)
for o in ground_obs:
    o.hide_set(False)
    o.hide_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
keep = {o.name for o in ground_obs}
for o in bpy.context.scene.objects:
    if o.type == "MESH" and o.name not in keep:
        o.hide_set(True)
dg.update()
lxs = [loc((x, y)).x for x in box[:2] for y in box[2:]]
lys = [loc((x, y)).y for x in box[:2] for y in box[2:]]
x0, x1, y0, y1 = math.floor(min(lxs)), math.ceil(max(lxs)), math.floor(min(lys)), math.ceil(max(lys))
step = 0.5
grid = []
for j in range(int((y1 - y0) / step) + 1):
    row = []
    for i in range(int((x1 - x0) / step) + 1):
        w = M @ Vector((x0 + i * step, y0 + j * step, 0))
        hit, at, *_ = bpy.context.scene.ray_cast(dg, Vector((w.x, w.y, w.z + 200)), Vector((0, 0, -1)))
        row.append(round((Mi @ at).z, 3) if hit else None)
    grid.append(row)

gates = []
for o in bpy.data.objects:
    if o.get("hinge") and o.type == "MESH" and inside(o.matrix_world.translation.xy, [p for p in poly]) is not None:
        h = loc(o.matrix_world.translation)
        d = min(((o.matrix_world.translation.xy - poly[i]).length for i in range(len(poly))), default=99)
        near_lot = x0 <= h.x <= x1 and y0 <= h.y <= y1
        if near_lot:
            gates.append(dict(name=o.name, hinge=[round(h.x, 3), round(h.y, 3), round(h.z, 3)],
                              dims=[round(v, 3) for v in o.dimensions],
                              rot=round(o.matrix_world.to_euler().z - M.to_euler().z, 4)))

near = []
for o in bpy.context.scene.objects:
    if o.parent is None and o.name != cot.name and o.name != lot.name:
        p = loc(o.matrix_world.translation)
        if x0 <= p.x <= x1 and y0 <= p.y <= y1 and o.type in ("MESH", "EMPTY"):
            near.append(dict(name=o.name, at=[round(p.x, 2), round(p.y, 2), round(p.z, 2)],
                             coll=o.users_collection[0].name))

data = dict(lot=n, cottage=cot.name, house_file=cot.get("house_file"), matrix=[list(r) for r in M],
            outline=[[round(loc(p).x, 3), round(loc(p).y, 3)] for p in poly],
            outline_world=[[round(p.x, 3), round(p.y, 3)] for p in poly],
            gates=gates, near=near, ground=dict(x0=x0, y0=y0, step=step, z=grid))
path = os.path.join(OUT, "west_lot_%02d.json" % n)
json.dump(data, open(path, "w"), indent=1)
print("WROTE", path, cot.name, "gates", [g["name"] for g in gates])
if "norender" in sys.argv:              # (the top view: a few minutes; draw_plan.py draws a planned yard instead)
    bpy.ops.wm.quit_blender()

# top view in cottage space
for o in bpy.context.scene.objects:
    o.hide_set(False)
sc = bpy.context.scene
cam = bpy.data.objects.new("TopCam", bpy.data.cameras.new("TopCam"))
sc.collection.objects.link(cam)
cam.data.type, cam.data.clip_end = "ORTHO", 500
w, h = x1 - x0, y1 - y0
cam.data.ortho_scale = max(w, h)
cam.matrix_world = M @ Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 80))
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.render.resolution_x, sc.render.resolution_y = int(w * 40), int(h * 40)
sun = bpy.data.objects.new("S", bpy.data.lights.new("S", "SUN"))
sun.data.energy = 3
sun.rotation_euler = (0.5, 0, 0.6)
sc.collection.objects.link(sun)
sc.render.filepath = os.path.join(OUT, "west_lot_%02d_top.png" % n)
bpy.ops.render.render(write_still=True)
print("BOX", x0, x1, y0, y1)
