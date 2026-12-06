"""villa-mediterranean-2 (Villa 5): its parking entrance paved like the other villas' (user, 2026-12-06: "the mediteranian Villa
have different parking entrance materials it should be the same tiles as the other Villas").

The other villas' drive is the villa generator's Driveway (buildings/villa.py _site: a C_path slab, top 0.04, from the road's
asphalt edge through the gate), and their fence door gets FrontPath (C_sidewalk) out to the asphalt. Villa 5 had a gravel patch
with a stone kerb (gravel-drive, C_world_gravel) that stopped inside the fence, and nothing in the fence door's cut, so the
terrain's asphalt paint showed in both 1.2 m cuts between the fence and the road. This replaces gravel-drive with
"entrance-driveway" (C_path, the gravel's footprint, out to the asphalt) and adds "entrance-walk" (C_sidewalk, 1.4 m, the door's
cut up to where path-slabs-1 starts inside). The game's EastSide draws names with "-driveway" / "-walk" at every distance.

Numbers in the villa's own space, read from "East Side Road and env.blend" (fence-villa-5 gate x 5.16..9.21 / door x -3.45..-2.43
on the fence line y ~ -22.7; the asphalt starts at y -23.78 / -23.74 straight out from them).

    blender -b --factory-startup "<East Side>/Villas/villa-mediterranean-2.blend" --python east_villa_med2_entrance.py

Saves over the file (backup Villas/../backups/villa-mediterranean-2_before_entrance_2026-12-06.blend, once). Rerunnable.
"""
import os
import shutil
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cs_environment_elements.buildings.mesh_utils import _boxes_mesh, _obj     # noqa: E402

VILLA = "villa-mediterranean-2"
ROAD_Y = -23.95                      # 0.2 m past the asphalt's edge (villa-gable-2's Driveway runs 0.16 m past it)
DRIVE = (4.60, ROAD_Y, 0.0, 10.80, -13.00, 0.04)          # the old gravel's footprint, out to the road
WALK = (-3.64, ROAD_Y, 0.0, -2.24, -22.05, 0.04)          # the door's cut (door x -3.45..-2.43), to path-slabs-1
GRAVEL = "gravel-drive"


def _material(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    src = os.path.join(os.path.dirname(bpy.data.filepath), "villa-gable-2.blend")      # the other villas' own
    with bpy.data.libraries.load(src, link=False) as (data_from, data_to):
        data_to.materials = [name]
    print("   appended", name, "from villa-gable-2.blend")
    return bpy.data.materials[name]


def main():
    src = bpy.data.filepath
    if os.path.splitext(os.path.basename(src))[0] != VILLA:
        raise SystemExit("open %s.blend" % VILLA)
    bak = os.path.join(os.path.dirname(os.path.dirname(src)), "backups", VILLA + "_before_entrance_2026-12-06.blend")
    if not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(src, bak)
        print("BACKUP", bak)
    coll = None
    g = bpy.data.objects.get(GRAVEL)
    if g is not None:
        coll = g.users_collection[0]
        for o in [g] + list(g.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
        print("   removed", GRAVEL)
    for n in ("entrance-driveway", "entrance-walk"):
        o = bpy.data.objects.get(n)
        if o is not None:
            coll = coll or o.users_collection[0]
            bpy.data.objects.remove(o, do_unlink=True)
    coll = coll or bpy.data.collections["%s Beds" % VILLA]
    for name, box, mat in (("entrance-driveway", DRIVE, "C_path"), ("entrance-walk", WALK, "C_sidewalk")):
        me = _boxes_mesh(name, [box], Vector())
        _obj(name, me, coll, None, [_material(mat)])
        print("   %-18s %s %s" % (name, mat, box))
    bpy.ops.wm.save_mainfile()
    print("SAVED", src)


if __name__ == "__main__":
    main()
