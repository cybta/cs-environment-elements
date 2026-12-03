"""Furnishes east-house-7's lot (user, 2026-12-02: "furnish the houses' backyards and front yards, pick one house, east-house-7: intex
pool, pergolas, walking path, flowers, trees, plantation section, wood storage, small fire place"). Same kit and generators as the
villa lots (east_villa4_lot.py); the yard goes into houses/east-house-7.blend, collection "east-house-7 Yard".

    blender -b --factory-startup "<East Side>/houses/east-house-7.blend" --python east_house7_lot.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the yard.

The house in its own space (m): 10.4 x 6.6 (x +-5.2, y +-3.3), front -Y, front door x 1.8..2.8, sidewalk ring x +-6.4 / y +-4.5 (top
0.2), terrace deck + pergola x 5.2..8.7 (y +-2.8). The lot is the fence outline (see house7_garden.py); the fence has a driveway gate
x -2.18..1.47 and a door x 1.82..2.84 in the front (y -10.4). Ground 0 (the road file puts the house on it).
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "east-house-7"
kit.YARD = kit.VILLA + " Yard"
import east_house_entrance as ent     # noqa: E402
import house7_garden as garden     # noqa: E402
from villa2_lot_kit import gen, path, place     # noqa: E402

SLAB = dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03)
G = kit.GROUND
DECK = 0.18
POOL = (14.0, 5.0)                 # the Intex pool (4.88 m across the corners)
SQUARE = (14.0, 10.0)              # the slatted pergola over the pool-side loungers
GAZEBO = (-4.4, 12.4)              # the hexagon with a roof, back left
FIRE = (3.2, 11.6)
KITCHEN = (16.0, 14.0)
SIDE = -7.6                        # the left side path (x)


def spur(z, a, b, **kw):
    """A horizontal path from a to b, cut at the entrance's car platform (stops 0.25 m short of its edge and goes on past it)."""
    hw = kw.get("width", 1.1) / 2
    (x0, y0), (x1, y1) = a, b
    lo, hi = min(x0, x1), max(x0, x1)
    pieces = [(lo, hi)]
    for n, r0, s0, r1, s1 in ent.rects(7):
        if n != "Drive" or not (s0 - hw < y0 < s1 + hw):
            continue
        pieces = [q for p in pieces for q in ((p[0], min(p[1], r0 - .25)), (max(p[0], r1 + .25), p[1]))]
    for p0, p1 in pieces:
        if p1 - p0 >= 0.8:
            path(z, [(p0, y0), (p1, y0)], **kw)


def paths():
    z = "Paths"
    walk = dict(width=1.1, slab=0.5, gap=0.06, **SLAB)
    spur(z, (1.4, -7.4), (SIDE + .6, -7.4), **walk)                                             # spur to the left side path, over the car platform
    path(z, [(SIDE, -7.95), (SIDE, 7.6)], **walk)                                               # down the left side of the house
    path(z, [(SIDE + .6, 7.6), (9.55, 7.6)], **walk)                                            # the promenade across the back
    path(z, [(SIDE + .6, 1.0), (-6.5, 1.0)], width=1.0, slab=.45, gap=.05, **SLAB)              # landing by the side windows
    path(z, [(SIDE, 8.15), (SIDE, 12.4)], **walk)                                               # to the gazebo
    path(z, [(SIDE + .6, 12.4), (GAZEBO[0] - 2.2, 12.4)], **walk)
    path(z, [(FIRE[0], 8.15), (FIRE[0], 9.2)], **walk)                                          # promenade -> fire pit
    # the terrace's right edge round to the pool deck and the kitchen garden
    path(z, [(8.9, 0.0), (10.2, 0.0)], **walk)
    path(z, [(10.2, -.55), (10.2, 13.5)], **walk)
    path(z, [(10.8, 9.5), (SQUARE[0] - 2.5, 9.5)], **walk)                                      # -> the pergola's loungers
    path(z, [(10.8, 13.5), (KITCHEN[0] - 3.3, 13.5)], **walk)                                   # -> the greenhouse
    path(z, [(POOL[0] - 3.7, POOL[1]), (POOL[0] - 2.6, POOL[1])], width=1.0, slab=.45, gap=.05, **SLAB)   # to the pool's ladder side


