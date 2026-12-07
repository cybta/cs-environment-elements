"""The game's workshop (house 6 of the old village, Grandpa's shop) as a West Side house file (user, 2026-12-07: "I
can't find the atelier or workshop that we are using in the game the blender file. so I can add it to the Western Side
map"; "if it's easier to get the glb file and import it"). Its Blender source (ref/the Big Scene/the Neighborhood.blend,
neighborhood-v2.blend) is gone from disk, so this imports what the game loads: data/models/village/workshop.gltf
(Lot_06_House, its glass, door and ceiling fluorescents; layout.json atelier_model) plus its sign
(parts/houses/Workshop_Sign.gltf) and its details (Lot_06_Details), put where the village has them.

Into houses/workshop.blend: collection "workshop", everything under the empty "workshop", moved so the house's middle
is at the origin on its lowest point (z 0) and turned so the door faces -Y (as the cottages: the road side), textures
packed into the file.

    blender -b --factory-startup --python west/import_workshop.py -- "<West Side>/houses/workshop.blend"
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

GAME = r"C:/cybta/carpentry simulator/data/models/village"
# file, where its objects go (the part files hold their mesh at the origin; the village's backdrop.gltf places them:
# glTF (x, y, z) -> Blender (x, -z, y)); the village lot's own fence, garden and mailbox are left out (the West Side
# lots have theirs)
FILES = [("workshop.gltf", None),
         ("parts/houses/Workshop_Sign.gltf", (-42.86848, 8.804242, 3.15)),
         ("parts/houses/Lot_06_Details.gltf", (-42.75, 13.25, 0.17))]
out = sys.argv[sys.argv.index("--") + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
for f, at in FILES:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GAME, f))
    for o in set(bpy.data.objects) - before:
        if at is not None and o.parent is None:
            o.location = Vector(at) + o.location
obs = [o for o in bpy.data.objects]
print("IMPORTED", [(o.name, o.type) for o in obs])
bpy.context.view_layer.update()

house = bpy.data.objects["Lot_06_House"]
pts = [house.matrix_world @ Vector(c) for c in house.bound_box]
c = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2,
            min(p.z for p in pts)))
door = bpy.data.objects["Lot_06_Door"]
dpts = [door.matrix_world @ Vector(k) for k in door.bound_box]
d = Vector((sum(p.x for p in dpts) / 8, sum(p.y for p in dpts) / 8, 0)) - Vector((c.x, c.y, 0))
turn = math.atan2(-1, 0) - math.atan2(d.y, d.x)                  # the door's side to -Y
print("HOUSE middle %s, door %.1f deg from it, turned %.1f deg" % (tuple(round(v, 2) for v in c),
                                                                 math.degrees(math.atan2(d.y, d.x)), math.degrees(turn)))
M = Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(-c)

coll = bpy.data.collections.new("workshop")
bpy.context.scene.collection.children.link(coll)
root = bpy.data.objects.new("workshop", None)
root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 2.0
coll.objects.link(root)
tops = [o for o in obs if o.parent is None]
for o in tops:
    o.matrix_world = M @ o.matrix_world
for o in obs:
    for cl in list(o.users_collection):
        cl.objects.unlink(o)
    coll.objects.link(o)
for o in tops:
    o.parent = root
bpy.context.view_layer.update()

allpts = [o.matrix_world @ Vector(k) for o in obs if o.type == "MESH" for k in o.bound_box]
print("SIZE x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (min(p.x for p in allpts), max(p.x for p in allpts),
      min(p.y for p in allpts), max(p.y for p in allpts), min(p.z for p in allpts), max(p.z for p in allpts)))
print("TRIS", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs if o.type == "MESH"))
for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
    bpy.data.objects.remove(o)
bpy.ops.file.pack_all()
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("saved", out, "images", [i.name for i in bpy.data.images])
