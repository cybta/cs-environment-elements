"""Exports a valley quarter's ROAD AND ENV file (split_valley.py) to the game, and where its buildings stand.

    blender -b --factory-startup "<side> Road and env.blend" --python export_env.py -- <out .gltf> <texture dir> <placements.json> <houses res:// dir>

Exports everything but the linked buildings, the lot outlines, the context (terrain preview, water) and the trees,
bushes and rocks the user places in Godot (LEAVE_OUT): fences (LOD1-3 built from their cards when they have none),
asphalt, sidewalks, driveways, walks, the fountain spot, street props, ground patches. glTF SEPARATE like the houses
(the pictures in the shared texture dir). placements.json: each linked building (a collection instance named after
it) -> its exported .gltf and its transform in Godot's axes (Y up), which EastSide / OldNeighborhood apply.
Nothing is saved back into the .blend.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.buildings import lod   # noqa: E402

OUT, TEX, PLACEMENTS, HOUSES_RES = sys.argv[sys.argv.index("--") + 1:][:4]
SKIP = ("Lot Outlines", "Context (game, not for export)")
LEAVE_OUT = ("tree-", "bush-", "rock-")
scene = bpy.context.scene
vl = bpy.context.view_layer
# Blender (Z up) -> Godot (Y up): x -> x, z -> y, y -> -z
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

houses = []
for o in scene.objects:
    if o.instance_type == "COLLECTION" and o.instance_collection is not None:
        g = C @ o.matrix_world @ C.inverted()
        cols = [[g[r][c] for r in range(3)] for c in range(3)]          # basis columns x, y, z
        houses.append({"name": o.name, "file": "%s/%s.gltf" % (HOUSES_RES.rstrip("/"), o.name),
                       "basis": [round(v, 6) for col in cols for v in col],
                       "origin": [round(g[r][3], 4) for r in range(3)]})
houses.sort(key=lambda h: h["name"])

# + collections switched off for render (the procedural road-follow set: the baked road-raster is the one shown)
skipped = {c.name for c in bpy.data.collections if c.name.endswith(SKIP) or (c.hide_render and not c.library)}
for name in skipped:
    def find(lc):
        if lc.collection.name == name:
            return lc
        for ch in lc.children:
            got = find(ch)
            if got:
                return got
    lc = find(vl.layer_collection)
    if lc:
        lc.exclude = True

built = 0
for ob in list(scene.objects):
    if ob.parent is None and ob.type == "EMPTY" and ob.children and "lod_cards" in ob and not any(
            o.get("lod", 0) > 0 for o in ob.children_recursive):
        lod.build(ob)
        built += 1

for mat in bpy.data.materials:            # glTF has no bump (see export_house.py)
    if mat.library or not mat.use_nodes or mat.node_tree is None:
        continue
    links = mat.node_tree.links
    for ln in list(links):
        if ln.from_node.bl_idname != "ShaderNodeBump" or ln.to_socket.name != "Normal":
            continue
        src = ln.from_node.inputs["Normal"].links
        to = ln.to_socket
        links.remove(ln)
        if src:
            links.new(src[0].from_socket, to)


def wanted(o):
    if o.instance_type == "COLLECTION" or o.library or o.name.startswith(LEAVE_OUT):
        return False
    if o.type == "EMPTY" and not o.children:        # leftover roots of removed fences: nothing to export
        return False
    return not any(c.name in skipped for c in o.users_collection)


bpy.ops.object.select_all(action="DESELECT")
top = next(c for c in bpy.data.collections if c.name in ("East Side", "Old Neighborhood"))
cands = {o for c in [top] + list(top.children_recursive) if c.name not in skipped for o in c.objects
         if wanted(o)}
for o in list(cands):                     # + what lod.build made (its LOD meshes land in a collection of their own)
    cands.update(ch for ch in o.children_recursive if wanted(ch))
objs = set()
for o in cands:
    o.hide_viewport = False
    try:
        o.hide_set(False)
        o.select_set(True)
    except RuntimeError:                  # a LOD collection lod.build left unlinked: link it
        if any(c.name in skipped for c in o.users_collection):
            continue
        scene.collection.objects.link(o)
        o.hide_set(False)
        o.select_set(True)
    objs.add(o)
sys.path.insert(0, HERE)
import export_uv_math   # noqa: E402
baked = export_uv_math.bake(list(objs))         # UVs from math nodes (the roads' markings) -> real UV layers
os.makedirs(os.path.dirname(OUT), exist_ok=True)
kw = dict(filepath=OUT, use_selection=True, export_yup=True, export_format="GLTF_SEPARATE", export_texture_dir=TEX,
          export_apply=True, export_extras=False)
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
json.dump({"houses": houses}, open(PLACEMENTS, "w"), indent=1)
print("EXPORTED %s: %d objects, fence LODs built %d; %d buildings in %s; UV math baked %s"
      % (os.path.basename(OUT), len(objs), built, len(houses), os.path.basename(PLACEMENTS), baked))
