"""West Side lots C4..C20 (user, 2026-12-06: "let's do all the others"; C1..C3 are laid by hand in lot_c01..03.py):
the same old yard as those, planned on each lot's own fences, gates and cottage by yard_plan / yard_groups /
yard_green, every lot a little different (LOTS below: the mailbox, the campfire, the kitchen garden's beds, the big
tree, the old wingback armchair on some, which extras).

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/lot_auto.py -- <n> [out.blend]
(after: blender -b "<West Side>/West Side Road and env.blend" --python west/probe_lot.py -- <n>)

Writes out/west_lot_<nn>_plan.json (west/draw_plan.py draws it) and saves the yard into the cottage's file.
"""
import json
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
import yard_groups as yg         # noqa: E402
from yard_green import Green     # noqa: E402
from yard_plan import Plan       # noqa: E402

ARMCHAIR = {4: "sit", 7: "porch", 10: "sit", 13: "porch", 16: "sit", 19: "porch"}   # user: "sometimes"
LOTS = {}                         # per-lot overrides of settings() (after a review), e.g. {5: dict(fire=None)}


def settings(n):
    rng = random.Random(n * 31 + 7)
    s = dict(
        mail=("PIPE", "TIMBER", "STAKE")[n % 3],
        fire="RING" if n % 2 else "TRIPOD",
        veg=rng.choice([(1, 3, 1.8), (2, 2, 1.6), (2, 3, 1.6), (1, 2, 2.0), (2, 2, 1.8)]),
        big=rng.choice(["OAK", "MAPLE"]),
        armchair=ARMCHAIR.get(n),
        washing=rng.random() < 0.85,
        dog=rng.random() < 0.8,
        trash=rng.random() < 0.6,
        pallets=rng.random() < 0.7,
        tyres=rng.random() < 0.45,
        barrow=rng.random() < 0.6,
        crates=rng.random() < 0.4,
        fence_bed=rng.random() < 0.6,
        garage=random.Random(n * 13 + 5).choice(["WEATHERED", "WEATHERED", "WEATHERED", "RED", "GREEN"]),
    )
    s.update(LOTS.get(n, {}))
    return s


def build(n, s):
    plan = Plan(ck.LOT, ck.kit.VILLA)
    b = plan.body
    ck.HOUSE = (b[0], b[1], b[2], b[3])
    rng = random.Random(n)
    lay = yg.Layout(plan, n, rng)
    green = Green(plan, n, rng)
    steps = [("mailbox", lambda: lay.mailbox(s["mail"])),
             ("veranda flowers", green.veranda),
             ("dog house", s["dog"] and lay.dog_house),
             ("trash can", s["trash"] and lay.trash_can),
             ("outhouse", lay.outhouse),
             ("woodshed", lay.woodshed),
             ("garage", s["garage"] and (lambda: lay.garage(s["garage"]))),
             ("vegetables", lambda: lay.vegetables(*s["veg"])),
             ("washing", s["washing"] and lay.washing),
             ("campfire", s["fire"] and (lambda: lay.campfire(s["fire"]))),
             ("sitting", lambda: lay.sitting(s["armchair"] == "sit")),
             ("armchair", s["armchair"] == "porch" and lay.porch_armchair),
             ("rain barrel", lay.rain_barrel),
             ("hose", lay.hose),
             ("pallets", s["pallets"] and lay.pallets),
             ("painted tyres", s["tyres"] and lay.painted_tyres),
             ("wheelbarrow", s["barrow"] and lay.barrow),
             ("crates", s["crates"] and lay.crates),
             ("wall flowers", green.wall),
             ("fence flowers", s["fence_bed"] and green.fence),
             ("trees", lambda: green.trees(s["big"]))]
    for name, fn in steps:
        if fn:
            print(name)
            fn()
    yg.drop_measure()
    return plan, lay


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    n = int(argv[0])
    out = argv[1] if len(argv) > 1 else bpy.data.filepath
    ck.setup(n)
    ck.kit.wipe()
    before = {c.name for c in bpy.data.collections}
    s = settings(n)
    print("SETTINGS", s)
    plan, lay = build(n, s)
    print("SKIPPED", lay.log or "none")
    path = os.path.join(ck.SCENES, "out", "west_lot_%02d_plan.json" % n)
    json.dump(dict(plan.to_json(), lot=n, cottage=ck.kit.VILLA, settings=s, skipped=lay.log), open(path, "w"))
    ck.kit.tidy(before)
    ck.save("yard_2026-12-06", out)


main()
