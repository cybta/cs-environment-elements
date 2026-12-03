"""Villa 3 (villa-modern-2) greener (user, 2026-12-02: "the same to villa-modern-2: minimize the use of the flowers and add more
trees", after Villa 5's tree-focused yard). On the saved file, nothing else touched:
  - the flower beds go (kept: street-right and orchard), their space is planted with clipped shrubs in loose groups
  - the planters that held flowers hold clipped balls
  - the trees are made again: 13 oaks, pines (1.5 m bare trunk) and green maples, smaller than before (no red / autumn maples)

    blender -b --factory-startup "<East Side>/Villas/villa-modern-2.blend" --python villa3_greener_2026_12_02.py
"""
import math
import os
import random
import shutil
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "villa-modern-2"
kit.YARD = kit.VILLA + " Yard"
KEEP = ("street-right", "orchard")


def xL(y):
    return -13.9 - 0.1709 * (y + 12.9)


XR = 19.45


def yB(x):
    return 31.0 + 0.088 * (x + 21.4)


BIG = [("OAK", -11.0, -8.0, 6.5, 5.5, 5), ("PINE", -11.2, 0.5, 7.5, 4.5, 6), ("OAK", -12.5, 8.5, 6.5, 5.5, 7),
       ("PINE", -15.5, 16.0, 7.5, 4.5, 8), ("OAK", -16.0, 22.0, 6.5, 5.5, 9), ("OAK", -1.8, 27.0, 6.0, 5.0, 10),
       ("PINE", 0.8, 23.0, 7.0, 4.5, 11), ("OAK", 17.0, -9.5, 7.0, 6.0, 12), ("OAK", 16.5, 8.0, 6.5, 5.5, 13),
       ("PINE", 17.5, 13.5, 7.0, 4.2, 14), ("OAK", -8.5, -11.0, 5.5, 4.5, 15), ("OAK", 13.8, -10.2, 5.0, 4.2, 16),
       ("OAK", 10.8, 8.0, 4.6, 3.8, 17)]
ORCHARD = [(-13.6, 29.8), (-11.4, 30.2), (-9.2, 30.0), (-7.8, 29.6)]
BLOCK = [(-6.6, -8.0, 6.6, 12.0), (-5.4, -15.5, 0.4, -6.5), (-10.0, 12.8, 6.0, 19.9), (8.0, -8.0, 14.2, 4.0), (8.5, 17.5, 15.0, 24.5),
         (16.5, 16.5, 19.4, 19.5), (0.0, 25.4, 18.0, 32.8), (2.5, -12.6, 4.4, -10.6), (-7.5, -11.8, -5.5, -8.5)]
ROUND_BLOCK = [(-7.5, 24.0, 3.7), (-17.4, 28.2, 2.6)]
PATHS = [[(7.0, -10.95), (7.0, 24.9)], [(-6.7, -4.0), (-6.7, 9.15)], [(1.7, -10.4), (7.0, -10.4)], [(0.8, -14.0), (0.8, -8.0)],
         [(7.6, -1.0), (9.6, -1.0)], [(-7.5, 13.25), (-7.5, 21.2)], [(7.6, 28.4), (10.0, 28.4)]]


def blocked(x, y, r=0.0):
    if any(a - r < x < c + r and b - r < y < d + r for a, b, c, d in BLOCK):
        return True
    if any(math.hypot(x - cx, y - cy) < cr + r for cx, cy, cr in ROUND_BLOCK):
        return True
    if any(math.hypot(x - tx, y - ty) < cw * 0.28 + r for _s, tx, ty, _h, cw, _sd in BIG):
        return True
    for pts in PATHS:
        for a, b in zip(pts, pts[1:]):
            d = Vector((b[0] - a[0], b[1] - a[1]))
            t = max(0.0, min(1.0, Vector((x - a[0], y - a[1])).dot(d) / d.length_squared))
            if math.hypot(x - a[0] - d.x * t, y - a[1] - d.y * t) < 1.2 + r:
                return True
    return False


