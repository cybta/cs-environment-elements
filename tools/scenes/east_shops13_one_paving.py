"""One-off (user, 2026-12-03: "merge the mesh of the shop and the road side walk and give it 1 texture"), for shops 1-3:

    blender -b --factory-startup "<East Side>/East Side Road and env.blend" --python east_shops13_one_paving.py -- road
    blender -b --factory-startup "<East Side>/shops/east-shops-1-3.blend" --python east_shops13_one_paving.py -- shop

road: rebuilds road-parking-shops-1-3-walk as east_shop_parking.forecourt's one paving (asphalt edge to the shop fronts) and cuts the road
sidewalk away under it. shop: deletes the tops of east-shops-1-3_Sidewalk at the walk's level (the front paving and its kerb strip, the
"concrete line"); the door steps stay. Backups in East Side/backups, once.
"""
import os
import shutil
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import east_shop_parking as P   # noqa: E402

mode = sys.argv[sys.argv.index("--") + 1]
src = bpy.data.filepath
folder = os.path.join(os.path.dirname(src) if mode == "road" else os.path.dirname(os.path.dirname(src)), "backups")
backup = os.path.join(folder, os.path.splitext(os.path.basename(src))[0] + "_before_one_paving_b_2026-12-03.blend")
if not os.path.exists(backup):
    shutil.copy2(src, backup)
if mode == "road":
    old = bpy.data.objects.get("road-parking-shops-1-3-walk")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    inst = {o.instance_collection.name: o for o in bpy.data.objects if o.instance_collection}
    P.LEVEL = 43.092 + 0.003
    road = P.Road()
    P.forecourt(inst["east-shops-1-3"].matrix_world.copy(), -35.0 + P.W1, road)
    for o in bpy.data.objects:
        o.hide_viewport = False
else:
    o = bpy.data.objects["east-shops-1-3_Sidewalk"]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dead = [f for f in bm.faces if f.normal.z > 0.9 and abs((o.matrix_world @ f.calc_center_median()).z - (-0.065)) < 0.01]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    print("   %s: %d top faces at the walk's level removed (door steps kept)" % (o.name, len(dead)))
bpy.ops.wm.save_mainfile()
print("SAVED", src)