def front():
    z = "Entrance"
    for x in (1.5, 3.1):                                         # flanking the front door
        gen(z, "planter", x, -4.9, h=0.2, shape="TAPER", size=0.32, height=0.55, material="STEEL", plant="STANDARD",
            top="GRAVEL", plant_size=0.8, seed=2)
    place("Carport", "BINS", "wheelie_bin_green", -9.8, -9.5, 90, G)
    place("Carport", "BINS", "wheelie_bin_black", -9.8, -8.6, 90, G)
    place("Carport", "GARDEN", "garden_hose", -5.4, 2.0, -90)    # by the house, beside the landing
    place("Kids", "GARDEN", "dog_house", -3.4, -9.6, 90)         # by the fence gate


def terrace():
    z = "Terrace"
    gen(z, "table", 7.0, 0.0, 90, DECK + .04, kind="DINING", shape="RECT", length=2.0, width=1.0)   # on the house's terrace deck
    place(z, "YARD", "armchair_modern", 7.0, -1.3, 0, DECK + .04)
    place(z, "YARD", "armchair_modern", 7.0, 1.3, 180, DECK + .04)
    gen(z, "planter", 8.3, -2.4, 0, DECK + .04, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS", seed=5)
    gen(z, "planter", 8.3, 2.4, 0, DECK + .04, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS", seed=6)


def pool():
    z = "Pool"
    x, y = POOL
    gen(z, "pool", x, y, 0, G, sides=8, diameter=4.88, wall_height=1.22)
    gen(z, "pergola", SQUARE[0], SQUARE[1], sides=4, diameter=5.09, top="SLATS", clear=2.5)       # slatted square pergola, 3.6 m
    for dx in (-.95, .95):
        place(z, "YARD", "chaise_longue_modern", SQUARE[0] + dx, SQUARE[1] + .4, 0, G + .03)
    gen(z, "table", SQUARE[0], SQUARE[1] + .4, 0, G + .03, kind="COFFEE", coffee_length=.7, coffee_width=.7)
    for dx in (-3.3, 3.3):
        gen(z, "planter", x + dx, y + 3.2, 0, G, shape="TAPER", size=0.4, height=0.6, material="SLATE", plant="CONE", top="GRAVEL", seed=9)


def gazebo():
    z = "Gazebo"
    x, y = GAZEBO
    gen(z, "pergola", x, y, sides=6, diameter=4.2, top="ROOF", roof="METAL", pitch=30.0, platform=True, platform_h=0.3,
        steps=1, stairs="FRONT")
    h = G + 0.3
    place(z, "YARD", "sofa_modern_3", x, y + 1.1, 0, h)
    place(z, "YARD", "armchair_modern", x - 1.25, y - .2, 80, h)
    place(z, "YARD", "armchair_modern", x + 1.25, y - .2, -80, h)
    gen(z, "table", x, y - .1, 0, h, kind="COFFEE", coffee_length=1.1, coffee_width=.7)


def fire_pit():
    z = "Fire Pit"
    gen(z, "firepit", FIRE[0], FIRE[1], width=4.2, depth=4.2, paving="STONE", layout="L", side_len=3.0, stone="SLATE", chairs=2, seed=2)
    place(z, "YARD", "woodshed_new", 7.0, 14.7, 180)             # the wood store, by the back hedge, 4 m from the fire


def kitchen_garden():
    z = "Kitchen Garden"
    gen(z, "greenhouse", KITCHEN[0], KITCHEN[1], gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", 12.2, 14.4, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=2, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", 11.0, 12.6, 25)
    place(z, "GARDEN", "watering_can", 12.1, 12.5, -40)
    place(z, "GARDEN", "wooden_crate", 17.6, 11.0, 8)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open east-house-7.blend first")
    bpy.context.scene.roomgen_lod.auto = False
    kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (paths, front, terrace, pool, gazebo, fire_pit, kitchen_garden, garden.build):
        print(fn.__name__)
        fn()
    print("entrance")
    ent.build(7, kit)
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    print("OVERLAPS 7", ent.check(7, kit) or "none")
    if over:
        folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, kit.VILLA + "_before_yard_2026-12-02.blend")
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
    yard = bpy.data.collections[kit.YARD]
    tris, n = 0, 0
    for o in yard.all_objects:
        if o.type == "MESH" and not o.hide_viewport and not o.name.startswith("tree-"):
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            n += 1
    print("YARD saved to %s: %d meshes, %s triangles (without trees)" % (out, n, format(tris, ",")))


main()
