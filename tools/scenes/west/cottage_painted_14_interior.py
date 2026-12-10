"""cottage-painted-14 (Mrs. Harper's cottage, lot C18): furnished like the player's cottage-timber-4 (user, 2026-12-10:
"furnish C18 house same as the player house but replace the broken beds with normal ones").

painted-14 is timber-4 mirrored left-right (x -> -x: its stair, kitchen, bedroom and partition are timber-4's mirror
image), 10 cm narrower (inner wall faces x +-3.135, timber-4 +-3.185) and 10 cm longer (y +-3.085, timber-4 +-3.035),
with its ridge 0.174 m lower (7.056). Its living room's side window is at the back (y 1.67..2.67), timber-4's at the
front, so the dining corner stands by a plain wall; every other window matches the mirror.

So timber-4's "Furniture" collection (its 51 objects: the kitchen, the dirty fridge / stove / sink, the sofa, the
dining corner, both bedrooms, the attic, rugs and lamps) is appended and each top-level piece is put at:
    x' = -(x - sign(x) * 0.05) where |x| > 1.0 (along the side walls: 5 cm in, the narrower house), else -x
    y' =   y + sign(y) * 0.05  where |y| > 1.0 (along the front / back walls: 5 cm out, the longer house)
    rot_z' = -rot_z (every piece's front is its local -Y, so mirroring the facing is a negated angle)
    the attic's two pendant lamps hang from this house's ridge (7.056).
The two broken bed frames become made-up beds (room_pieces.bed: mattress, sheet, quilt, pillows), same footprint,
origin and head heights (1.02 GF, 0.84 under the attic's gable window).
Everything is tagged RUN; a rerun removes it first. Run it on the .blend in the background:

    blender -b "<houses>/cottage-painted-14.blend" --python cottage_painted_14_interior.py
(saves the file; back it up first: houses/backups/cottage-painted-14_before_interior_<date>.blend)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_OLD = os.path.normpath(os.path.join(HERE, "..", "..", "furniture", "old"))
_PKG = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for p in (_OLD, _PKG):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy                                    # noqa: E402
from mathutils import Vector                   # noqa: E402
from mathutils.bvhtree import BVHTree          # noqa: E402

RUN = "cp14-interior-2026-12-10"
TAG = "cs_interior"
COLL = "Furniture"
SRC = "cottage-timber-4.blend"
GF, F1 = 0.75, 3.45
RIDGE = 7.056
SHIFT = 0.05
NEAR = 1.0
SHELL = ("_Walls", "_Roof", "_CasingsInside", "_Stair", "_WindowFrames", "_InnerDoors", "_GF_Doors")


def _clear():
    meshes = set()
    for o in [o for o in bpy.data.objects if o.get(TAG) == RUN]:
        if o.type == "MESH":
            meshes.add(o.data)
        bpy.data.objects.remove(o, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    c = bpy.data.collections.get(COLL)
    if c is not None and not c.objects:
        bpy.data.collections.remove(c)


def _append():
    """timber-4's Furniture collection, appended (meshes, materials, pictures) and linked to the scene."""
    path = os.path.join(os.path.dirname(bpy.data.filepath), SRC)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [COLL]
    coll = dst.collections[0]
    coll.name = COLL
    bpy.context.scene.collection.children.link(coll)
    for o in coll.all_objects:
        o[TAG] = RUN
    return coll


def _map(v):
    x, y = v
    x2 = -(x - math.copysign(SHIFT, x)) if abs(x) > NEAR else -x
    y2 = y + math.copysign(SHIFT, y) if abs(y) > NEAR else y
    return x2, y2


