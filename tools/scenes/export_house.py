"""Exports ONE valley building file (split_valley.py's houses / villas / shops / cottages) to the game.

    blender -b --factory-startup "<house>.blend" --python export_house.py -- <out .gltf> <texture dir> <bake dir>

The building is at the origin in its file; the game places it (placements.json from export_env.py). What the old
whole-quarter exports did per building, here for one: the walls' inside lining split off (<walls>_Inside), every
LOD0 part merged into <root>_Exterior / _Inside / _Glass with the front door kept apart (the game's door rule),
cottages' veranda decks set back from the posts, LOD2 / LOD3 baked to one material each (lod_bake), Bump nodes
skipped (glTF has none), the cottages' paint in the active colour layer. The yard props in the file (a cottage's
"<name> Yard") go along as their own top nodes. Written as glTF SEPARATE: <out>.gltf + .bin, the pictures in the
shared <texture dir> (relative to the .gltf), so every house uses the same texture files (one copy in graphics
memory). Nothing is saved back into the .blend.
"""
import os
import sys
import time

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.buildings import lod_bake   # noqa: E402

OUT, TEX, BAKE_DIR = sys.argv[sys.argv.index("--") + 1:][:3]
t0 = time.time()
scene = bpy.context.scene
# the building's root is named after its file (houses 12-17 were split from copies of 1-6: their scenes kept the old
# names), else after the scene
root = bpy.data.objects.get(os.path.splitext(os.path.basename(bpy.data.filepath))[0]) or bpy.data.objects[scene.name]
props = [o for o in scene.objects if o.parent is None and o is not root]
COTTAGE = root.name.startswith("cottage-")
FRONT_DOOR = ("_GF_Doors", "_GF_FrontDoor", "_EntranceDoor")
INTERIOR = ("_Inside", "Stair", "_Floor", "InnerDoors", "CasingsInside", "TopCeiling")
OUTSIDE_FLOORS = ("Terrace", "Loggia", "Courtyard", "Gallery", "Balcony", "Porch", "Veranda", "Carport")
INSIDE = {"C_interior_plaster", "C_bath_tile_wall", "C_villa_plaster", "C_villa_tile_wall", "C_cottage_lining",
          "C_cottage_lining_v"}


def show(o):
    o.hide_viewport = False
    try:
        o.hide_set(False)
    except RuntimeError:                 # not in the view layer (an excluded collection): link it to the scene
        scene.collection.objects.link(o)
        o.hide_set(False)


for o in [root] + list(root.children_recursive) + props:
    show(o)

if COTTAGE:   # built before cottage.JOIST_SET_BACK: deck edge + rim joists flush with the porch posts (flicker)
    from cs_environment_elements.buildings.cottage_fix import set_back_veranda   # noqa: E402
    set_back_veranda(root)

# ---------------------------------------------------------------- walls: facade + inside lining
for o in list(root.children):
    if o.type != "MESH" or o.get("lod", 0) or not o.name.endswith("_Walls"):
        continue
    inside = {i for i, m in enumerate(o.data.materials) if m and m.name.split(".")[0] in INSIDE}
    if not inside or len(inside) == len(o.data.materials):
        continue
    cp = o.copy()
    cp.data = o.data.copy()
    cp.name = o.name + "_Inside"
    for c in o.users_collection:
        c.objects.link(cp)
    for ob, drop_inside in ((o, True), (cp, False)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in inside) == drop_inside], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()


# ---------------------------------------------------------------- LOD0 merged
def group_of(sfx):
    if COTTAGE:      # as export_old_neighborhood.py did: every floor inside
        return "Inside" if any(k in sfx for k in INTERIOR) else "Glass" if sfx.endswith("Glass") else "Exterior"
    if any(k in sfx for k in INTERIOR) and not any(k in sfx for k in OUTSIDE_FLOORS):
        return "Inside"
    return "Glass" if sfx.endswith("Glass") else "Exterior"


groups = {"Exterior": [], "Inside": [], "Glass": []}
for o in root.children:
    if o.type != "MESH" or o.get("lod", 0):
        continue
    sfx = o.name[len(root.name):]
    if any(sfx == k or sfx.endswith(k) for k in FRONT_DOOR):
        continue
    groups[group_of(sfx)].append(o)
parts = 0
if len(groups["Exterior"]) >= 2:
    for g, obs in groups.items():
        if not obs:
            continue
        parts += len(obs)
        a = obs[0]
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=a, object=a, selected_objects=obs,
                                           selected_editable_objects=obs):
                bpy.ops.object.join()
        a.name = a.data.name = "%s_%s" % (root.name, g)
        ca = a.data.color_attributes
        names = [c.name for c in ca]
        if "Paint" in names:              # the exporter writes the active colour layer: the paint
            ca.active_color = ca["Paint"]
            ca.render_color_index = names.index("Paint")

# ---------------------------------------------------------------- far LODs baked to one material
os.makedirs(BAKE_DIR, exist_ok=True)
baked = lod_bake.bake_far(root, BAKE_DIR)

# ---------------------------------------------------------------- glTF has no bump
for mat in bpy.data.materials:
    if not mat.use_nodes or mat.node_tree is None:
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

# ---------------------------------------------------------------- export
bpy.ops.object.select_all(action="DESELECT")
objs = [root] + list(root.children_recursive) + props
for o in objs:
    show(o)
    o.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
kw = dict(filepath=OUT, use_selection=True, export_yup=True, export_format="GLTF_SEPARATE",
          export_texture_dir=TEX, export_apply=True, export_extras=False)
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
print("EXPORTED %s: %d objects, %d LOD0 parts merged, %d far LODs baked, %.0f s"
      % (os.path.basename(OUT), len(objs), parts, baked, time.time() - t0))
