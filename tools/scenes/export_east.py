"""Export the valley's east side to the game: data/models/valley/east_side.glb (game world coordinates).

    blender -b --factory-startup out/east.blend --python export_east.py [-- <glb>]

What goes in: the "East Side" collection (houses, shops, fences, asphalt, sidewalks, driveways, walks, the fountain
placeholder) and the USER'S villas (root collections "villa-*", placed by hand 2026-11-26); not the lot outlines or
the context (terrain preview, water). Like export_old_neighborhood.py: fences get LOD1-3 (from their cards); every
building's LOD0 parts are merged into <root>_Exterior / _Inside / _Glass (draw calls), its front door kept apart
(the game's door rule); the inside lining of the walls split off into _Inside; LOD2 / LOD3 baked to one material
each (lod_bake, pictures in out/bake_east); Bump nodes skipped (glTF writes them as normal maps). Names with a
".001" (the second gable villa) are made unique without the dot, so the game still finds "_LOD1" etc.
Nothing is saved back into the .blend. In Godot, EastSide (scripts/world/east_side.gd) loads the glb.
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
from cs_environment_elements.buildings import lod, lod_bake   # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = args[0] if args else r"C:/cybta/carpentry simulator/data/models/valley/east_side.glb"
BAKE_DIR = os.path.join(HERE, "out", "bake_east")
SKIP = {"ES Lot Outlines", "Context (game, not for export)"}
BUILDING = ("east-house-", "east-shops-", "villa-")
FRONT_DOOR = ("_GF_Doors", "_GF_FrontDoor", "_EntranceDoor")   # kept apart: the game's door rule
# the walls' inside lining (split off into <walls>_Inside)
INSIDE = {"C_interior_plaster", "C_bath_tile_wall", "C_villa_plaster", "C_villa_tile_wall", "C_cottage_lining",
          "C_cottage_lining_v"}
# LOD0 parts only drawn at the front door (old_neighborhood.gd INTERIOR); floors that are outside are not
INTERIOR = ("_Inside", "Stair", "_Floor", "InnerDoors", "CasingsInside", "TopCeiling")
OUTSIDE_FLOORS = ("Terrace", "Loggia", "Courtyard", "Gallery", "Balcony", "Porch", "Veranda", "Carport")

t0 = time.time()
vl = bpy.context.view_layer
scene_root = bpy.context.scene.collection
tops = [bpy.data.collections["East Side"]] + [c for c in scene_root.children if c.name.startswith("villa-")]
colls = [c for t in tops for c in [t] + list(t.children_recursive) if c.name not in SKIP]


def layer_coll(lc, name):
    if lc.collection.name == name:
        return lc
    for ch in lc.children:
        got = layer_coll(ch, name)
        if got:
            return got


for c in bpy.data.collections:
    lc = layer_coll(vl.layer_collection, c.name)
    if lc:
        lc.exclude = c.name in SKIP
    c.hide_viewport = False


def roots():
    seen = {}
    for c in colls:
        for o in c.objects:
            if o.parent is None:
                seen[o.name] = o
    return list(seen.values())


def is_building(o):
    return o.type == "EMPTY" and o.name.startswith(BUILDING) and not o.name.endswith("-fence")


# ---------------------------------------------------------------- unique names without dots
renamed = 0
for r in [r for r in roots() if r.type == "EMPTY"]:
    base = r.name.split(".")[0]
    new = r.name.replace(".", "-")
    for o in r.children_recursive:
        stem = o.name.split(".")[0]
        sfx = stem[len(base) + 1:] if stem.startswith(base + "_") else stem
        want = "%s_%s" % (new, sfx)
        if o.name != want:
            o.name = want
            renamed += 1
    if r.name != new:
        r.name = new
        renamed += 1
print("renamed (dots out):", renamed)

# ---------------------------------------------------------------- fence LODs
built = 0
for ob in roots():
    if ob.type == "EMPTY" and "lod_cards" in ob and not any(o.get("lod", 0) > 0 for o in ob.children_recursive):
        lod.build(ob)
        built += 1
print("fence LODs built:", built)

buildings = [r for r in roots() if is_building(r)]

# ---------------------------------------------------------------- walls: facade + inside lining
split = 0
for root in buildings:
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
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in inside) == drop_inside],
                             context="FACES")
            bm.to_mesh(ob.data)
            bm.free()
        split += 1
print("walls split into facade + inside:", split)


# ---------------------------------------------------------------- LOD0 merged per building
def group_of(sfx):
    if any(k in sfx for k in INTERIOR) and not any(k in sfx for k in OUTSIDE_FLOORS):
        return "Inside"
    return "Glass" if sfx.endswith("Glass") else "Exterior"


merged, before = 0, 0
for root in buildings:
    groups = {"Exterior": [], "Inside": [], "Glass": []}
    for o in root.children:
        if o.type != "MESH" or o.get("lod", 0):
            continue
        sfx = o.name[len(root.name):]
        if any(sfx == k or sfx.endswith(k) for k in FRONT_DOOR):
            continue
        groups[group_of(sfx)].append(o)
    if len(groups["Exterior"]) < 2:
        continue
    for g, obs in groups.items():
        if not obs:
            continue
        before += len(obs)
        for o in obs:
            o.hide_viewport = False
            o.hide_set(False)
        a = obs[0]
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=a, object=a, selected_objects=obs,
                                           selected_editable_objects=obs):
                bpy.ops.object.join()
        a.name = a.data.name = "%s_%s" % (root.name, g)
    merged += 1
print("buildings merged to Exterior / Inside / Glass (+ front door):", merged, "from", before, "parts")

# ---------------------------------------------------------------- far LODs baked to one material
t1 = time.time()
baked = sum(lod_bake.bake_far(r, BAKE_DIR) for r in buildings)
print("far LODs baked:", baked, "in %.0f s" % (time.time() - t1))

# ---------------------------------------------------------------- glTF has no bump
unbumped = 0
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
        unbumped += 1
print("bump nodes skipped:", unbumped)

# ---------------------------------------------------------------- select + export
bpy.ops.object.select_all(action="DESELECT")
objs = {o.name: o for c in colls for o in c.objects}
for r in roots():                       # + what lod.build made (its LOD meshes land in a collection of their own)
    for o in r.children_recursive:
        objs[o.name] = o
tris, n = {}, 0
for o in objs.values():
    o.hide_viewport = False
    try:
        o.hide_set(False)
        o.select_set(True)
    except RuntimeError:                # not in the view layer (a LOD collection lod.build left unlinked): link it
        scene_root.objects.link(o)
        o.hide_set(False)
        o.select_set(True)
    n += 1
    if o.type == "MESH":
        lv = o.get("lod", 0)
        tris[lv] = tris.get(lv, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print("objects:", n, " tris by LOD level:", dict(sorted(tris.items())))
bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_yup=True, export_format="GLB",
                          export_apply=True, export_extras=False)
print("EXPORTED", GLB, "%.1f MB in %.0f s" % (os.path.getsize(GLB) / 1e6, time.time() - t0))