def kill(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return
    for c in [c.name for c in o.children_recursive]:
        if bpy.data.objects.get(c):
            bpy.data.objects.remove(bpy.data.objects[c], do_unlink=True)
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and not me.users:
        bpy.data.meshes.remove(me)


def beds():
    n = 0
    for o in [o.name for o in bpy.data.objects if o.name.startswith(("bed-", "flowers-bed-"))]:
        name = o[4:] if o.startswith("bed-") else o[len("flowers-bed-"):].rsplit("-", 1)[0]
        if name in KEEP or any(name.startswith(k) for k in KEEP):
            continue
        kill(o)
        n += 1
    print("bed parts removed:", n)


def planters():
    from cs_environment_elements.core import naming     # noqa: F401
    from cs_environment_elements.props import generated as gen, planter
    g = kit.ctx.scene.cs_planter
    for o in [o for o in bpy.data.objects if o.name.startswith("planter-") and o.get("planter_gen")]:
        gen.load(o, planter.KEY, g, planter.KEYS)
        if g.plant == "FLOWERS":
            g.plant = "BALL"
            planter.build(kit.ctx, g, root=o)
            print("planter", o.name, "-> clipped ball")


def trees():
    from villa_lot_garden import trees as make
    for o in [o.name for o in bpy.data.objects if o.name.startswith("tree-")]:
        kill(o)
    make(BIG, ORCHARD)


def shrubs():
    rng = random.Random(5)
    n = 0
    lines = [[(xL(y) + 2.4, y) for y in range(-9, 24, 2)], [(XR - 2.4, y) for y in range(-8, 24, 2)], [(x, yB(x) - 2.6) for x in range(-17, 19, 2)]]
    for pts in lines:
        for x, y in pts:
            if rng.random() < 0.25 or blocked(x, y, 0.5):
                continue
            n += 1
            w = rng.uniform(.65, 1.2)
            kit.gen("Shrubs", "shrub", x + rng.uniform(-.5, .5), y + rng.uniform(-.5, .5), (n * 53) % 360, kind="ROUND", width=round(w, 2),
                    height=round(w * .85, 2), leaf=6.0, light=rng.random() < .35, seed=n)
    for _s, tx, ty, _h, cw, _sd in BIG:
        for k in range(rng.choice((2, 3))):
            a = rng.uniform(0, math.tau)
            x, y = tx + math.cos(a) * cw * .34, ty + math.sin(a) * cw * .34
            if not blocked(x, y, 0.4) and xL(y) + 1.2 < x < XR - 1.2:
                n += 1
                w = rng.uniform(.6, 1.0)
                kit.gen("Shrubs", "shrub", x, y, (n * 53) % 360, kind="ROUND", width=round(w, 2), height=round(w * .85, 2), leaf=6.0,
                        light=rng.random() < .4, seed=n)
    for k, x in enumerate((-12.0, -7.0, -2.0, 3.0, 8.0, 13.0)):          # a cypress row along the back
        y = yB(x) - 1.9
        if not blocked(x, y, 0.5):
            h = 5.0 + 0.5 * (k % 3)
            kit.gen("Shrubs", "shrub", x, y, k * 61, kind="CYPRESS", width=round(0.55 * h / 4.2, 2), height=h, leaf=6.0, seed=100 + k)
    print("clipped shrubs:", n)


def main():
    kit.pkg.register()
    bpy.context.scene.roomgen_lod.auto = False
    before = {c.name for c in bpy.data.collections}
    beds()
    planters()
    trees()
    shrubs()
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    src = bpy.data.filepath
    bk = os.path.join(os.path.dirname(os.path.dirname(src)), "backups", "villa-modern-2_before_greener_2026-12-02.blend")
    os.makedirs(os.path.dirname(bk), exist_ok=True)
    if not os.path.exists(bk):
        shutil.copy2(src, bk)
    bpy.ops.wm.save_as_mainfile(filepath=src)
    print("GREENER saved")


main()
