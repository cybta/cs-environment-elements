"""Splits a valley quarter's one big .blend into one .blend per building + a road / environment file
(user, 2026-11-28: "I want to go and fix the houses one by one").

    blender -b --factory-startup out/east.blend --python split_valley.py -- east
    blender -b --factory-startup out/old_neighborhood.blend --python split_valley.py -- west

Writes under VALLEY (the user's ref/3D Models/houses/valey):
  East Side/houses/east-house-N.blend, East Side/shops/east-shops-*.blend, East Side/Villas/villa-*.blend,
  East Side/East Side Road and env.blend;
  West Side (old neighborhood)/houses/cottage-*.blend (+ the yard props standing in its lot),
  West Side (old neighborhood)/West Side Road and env.blend.
Each building file: the building at the ORIGIN (its root empty at 0, 0, 0, unrotated) in a collection named after it
(its storey / LOD sub-collections kept), in a scene of the same name; image paths made absolute. The road file is the
old file without the buildings (and the moved yard props): fences per lot, asphalt / sidewalks / ground, street
props, trees, rocks, lot outlines, context. Each building is LINKED back into it from its file as a collection
instance named after the building, at its old place (the instance's transform is the placement: move the house
there, fix the house in its own file). Names with a ".001" lose the dot ("villa-gable-2.001" -> "villa-gable-2-001",
children "<root>_<part>") as the game export always did. The source .blend is never saved.
"""
import os
import sys

import bpy
from mathutils import Matrix

VALLEY = os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey")
side = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else ""
if side == "east":
    BASE = os.path.join(VALLEY, "East Side")
    ROAD = os.path.join(BASE, "East Side Road and env.blend")
    GROUPS = [  # (folder, instance collection in the road file, roots)
        ("houses", "ES Houses", [o for c in bpy.data.collections["ES Houses"].children for o in c.objects
                                 if o.parent is None]),
        ("shops", "ES Shops", [o for c in bpy.data.collections["ES Shops"].children for o in c.objects
                               if o.parent is None]),
        ("Villas", "ES Villas", [o for c in bpy.context.scene.collection.children if c.name.startswith("villa-")
                                 for o in c.objects if o.parent is None]),
    ]
    PARENT = "East Side"
    YARDS, OUTLINES = None, None
elif side == "west":
    BASE = os.path.join(VALLEY, "West Side (old neighborhood)")
    ROAD = os.path.join(BASE, "West Side Road and env.blend")
    GROUPS = [("houses", "ON Cottages", [o for c in bpy.data.collections["ON Cottages"].children for o in c.objects
                                         if o.parent is None])]
    PARENT = "Old Neighborhood"
    YARDS, OUTLINES = "ON Yards", "ON Lot Outlines"
else:
    raise SystemExit("usage: ... --python split_valley.py -- east|west")


def undot(root):
    """'villa-gable-2.001' -> 'villa-gable-2-001', its children '<new>_<part>' (what export_east.py did)."""
    base = root.name.split(".")[0]
    new = root.name.replace(".", "-")
    for o in root.children_recursive:
        stem = o.name.split(".")[0]
        sfx = stem[len(base) + 1:] if stem.startswith(base + "_") else stem
        o.name = "%s_%s" % (new, sfx)
    root.name = new


def inside(p, poly):
    x, y, hit = p[0], p[1], False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def lot_polys():
    out = []
    for o in bpy.data.collections[OUTLINES].objects:
        if o.type == "MESH":
            out.append([(o.matrix_world @ v.co).xy[:] for v in o.data.vertices])  # ring order = vertex order
    return out


def yard_props(root, polys):
    """Yard props standing in the lot the building stands in."""
    c = root.matrix_world.translation.xy
    lot = next((p for p in polys if inside(c, p)), None)
    if lot is None:
        return []
    return [o for o in bpy.data.collections[YARDS].objects
            if o.parent is None and inside(o.matrix_world.translation.xy, lot)]


