"""cottage-timber-4: the ground-floor bedroom and the attic furnished (user, 2026-12-08: "we have another empty
bedroom and the top open room is empty help me work on it"), plus a ceiling lamp per room and a living-room rug.

House space (the cottage root at the origin, front door on -Y): ground floor at z 0.75 (ceiling 3.25), attic floor at
3.45 under a gambrel roof (headroom >= 1.8 m for |x| <= 2.4, 0.5-1.3 m under the eaves).
  Inner wall faces (ray cast): GF bedroom x -0.175..3.185, y 0.175..3.035; attic gables y -3.035..3.035.
  GF bedroom: door in the west wall at y 2.11-2.96, window in the back wall x 1.0-2.0.
  Attic: the whole floor, stair hole x -0.22..2.24, y -0.78..0.12 (the stairs arrive at its east end); gable windows
  front and back at x -0.5..0.5, sill 0.9 m.
Pieces come from tools/furniture/old/room_pieces.py (built here, shared meshes where repeated), the old chair / wingback armchair as
copies of the ones already in the file, the 80s pendant lamps from the add-on's interior catalog. Everything made is
tagged (room_kit.TAG = RUN) and goes into the "Furniture" collection; a rerun removes them first.

    exec in Blender:  import cottage_timber_4_interior as ct; ct.furnish()
"""
import math
import os
import sys

_OLD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "furniture", "old"))
if _OLD not in sys.path:                     # the room-piece builders live with the add-on's old furniture tools
    sys.path.insert(0, _OLD)

import bpy
from mathutils import Vector

import room_kit as kit  # noqa: E402
import room_pieces as ip  # noqa: E402

RUN = "ct4-interior-2026-12-08"
GF, F1 = 0.75, 3.45
GF_CEIL, RIDGE = 3.25, 7.23
COLL = "Furniture"
WARDROBE_PAINT = (0.60, 0.67, 0.66, 0.03)      # faded sage-grey, a little peeled


def _clear():
    meshes = set()
    for o in [o for o in bpy.data.objects if o.get(kit.TAG) == RUN]:
        if o.type == "MESH":
            meshes.add(o.data)
        for c in o.children_recursive:
            if c.type == "MESH":
                meshes.add(c.data)
            bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)


def _name(base):
    from cs_environment_elements.core import naming
    return naming.next_name(base)


def _settle(ob, x, y, floor, lift=0.0):
    """Bottom-centre of the object's (world) box onto (x, y, floor + lift)."""
    bpy.context.view_layer.update()
    obs = [ob] + [c for c in ob.children_recursive]
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ob.location += Vector((x - (lo.x + hi.x) / 2, y - (lo.y + hi.y) / 2, floor + lift - lo.z))


def put(me, base, x, y, floor, rot_deg=0.0, lift=0.0, settle=True):
    coll = bpy.data.collections[COLL]
    ob = kit.obj(me, _name(base), coll, (x, y, floor), math.radians(rot_deg), RUN)
    if settle:
        _settle(ob, x, y, floor, lift)
    return ob


def copy_of(src_name, base, x, y, floor, rot_deg=0.0):
    """A copy of an object already in the file (shares its mesh, keeps its modifiers)."""
    src = bpy.data.objects[src_name]
    ob = src.copy()
    bpy.data.collections[COLL].objects.link(ob)
    ob.name = _name(base)
    ob.parent = None
    ob.rotation_euler = (0, 0, math.radians(rot_deg))
    ob.location = (x, y, floor)
    ob[kit.TAG] = RUN
    _settle(ob, x, y, floor)
    return ob


def lamp(x, y, ceiling):
    """The catalog's 80s pendant lamp (short cord: user, "make the lamps shorter") hung from the ceiling at (x, y)."""
    import cs_environment_elements as pkg
    from cs_environment_elements.core import library
    from cs_environment_elements.interior import catalog
    item = next(i for _k, _l, _ic, styles in catalog.KINDS for lst in styles.values() for i in lst
                if i.key == "old_pendant_lamp_short")
    folder = os.path.join(os.path.dirname(pkg.__file__), "interior", "assets")
    ob = library.place(item, folder, bpy.data.collections[COLL], (x, y, ceiling))
    for o in [ob] + list(ob.children_recursive):
        o[kit.TAG] = RUN
    return ob


def bedroom(m):
    """GF bedroom: bed with its head to the east wall, a nightstand each side, painted wardrobe on the south wall,
    chest of drawers by the door, oval rag rug at the foot, a chair by the window, a picture over the bed."""
    put(m["bed"], "bed-old-broken", 2.105, 1.62, GF, -90, settle=False)     # its knob lies outside
    put(m["nightstand"], "nightstand-old", 2.98, 0.59, GF, -90)
    put(m["nightstand"], "nightstand-old", 2.98, 2.65, GF, -90)
    put(m["wardrobe_painted"], "wardrobe-old-painted", 0.36, 0.47, GF, 180)
    put(m["dresser"], "dresser-old", 0.065, 1.45, GF, 90)
    put(m["rug_small"], "rug-old-rag", 0.68, 1.55, GF, 90, lift=0.001)
    copy_of("chair-old-bentwood-1", "chair-old-bentwood", 0.98, 2.70, GF, 20)
    ob = put(m["picture"], "picture-old", 3.27, 1.62, GF, -90, settle=False)
    ob.location = (3.183, 1.62, GF + 1.62)
    lamp(1.53, 1.62, GF_CEIL)


