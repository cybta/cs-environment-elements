"""Where an old garage fits in a yard already laid out (user, 2026-12-06: "we have some empty spaces we can fill it
with these small garage"): for the hand-laid lots C1..C3, whose scripts then put it there (so a rerun keeps it).
Reads the cottage file as saved: every piece of "<cottage> Yard" (trees by their canopy) is taken on the plan, then
yard_groups.Layout.garage() searches; prints the spot and draws out/west_lot_<nn>_plan.json. Saves nothing.

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/find_garage.py -- <n> [variant]
"""
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
import yard_groups as yg         # noqa: E402
from yard_plan import Plan, rot2  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
n = int(argv[0])
variant = argv[1] if len(argv) > 1 else "WEATHERED"
ck.setup(n)
plan = Plan(ck.LOT, ck.kit.VILLA)
yard = bpy.data.collections[ck.kit.YARD]
for o in yard.all_objects:
    if o.parent is not None:
        continue
    q = ck._obb(o)
    cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
    if o.name.startswith("tree-") and o.dimensions.z > 6.0:      # a tall tree: the roof may go under its crown's edge
        plan.block_disc(o.location.x, o.location.y, 0.3 * max(o.dimensions.x, o.dimensions.y))
        continue
    r = math.degrees(o.matrix_world.to_euler().z)
    loc = [rot2(p[0] - cx, p[1] - cy, -r) for p in q]
    rect = (min(p[0] for p in loc), max(p[0] for p in loc), min(p[1] for p in loc), max(p[1] for p in loc))
    plan.take(cx, cy, r, rect, 0.1, o.name)


class _Dry(yg.Layout):
    def _put(self, zone, m, x, y, r):
        if not m.ghost:
            print("GARAGE AT %.2f %.2f rot %.1f" % (x, y, r))


lay = _Dry(plan, n, random.Random(n))
lay.garage(variant)
print("SKIPPED", lay.log or "none")
yg.drop_measure()
json.dump(dict(plan.to_json(), lot=n, cottage=ck.kit.VILLA, settings={}, skipped=lay.log),
          open(os.path.join(ck.SCENES, "out", "west_lot_%02d_plan.json" % n), "w"))