def _bed(src, head, seed):
    """A made-up bed where the broken frame `src` stood (same origin and turn)."""
    import room_kit as kit
    import room_pieces as ip
    me = ip.bed(head=head, seed=seed)
    ob = kit.obj(me, src.name.replace("-broken", ""), bpy.data.collections[COLL], tuple(src.location),
                 src.rotation_euler.z, RUN)
    old = src.data
    bpy.data.objects.remove(src, do_unlink=True)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def _place(coll):
    tops = [o for o in coll.objects if o.parent is None]
    for o in tops:
        x, y = _map((o.location.x, o.location.y))
        o.location.x, o.location.y = x, y
        o.rotation_euler.z = -o.rotation_euler.z
        if o.name.startswith("lamp-old-pendant") and o.location.z > 6.0:
            o.location.z = RIDGE
    for o in list(coll.objects):
        if o.name.startswith("bed-old-broken"):
            _bed(o, 0.84 if o.location.z > 2.0 else 1.02, 2 if o.location.z > 2.0 else 1)
    _kitchen(coll)
    _attic_wardrobe()


def _remove(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def _box(ob):
    bpy.context.view_layer.update()
    obs = [ob] + list(ob.children_recursive)
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == "MESH" for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


def _kitchen(coll):
    """Her kitchen -> living room door is on the partition at y -1.75..-0.90 (timber-4's by the front wall), right
    where timber-4's fridge and the unit between it and the stove stood, and her front door (hinged on its outer
    end, x -1.31) sweeps the partition's front corner. So (user: "we can change the furniture, doesn't have to be
    100% similar"): the fridge moves into the nook (back on the west wall, facing +X; timber-4's nook is empty), the
    unit beside the stove goes, and a 45 cm drawer unit stands on the partition between the door's
    sweep and the doorway (y -2.29..-1.84). The stove stays under the stair's top end."""
    import kitchen_pieces as kp
    import room_kit as kit
    _remove("kitchen-old-cupboard-3")
    fridge = bpy.data.objects["fridge-old-50s-1"]
    fridge.rotation_euler.z = math.radians(90)
    fridge.location.x, fridge.location.y = -2.7, -0.32
    lo, hi = _box(fridge)
    fridge.location.x += -3.13 - lo.x                       # back on the nook's west wall
    fridge.location.y += -0.32 - (lo.y + hi.y) / 2
    kit.obj(kp.base_unit(0.45, fronts="drawers", seed=28), "kitchen-old-drawers", coll, (0.175 - 0.3, -2.065, GF),
            math.radians(-90), RUN)


def _attic_wardrobe():
    """Her ridge is 0.17 m lower: timber-4's 1.95 m attic wardrobe would cut into the roof (its underside is 5.19 m over its outer edge, x -2.22). A 1.7 m one (top 5.15)."""
    import room_kit as kit
    import room_pieces as ip
    old = bpy.data.objects["wardrobe-old-1"]
    loc, rot = (old.location.x, old.location.y - 0.035, old.location.z), old.rotation_euler.z   # back off the gable
    _remove("wardrobe-old-1")
    kit.obj(ip.wardrobe(width=0.9, height=1.7), "wardrobe-old", bpy.data.collections[COLL], loc, rot, RUN)


def _tree(objs, dg):
    verts, polys = [], []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0) if polys else None


def check(coll):
    """Pieces that cut into the walls, roof, stairs or casings (a back flush on a wall face may count as touching)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    root = bpy.data.objects["cottage-painted-14"]
    shell = _tree([c for c in root.children if c.type == "MESH" and any(k in c.name for k in SHELL)], dg)
    hits = []
    for o in [o for o in coll.objects if o.parent is None]:
        t = _tree([o] + [c for c in o.children_recursive if c.type == "MESH"], dg)
        if t is None:
            continue
        n = len(t.overlap(shell))
        if n:
            hits.append((o.name, n))
    for name, n in sorted(hits, key=lambda h: -h[1]):
        print("OVERLAP %-36s %d" % (name, n))
    return hits


def furnish():
    _clear()
    coll = _append()
    _place(coll)
    made = [o for o in bpy.data.objects if o.get(TAG) == RUN]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in made if o.type == "MESH")
    print("FURNISHED %s: %d objects, %d triangles" % (RUN, len(made), tris))
    check(coll)
    return made


if __name__ == "__main__":
    furnish()
    if "--save" in sys.argv:
        bpy.ops.wm.save_mainfile()
        print("SAVED", bpy.data.filepath)