def attic(m):
    """The attic: a bedroom at the back (bed under the gable window, nightstands, wardrobe, chest of drawers, bedside
    rug, a picture), a reading / writing corner at the front (desk under the window, chair, wingback armchair with a
    side table, bookshelf, oval rug) and the eaves full of what attics keep (trunk, suitcases, boxes, a rolled rug,
    an old crate)."""
    # back: sleeping
    put(m["bed_low"], "bed-old-broken", 0.0, 1.957, F1, 0, settle=False)
    put(m["nightstand"], "nightstand-old", -1.03, 2.84, F1, 0)
    put(m["nightstand"], "nightstand-old", 1.03, 2.84, F1, 0)
    put(m["wardrobe"], "wardrobe-old", 1.79, 2.74, F1, 0)
    put(m["dresser"], "dresser-old", -1.75, 2.795, F1, 0)
    put(m["rug_rect"], "rug-old-rag", -1.13, 1.87, F1, 90, lift=0.001)
    ob = put(m["picture"], "picture-old", -1.75, 3.11, F1, 0, settle=False)
    ob.location = (-1.75, 3.033, F1 + 1.35)
    # front: reading and writing
    put(m["desk"], "desk-old", 0.0, -2.755, F1, 180)
    copy_of("chair-old-bentwood-1", "chair-old-bentwood", 0.0, -2.28, F1, 0)
    copy_of("armchair-old-wingback-1", "armchair-old-wingback", 1.45, -2.05, F1, -120)
    put(m["nightstand"], "nightstand-old", 2.02, -2.72, F1, 150)
    put(m["bookshelf"], "bookshelf-old", -1.55, -2.88, F1, 180)
    put(m["rug_oval"], "rug-old-rag", 0.55, -1.85, F1, 0, lift=0.001)
    # the eaves (low): storage
    put(m["trunk"], "trunk-old", 2.76, 1.45, F1, -90)
    put(m["suitcase_brown"], "suitcase-old", 2.70, 0.55, F1, -90)
    put(m["suitcase_red"], "suitcase-old", 2.66, 2.20, F1, -80)
    put(m["box"], "box-cardboard", 2.85, 2.75, F1, -90)
    put(m["box_small"], "box-cardboard", 2.86, 2.72, F1 + 0.35, -84)
    put(m["box"], "box-cardboard", 2.82, -2.75, F1, -90)
    put(m["box_open"], "box-cardboard", 2.80, -2.15, F1, -100)
    copy_of("crate-old-1", "crate-old", 2.78, -1.55, F1, 90)
    put(m["rug_rolled"], "rug-old-rolled", -2.72, 1.55, F1, 90)
    put(m["box"], "box-cardboard", -2.82, 0.55, F1, 90)
    put(m["box_open"], "box-cardboard", -2.80, -2.55, F1, 80)
    put(m["box_small"], "box-cardboard", -2.86, -1.85, F1, 95)
    put(m["suitcase_brown"], "suitcase-old", -2.72, -1.25, F1, 90)
    lamp(0.0, 1.0, RIDGE)
    lamp(0.0, -1.85, RIDGE)


def furnish():
    _clear()
    m = {
        "bed": ip.bed_broken(seed=1),                  # user: "broken beds without the mattress, pillows and cover"
        "bed_low": ip.bed_broken(head=0.84, seed=2),
        "nightstand": ip.nightstand(),
        "wardrobe_painted": ip.wardrobe(paint=WARDROBE_PAINT),
        "wardrobe": ip.wardrobe(width=0.9),
        "dresser": ip.dresser(),
        "rug_oval": ip.rug(1.4, 0.85),
        "rug_small": ip.rug(1.3, 0.7, seed=16),
        "rug_rect": ip.rug(1.3, 0.6, oval=False),
        "picture": ip.picture(),
        "desk": ip.desk(),
        "bookshelf": ip.bookshelf(),
        "trunk": ip.trunk(),
        "suitcase_brown": ip.suitcase(),
        "suitcase_red": ip.suitcase(0.58, 0.18, 0.38, colour=(0.2, 0.045, 0.03), seed=13),
        "box": ip.box(0.5, 0.4, 0.35),
        "box_small": ip.box(0.38, 0.3, 0.26, seed=14),
        "box_open": ip.box(0.46, 0.36, 0.32, seed=15, open_flaps=True),
        "rug_rolled": ip.rug_rolled(),
    }
    bedroom(m)
    attic(m)
    # the living room: a rug in front of the sofa, a lamp; the kitchen: a lamp
    put(m["rug_oval"], "rug-old-rag", -1.45, 0.0, GF, 90, lift=0.001)
    lamp(-1.75, 0.0, GF_CEIL)
    lamp(1.5, -1.95, GF_CEIL)
    made = [o for o in bpy.data.objects if o.get(kit.TAG) == RUN]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in made if o.type == "MESH")
    print("FURNISHED %s: %d objects, %d triangles" % (RUN, len(made), tris))
    return made
