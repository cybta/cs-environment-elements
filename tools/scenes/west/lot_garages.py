"""The old garage added to the hand-laid lots C1..C3 (user, 2026-12-06: "we have some empty spaces we can fill it with
these small garage"), in the cottage file as it is now: nothing is wiped, so changes the user made by hand stay. Each
garage stands where the dirt drive ends, its doors to the gate; a few small pieces make room (moved or taken out).
The lots' own scripts (lot_c01..03.py) put the same, for a rerun.

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/lot_garages.py -- <n>

Prints the overlaps of everything in the yard (the new garage against what is there) and saves over the file.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402

# lot: garage (x, y, rot, variant), moved pieces {object: (x, y, rot)}, pieces taken out (objects)
EDITS = {
    1: dict(garage=(-5.5, -1.5, 0.0, "WEATHERED")),
    2: dict(garage=(2.0, -10.0, 90.0, "WEATHERED"), move={"wheelbarrow-old-1": (6.2, -11.35, 30.0)},
            remove=["gravel-pile-small-1"]),
    3: dict(garage=(-5.5, -3.0, 0.0, "GREEN"), move={"crate-old-1": (-10.3, -8.35, 8.0),
                                                       "crate-old-2": (-10.25, -7.7, -6.0),
                                                       "watering-can-old-2": (-7.55, -1.1, 200.0)}),
}
HOUSE = {1: (-3.6, 3.6, -4.8, 3.2), 2: (-3.6, 3.6, -5.0, 3.6), 3: (-3.6, 3.6, -4.9, 3.6)}


def main():
    n = int(sys.argv[sys.argv.index("--") + 1])
    e = EDITS[n]
    ck.setup(n)
    ck.HOUSE = HOUSE[n]
    yard = bpy.data.collections[ck.kit.YARD]
    for name in e.get("remove", []):
        ob = bpy.data.objects.get(name)
        if ob is None:
            print("no", name)
            continue
        for o in [ob] + list(ob.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
    for name, (x, y, r) in e.get("move", {}).items():
        ob = bpy.data.objects.get(name)
        if ob is None:
            print("no", name)
            continue
        ob.location = Vector((x, y, ck.footprint_ground(x, y, 0.4, 0.4)))
        ob.rotation_euler.z = math.radians(r)
    for o in [o for o in yard.all_objects if o.parent is None and o.name.startswith("garage-old")]:
        for c in [o] + list(o.children_recursive):                  # a rerun: the garage put before goes
            bpy.data.objects.remove(c, do_unlink=True)
    trees = []
    for o in yard.all_objects:                               # what is there, for the overlap check (trees aside:
        if o.parent is None and not o.name.startswith(("tree-", "bush-")):   # the garage's roof may meet a crown)
            ck._placed.append((o, ""))
        elif o.parent is None:
            trees.append(o)
    x, y, r, variant = e["garage"]
    ck.put("Garage", "GARDEN", "garage_old", x, y, r, size=1.6, variant=variant)
    for t in trees:                                          # trunks: never in the garage
        q = ck._obb(ck._placed[-1][0])
        tx, ty = t.location.x, t.location.y
        if min(p[0] for p in q) - 0.3 < tx < max(p[0] for p in q) + 0.3 and \
                min(p[1] for p in q) - 0.3 < ty < max(p[1] for p in q) + 0.3:
            print("TREE IN THE GARAGE", t.name)
    ck.save("garage_2026-12-06", bpy.data.filepath)


main()
