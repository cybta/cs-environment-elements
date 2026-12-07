"""Two changes to a furnished West Side lot, made in the cottage file as it is (nothing is wiped, so what the user changed
by hand stays) (user, 2026-12-06):
  - "a closed one that never opens ... we can use this in the game for now": every old garage is swapped for the closed
    Old Garage (one mesh, nothing inside) of the same wood, where it stood (location, turn and height kept);
  - "replace all the bush-flowering with something else": every flowering bush (Nature > Trees, BUSH) becomes a shrub
    (Nature > Bushes > Shrub, ck.shrub) in "<cottage> Yard" / Shrubs, where it stood, sized from its canopy.
The lots' scripts (lot_auto / yard_green, lot_c01..03) put the same on a rerun.

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/lot_refresh.py -- <n>

Prints what it swapped and the overlaps in the yard, backs the file up once and saves over it.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
from yard_plan import Plan       # noqa: E402


def _remove(root):
    for o in [root] + list(root.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)


def _variant(name):
    return "RED" if "-red" in name else "GREEN" if "-green" in name else "WEATHERED"


def main():
    n = int(sys.argv[sys.argv.index("--") + 1])
    ck.setup(n)
    b = Plan(ck.LOT, ck.kit.VILLA).body
    ck.HOUSE = (b[0], b[1], b[2], b[3])
    yard = bpy.data.collections[ck.kit.YARD]
    garages = [o for o in yard.all_objects if o.parent is None and o.name.startswith("garage-old")
               and not o.name.startswith("garage-old-open")]
    bushes = [o for o in bpy.data.objects if o.parent is None and o.name.startswith("bush-flowering")]
    for o in yard.all_objects:                               # what stays, for the overlap check (trees aside)
        if o.parent is None and o not in garages and not o.name.startswith(("tree-", "bush-", "shrub")):
            ck._placed.append((o, ""))
    for g in garages:
        old, loc, rot, v = g.name, g.location.copy(), g.rotation_euler.z, _variant(g.name)
        _remove(g)
        ob = ck.put("Garage", "GARDEN", "garage_old", loc.x, loc.y, 0.0, size=1.6, variant=v)
        ob.location, ob.rotation_euler.z = loc, rot
        print("GARAGE %s -> %s (%s) at %.2f %.2f, parts %s" % (old, ob.name, v, loc.x, loc.y, [c.name for c in ob.children]))
    for k, t in enumerate(bushes):
        x, y = t.location.x, t.location.y
        size = getattr(t.treegen, "canopy", 0.0) or max(t.dimensions.x, t.dimensions.y, 1.6)
        seed = getattr(t.treegen, "seed", 0) or 50 + k
        _remove(t)
        ob = ck.shrub(x, y, size, seed)
        print("BUSH -> %s at %.2f %.2f (canopy %.2f, seed %d)" % (ob.name, x, y, size, seed))
    if not bushes:
        print("no flowering bushes")
    if not any(o.name.startswith("bush-flowering") for o in bpy.data.objects):     # their card sources go too
        for c in [c for c in bpy.data.collections if c.name.startswith("TreeGen_Cards_Bush")]:
            for o in list(c.objects):
                if not o.users_collection or o.users_collection == (c,):
                    bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
    ck.save("refresh_2026-12-06", bpy.data.filepath)


main()
