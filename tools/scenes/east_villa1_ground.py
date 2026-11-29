"""Puts Villa 1 (villa-mediterranean-1, the president's house) down on the levelled ground (user, 2026-11-28:
"Villa 1 is flying"). The user's hand placement left its podium 0.75 m above the east side's level (42.99 m);
this lowers the whole villa (its root empty, so every part and LOD comes along) until the podium's bottom is
SINK under the level, then lifts only its FrontPath slab back to PATH_UP over the ground (it sat 15 cm below
the podium's bottom and would otherwise vanish under the grass). Edits out/east.blend in place (backup
out/east_before_villa1_ground_<date>.blend); re-export with export_east.py afterwards.
    blender -b out/east.blend --python east_villa1_ground.py          (DRY=1: report only)
"""
import datetime
import json
import os
import shutil

import bpy
from mathutils import Vector

DRY = os.environ.get("DRY", "0") == "1"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "villa-mediterranean-1"
SINK = 0.01        # m the podium goes into the ground
PATH_UP = 0.02     # m the front path's top stands over the ground

level = json.load(open(os.path.join(HERE, "out", "east_built.json")))["ground"]
level = max(level.get("level_m", 42.99), 42.99) if isinstance(level, dict) else 42.99   # terrain: 42.98-42.99
root = bpy.data.objects[ROOT]
parts = [o for o in root.children_recursive if o.type == "MESH" and o.data.vertices]


def low(o):
    return min((o.matrix_world @ v.co).z for v in o.data.vertices)


def high(o):
    return max((o.matrix_world @ v.co).z for v in o.data.vertices)


podium = bpy.data.objects["%s_Podium" % ROOT]
drop = low(podium) - (level - SINK)
print("level %.3f, podium bottom %.3f -> lower the villa %.3f m" % (level, low(podium), drop))
if drop > 0.005:
    root.location.z -= drop
    bpy.context.view_layer.update()
    path = bpy.data.objects.get("%s_FrontPath" % ROOT)
    if path is not None:
        up = level + PATH_UP - high(path)
        if up > 0:
            path.matrix_world.translation += Vector((0, 0, up))
            bpy.context.view_layer.update()
        print("front path top now %.3f" % high(path))
    print("lowest part now %.3f, podium bottom %.3f" % (min(low(o) for o in parts if not o.get("lod", 0)), low(podium)))
    if not DRY:
        path_ = bpy.data.filepath
        backup = os.path.join(os.path.dirname(path_), "east_before_villa1_ground_%s.blend"
                              % datetime.date.today().isoformat())
        if not os.path.exists(backup):
            shutil.copy2(path_, backup)
        bpy.ops.wm.save_mainfile()
        print("saved", path_, "(backup", backup + ")")