def write_building(root, folder, props):
    name = root.name
    path = os.path.join(BASE, folder, name + ".blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    place = root.matrix_world.copy()
    inv = place.inverted()
    objs = [root] + list(root.children_recursive)
    top = bpy.data.collections.new(name)
    made = {}
    for o in objs:                                   # storey / LOD sub-collections kept, the rest in the top one
        for c in o.users_collection:
            n = c.name.replace("~src", "").split(".")[0]
            key = "LODs" if n.endswith("LODs") else n.rsplit("_", 1)[-1] if n.endswith(("_GF", "_F1", "_F2")) \
                else None
            target = top
            if key:
                target = made.get(key)
                if target is None:
                    target = made[key] = bpy.data.collections.new(
                        "%s LODs" % name if key == "LODs" else "%s_%s" % (name, key))
                    top.children.link(target)
            if o.name not in target.objects:
                target.objects.link(o)
    yard = None
    if props:
        yard = bpy.data.collections.new("%s Yard" % name)
        top.children.link(yard)
        for o in props:
            yard.objects.link(o)
    scene = bpy.data.scenes.new(name)
    scene.collection.children.link(top)
    old = {o: o.matrix_world.copy() for o in [root] + props}
    root.matrix_world = Matrix.Identity(4)           # children follow their parent
    for o in props:
        o.matrix_world = inv @ old[o]
    bpy.context.view_layer.update()
    bpy.data.libraries.write(path, {scene}, path_remap="ABSOLUTE", fake_user=False, compress=True)
    for o, m in old.items():                         # back where it was (the road file still needs the placement)
        o.matrix_world = m
    bpy.data.scenes.remove(scene)
    for c in [top] + list(made.values()) + ([yard] if yard else []):
        bpy.data.collections.remove(c)
    print("wrote %-28s %3d objects%s" % (name, len(objs), (", %d yard props" % len(props)) if props else ""))
    return path, place


polys = lot_polys() if OUTLINES else []
for _, _, roots in GROUPS:          # the source's own collections out of the way: the new ones get the clean names
    for root in roots:
        for o in [root] + list(root.children_recursive):
            for c in o.users_collection:
                if not c.name.endswith("~src") and c.name not in ("ES Houses", "ES Shops", "ON Cottages", PARENT):
                    c.name = c.name + "~src"
placed = []        # (name, file, placement, road collection)
moved = set()
for folder, road_coll, roots in GROUPS:
    for root in roots:
        undot(root)
        props = [p for p in yard_props(root, polys) if p not in moved] if YARDS else []
        moved.update(props)
        path, place = write_building(root, folder, props)
        placed.append((root.name, path, place, road_coll, [root] + list(root.children_recursive) + props))

# ---------------------------------------------------------------- the road / environment file
old_colls = set()
for name, path, place, road_coll, objs in placed:
    for o in objs:
        old_colls.update(o.users_collection)
        bpy.data.objects.remove(o, do_unlink=True)
for c in sorted(old_colls, key=lambda c: -len(c.children_recursive)):
    if c.name in bpy.data.collections and not c.all_objects and c.name not in (YARDS or "",):
        bpy.data.collections.remove(c)
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)

parent = bpy.data.collections.get(PARENT) or bpy.context.scene.collection
holders = {}
for name, path, place, road_coll, _ in placed:
    holder = holders.get(road_coll)
    if holder is None:
        holder = holders[road_coll] = bpy.data.collections.get(road_coll) or bpy.data.collections.new(road_coll)
        if holder.name not in parent.children:
            parent.children.link(holder)
    with bpy.data.libraries.load(path, link=True, relative=True) as (src, dst):
        dst.collections = [name]
    coll = dst.collections[0]
    inst = bpy.data.objects.new(name, None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = coll
    inst.matrix_world = place
    inst["house_file"] = os.path.relpath(path, BASE).replace("\\", "/")
    holder.objects.link(inst)
print("linked back:", len(placed))
os.makedirs(BASE, exist_ok=True)
bpy.ops.file.make_paths_absolute()   # the old paths were relative to the add-on's out/: point at the textures directly
for lib in bpy.data.libraries:       # the house files: relative to the road file, so the folder can move as a whole
    lib.filepath = bpy.path.abspath(lib.filepath)
bpy.ops.wm.save_as_mainfile(filepath=ROAD, relative_remap=False)
for lib in bpy.data.libraries:
    lib.filepath = bpy.path.relpath(bpy.path.abspath(lib.filepath))
bpy.ops.wm.save_mainfile()
print("ROAD FILE", ROAD)
