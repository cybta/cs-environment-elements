"""Two touch-ups to a West Side lot the user has arranged by hand (user, 2026-12-06, "I organized most of the Lots"), made
in the cottage file as it is (nothing moved but the tools; nothing else taken out):
  - "the fork and the shovel are just standing there in the air we need to let them rest on something": the shovel
    leans on the nearest wall / shed / crate / fence, the fork beside it or flat on the ground, tested with their real
    meshes against what is round them and each other (tool_rest.py; from where the user had them);
  - "some lands has some huge empty spaces ... add this type of decoration plantations ... not in front of the fences
    gate where the car should park": teardrop planting beds (Props > Planting Bed, stone edging, flowers) in the
    biggest free spaces of the yard as it stands, away from the gate's drive and parking, the leaves' swing, the walk
    to the steps, the sheds' doors, trees' trunks and everything placed.

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/lot_touchup.py -- <n> [tools] [beds] [dry]

(no part named: both). Backs the file up once, prints what it did, saves over it.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
from yard_plan import Plan, rot2  # noqa: E402
import tool_rest as tr           # noqa: E402

DOORS = ("garage", "outhouse", "woodshed", "shed", "dog-house")     # keep room in front of these
MIXES = [{"HYDRANGEA_WHITE", "HYDRANGEA_BLUE", "PETUNIA", "MARIGOLD", "LAVENDER"},    # the user's picture
         {"ROSE", "LAVENDER", "COREOPSIS", "HYDRANGEA_PINK"},
         {"GERANIUM", "PETUNIA", "TULIP_RED", "LAVENDER", "MARIGOLD"},
         {"HYDRANGEA_WHITE", "ROSE", "COREOPSIS", "LAVENDER"}]


def _root(o):
    while o.parent is not None:
        o = o.parent
    return o


def _roots(yard):
    return [o for o in yard.all_objects if o.parent is None]


# ------------------------------------------------------------------ the tools
def _origins():
    """Where the tools stood before the first touch-up (its backup: the user's own arranging), else where they are."""
    path = os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), "backups",
                        "%s_before_touchup_2026-12-06.blend" % ck.kit.VILLA)
    at = {}
    if os.path.exists(path):
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            names = [nm for nm in src.objects if nm.startswith(tr.TOOLS)]
            dst.objects = list(names)
        for nm, o in zip(names, dst.objects):
            if o is not None:
                at[nm] = (o.location.x, o.location.y)
                bpy.data.objects.remove(o)
    return lambda ob: at.get(ob.name, (ob.location.x, ob.location.y))


def rest_tools(yard, plan, n):
    tr.rest_tools(yard, plan.poly, [(o.mid, o.width) for o in plan.openings], ck.ground, n, _origins())


# ------------------------------------------------------------------ the beds
def _taken(plan, yard):
    """Everything placed, on the plan (with room round it), the sheds' doors, the parking in front of the gate."""
    for o in _roots(yard):
        if o.name.startswith(("tree", "bush") + tr.TOOLS) or o.type == "EMPTY" and not o.children:
            continue
        q = ck._obb(o)
        cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
        r = math.degrees(o.matrix_world.to_euler().z)
        loc = [rot2(p[0] - cx, p[1] - cy, -r) for p in q]
        rect = [min(p[0] for p in loc), max(p[0] for p in loc), min(p[1] for p in loc), max(p[1] for p in loc)]
        if o.name.startswith(DOORS):
            rect[2] -= 1.8                                  # its front (-Y) kept clear
        plan.take(cx, cy, r, rect, 0.5, o.name)
    for o in bpy.data.objects:                              # the trees' trunks (theirs are in "Trees (placed in Godot)")
        if o.parent is None and o.name.startswith(("tree", "bush", "shrub")):
            plan.block_disc(o.location.x, o.location.y, 1.1)
    for op in plan.openings:                                # where the car comes in and stands
        if op.kind == "gate":
            plan.block_band(op.mid, (op.mid[0] + op.n[0] * 10.0, op.mid[1] + op.n[1] * 10.0), op.width + 2.5)


def _clearance(free):
    """Metres from each free cell to the nearest taken one (an octagonal distance by erosion, the grid's 0.1 m)."""
    d = np.zeros(free.shape)
    m = free.copy()
    k = 0
    while m.any():
        d[m] += 0.1
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        if k % 2:
            e[1:, 1:] &= m[:-1, :-1]
            e[:-1, :-1] &= m[1:, 1:]
            e[1:, :-1] &= m[:-1, 1:]
            e[:-1, 1:] &= m[1:, :-1]
        e[0, :] = e[-1, :] = e[:, 0] = e[:, -1] = False
        m, k = e, k + 1
    return d


def add_beds(yard, plan, n, most=3, need=1.9):
    _taken(plan, yard)
    rng = random.Random(n * 31)
    done = 0
    for k in range(most):
        d = _clearance(plan.free)
        j, i = np.unravel_index(int(np.argmax(d)), d.shape)
        c = float(d[j, i])
        if c < need:
            break
        x, y = float(plan.X[j, i]), float(plan.Y[j, i])
        L = round(min(4.2, 2 * (c - 0.35)), 2)
        W = round(L * rng.uniform(0.58, 0.68), 2)
        rot = rng.uniform(0, 360)
        a = math.radians(rot)
        ring = [(x + L / 2 * math.cos(t) * math.cos(a) - W / 2 * math.sin(t) * math.sin(a),
                 y + L / 2 * math.cos(t) * math.sin(a) + W / 2 * math.sin(t) * math.cos(a))
                for t in (q * math.tau / 12 for q in range(12))]
        h = sum(ck.ground(*p) for p in ring) / len(ring) - 0.02
        ob = ck.kit.gen("Beds", "flowerbed", x, y, rot, h=h, shape="DROP", length=L, width=W, fill="SOIL",
                        edge="STONE", mix=MIXES[(n + k) % len(MIXES)], spread=0.95, seed=n * 10 + k)
        ck._placed.append((ob, "Beds"))
        plan.block_disc(x, y, L / 2 + 1.0)
        print("BED %s at %.2f %.2f, %.1f x %.1f m (room %.1f m)" % (ob.name, x, y, L, W, c))
        done += 1
    if not done:
        print("BEDS: no space big enough (the most room: %.1f m)" % float(_clearance(plan.free).max()))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    n = int(argv[0])
    dry = "dry" in argv                                     # saves a copy beside the scratch, not the file
    parts = set(argv[1:]) - {"dry"} or {"tools", "beds"}
    ck.setup(n)
    plan = Plan(ck.LOT, ck.kit.VILLA)
    b = plan.body
    ck.HOUSE = (b[0], b[1], b[2], b[3])
    yard = bpy.data.collections[ck.kit.YARD]
    if "tools" in parts:
        rest_tools(yard, plan, n)
    if "beds" in parts:
        add_beds(yard, plan, n)
    out = os.path.join(os.environ.get("TEMP", "."), "touchup_dry.blend") if dry else bpy.data.filepath
    ck.save("touchup_2026-12-06", out)


main()
