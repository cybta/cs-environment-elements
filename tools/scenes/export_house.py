"""Exports ONE valley building file (split_valley.py's houses / villas / shops / cottages) to the game.

    blender -b --factory-startup "<house>.blend" --python export_house.py -- <out .gltf> <texture dir> <bake dir>

The building is at the origin in its file; the game places it (placements.json from export_env.py). What the old
whole-quarter exports did per building, here for one: the walls' inside lining split off (<walls>_Inside), every
LOD0 part merged into <root>_Exterior / _Inside / _Glass with the front door kept apart (the game's door rule; a
cottage also keeps <root>_Stair and one <root>_<floor>_InnerDoors_N per inner door apart: Godot's ValleyHouse),
cottages' veranda decks set back from the posts, LOD2 / LOD3 baked to one material each (lod_bake), Bump nodes
skipped (glTF has none), the cottages' paint in the active colour layer. The yard props in the file (the collection
"<name> Yard") go along as their own top nodes, with the LODs of those that have any, without path curves, trees, bushes and rocks. Written as glTF SEPARATE: <out>.gltf + .bin, the pictures in the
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
from cs_environment_elements.buildings import lod, lod_bake   # noqa: E402

sys.path.insert(0, HERE)
import yard_auto_lods   # noqa: E402

OUT, TEX, BAKE_DIR = sys.argv[sys.argv.index("--") + 1:][:3]
t0 = time.time()
scene = bpy.context.scene
# the building's root is named after its file (houses 12-17 were split from copies of 1-6: their scenes kept the old
# names), else after the scene
root = bpy.data.objects.get(os.path.splitext(os.path.basename(bpy.data.filepath))[0]) or bpy.data.objects[scene.name]
LEAVE_OUT = ("tree-", "bush-", "rock-")     # the user stands these in Godot (as export_env.py)
# Work aids that never ship: the West Side cottages' "<name> Fence Guide" ribbons (west/fence_guide.py, 2026-12-06)
GUIDES = {o for c in bpy.data.collections if c.name.endswith(" Fence Guide") for o in c.all_objects}


def is_prop(o):
    return (o.parent is None and o is not root and o.type != "CURVE" and not o.name.startswith(LEAVE_OUT)
            and o not in GUIDES)


props = [o for o in scene.objects if is_prop(o)]
# Yard props (user, 2026-12-01): those with far versions of their own (lod_from stand-ins: hedges, lamps, planters, paths,
# the fire pit...) get their LOD1-3 built here, in memory, and the game's YARD_LODS / FLOWER_LODS switch them. The stand-ins
# themselves (lod -1) stay out. A level that saves less than a tenth on the one before is left out again.


def yard_lods():
    built, before, after = 0, 0, 0
    for p in props:
        stand_ins = [c for c in p.children_recursive if c.type == "MESH" and (c.get("lod_from") or "lod_to" in c)]
        if not stand_ins or p.name.startswith("flowers-bed-") and any(c.name.endswith("_LOD1") for c in p.children):
            continue
        for o in [p] + list(p.children_recursive):     # a hidden object's matrix isn't worked out
            o.hide_viewport = False
            try:
                o.hide_set(False)
            except RuntimeError:
                scene.collection.objects.link(o)
                o.hide_set(False)
        bpy.context.view_layer.update()
        lod.build(p)
        last = p["lod0_tris"]
        for lv in (1, 2, 3):
            ob = bpy.data.objects.get("%s_LOD%d" % (p.name, lv))
            n = lod.tris(ob.data)
            if n > .9 * last or not n:
                bpy.data.objects.remove(ob, do_unlink=True)
            else:
                last = n
        built, before, after = built + 1, before + p["lod0_tris"], after + last
    print("YARD LODS %d props: %d -> %d triangles at their last level" % (built, before, after))


yard_lods()
for o in props + [c for p in props for c in p.children_recursive]:
    if o.get("lod", 0) >= 0:
        o.hide_viewport = False
print("YARD AUTO LODS %d props: %d -> %d triangles at their last level" % yard_auto_lods.build(
    [p for p in props if not p.name.startswith("flowers-bed-")]))
props = [o for o in scene.objects if is_prop(o)]


def tree_placements():
    """The yard's trees (CS_TREES=1) as <out>.trees.json next to the .gltf (user, 2026-12-03: one shared set of trees): per
    tree its name, the shared variant (tree_library.pick: same species, nearest height) and its transform in the building's
    space, Godot axes, scaled to the tree's height and turned at random. The game instances
    data/models/valley/trees/tree-lib-<variant>.gltf there (OldNeighborhood._place_trees). No tree meshes in the .gltf."""
    import json
    import math
    from mathutils import Matrix
    import tree_library
    path = os.path.splitext(OUT)[0] + ".trees.json"
    if os.environ.get("CS_TREES") != "1":
        if os.path.exists(path):
            os.remove(path)                   # this exporter's own older output
        return
    lib = tree_library.load()
    C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))    # Blender (Z up) -> Godot (Y up)
    trees = []
    for t in sorted([o for o in scene.objects if o.parent is None and o.name.startswith("tree-") and o.type == "MESH"
                     and o.get("treegen")], key=lambda o: o.name):
        if t.get("tree_lib") in lib:          # already a copy of a shared variant in Blender (east_trees_shared.py)
            variant, m = t["tree_lib"], t.matrix_world
        else:
            height = t.dimensions.z
            variant, scale, yaw = tree_library.pick(lib, t.treegen.species, height, "%s/%s" % (root.name, t.name))
            m = t.matrix_world @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)
        g = C @ m @ C.inverted()
        trees.append({"name": t.name, "variant": variant,
                      "basis": [round(g[r][c], 6) for c in range(3) for r in range(3)],
                      "origin": [round(g[r][3], 4) for r in range(3)]})
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"library": tree_library.RES_DIR, "trees": trees}, f, indent=1)
    used = sorted({t["variant"] for t in trees})
    print("TREES %d placed from %d shared variants: %s" % (len(trees), len(used), ", ".join(used)))


tree_placements()

no_lods = {c for p in props for c in p.children_recursive if c.get("lod", 0) < 0}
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


for o in [root] + list(root.children_recursive) + props + [c for p in props for c in p.children_recursive]:
    if o not in no_lods:
        show(o)

if COTTAGE:   # built before cottage.JOIST_SET_BACK: deck edge + rim joists flush with the porch posts (flicker)
    from cs_environment_elements.buildings.cottage_fix import set_back_veranda, upright_inner_doors   # noqa: E402
    set_back_veranda(root)
    upright_inner_doors(root)   # built before 2026-12-09: the "_v" material's turn is lost in Godot (boards across)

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


# ---------------------------------------------------------------- the top ceiling's edge stays outside
# The ceiling slab (<root>_TopCeiling, 20 cm) is also the strip of wall between the top floor's walls and the gable / roof. It is
# an interior part, so the game hid it with the rest of the inside and the walls had a slit all round their top, open to the sky
# and to the inside (user, 2026-12-01, east-house-8). Its four edge faces go to their own part, which is an exterior one.
for o in list(root.children):
    if o.type != "MESH" or o.get("lod", 0) or not o.name.endswith("_TopCeiling"):
        continue
    cp = o.copy()
    cp.data = o.data.copy()
    cp.name = cp.data.name = o.name[:-len("TopCeiling")] + "CeilingEdge"
    for c in o.users_collection:
        c.objects.link(cp)
    for ob, edges in ((o, False), (cp, True)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for f in bm.faces:
            f.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (abs(f.normal.z) < 0.7) != edges], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()

# ---------------------------------------------------------------- a cottage's inner doors: one object per door
# The game hangs each door on its hinge (Godot ValleyHouse, user 2026-12-08: "all of the doors of the house openable"), so
# <root>_<floor>_InnerDoors becomes <root>_<floor>_InnerDoors_1, _2...: its loose parts grouped by touching boxes (a leaf
# and its handle are one door). Still interior parts by name ("InnerDoors"), kept out of the merge below.
def split_doors(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    seen, isles = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isle = [f], []
        seen.add(f.index)
        while stack:
            x = stack.pop()
            isle.append(x.index)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen:
                        seen.add(y.index)
                        stack.append(y)
        vs = [v.co for i in isle for v in bm.faces[i].verts]
        isles.append([isle, [min(v[k] for v in vs) for k in range(3)], [max(v[k] for v in vs) for k in range(3)]])
    bm.free()
    doors = []                       # [faces, lo, hi], merged while any two boxes touch (2 cm)
    for isle in isles:
        doors.append(isle)
        merged = True
        while merged:
            merged = False
            a = doors[-1]
            for b in doors[:-1]:
                if all(a[1][k] <= b[2][k] + 0.02 and b[1][k] <= a[2][k] + 0.02 for k in range(3)):
                    doors.remove(b)
                    a[0] += b[0]
                    a[1] = [min(a[1][k], b[1][k]) for k in range(3)]
                    a[2] = [max(a[2][k], b[2][k]) for k in range(3)]
                    merged = True
                    break
    if len(doors) < 2:
        o.name = o.data.name = o.name + "_1"
        return
    doors.sort(key=lambda d: (round(d[1][0], 1), round(d[1][1], 1)))
    for n, (faces, _lo, _hi) in enumerate(doors, 1):
        cp = o.copy()
        cp.data = o.data.copy()
        cp.name = cp.data.name = "%s_%d" % (o.name, n)
        for c in o.users_collection:
            c.objects.link(cp)
        keep = set(faces)
        bm = bmesh.new()
        bm.from_mesh(cp.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        bm.to_mesh(cp.data)
        bm.free()
    bpy.data.objects.remove(o)


if COTTAGE:
    for o in list(root.children):
        if o.type == "MESH" and not o.get("lod", 0) and o.name.endswith("InnerDoors") and o.data.polygons:
            split_doors(o)

# a shopping row opened for play (shop_play.PLAY: east-shops-1-3, Sam's cafe + Jennifer's office): its street door
# leaves -> <root>_GF_FrontDoor_N, its wooden doors -> <root>_<floor>_InnerDoors_N (Godot's ValleyHouse swings them)
import shop_play   # noqa: E402
PLAY_SHOP = shop_play.prepare(root, split_doors)


# ---------------------------------------------------------------- LOD0 merged
def group_of(sfx):
    if COTTAGE:      # as export_old_neighborhood.py did: every floor inside
        if sfx.startswith("_Stair"):   # treads, stringers, newels, rails, balusters: <root>_Stair (the game's stair ramp)
            return "Stair"
        return "Inside" if any(k in sfx for k in INTERIOR) else "Glass" if sfx.endswith("Glass") else "Exterior"
    if sfx.startswith("_GF_") and sfx.endswith("_Floor"):
        return "Exterior"    # the ground-floor slabs always drawn (2026-12-03): hidden, every gap under a door / pane showed the dirt below
    if any(k in sfx for k in INTERIOR) and not any(k in sfx for k in OUTSIDE_FLOORS):
        return "Inside"
    return "Glass" if sfx.endswith("Glass") else "Exterior"


groups = {"Exterior": [], "Inside": [], "Glass": [], "Stair": []}
for o in root.children:
    if o.type != "MESH" or o.get("lod", 0):
        continue
    sfx = o.name[len(root.name):]
    if any(sfx == k or sfx.endswith(k) for k in FRONT_DOOR) or ((COTTAGE or PLAY_SHOP) and "InnerDoors_" in sfx)             or (PLAY_SHOP and "_FrontDoor_" in sfx):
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
objs += [c for p in props for c in p.children_recursive if c not in no_lods]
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
