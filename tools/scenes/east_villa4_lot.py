"""Furnishes Villa 4's lot (villa-modern-1; user, 2026-12-02: "let's do the same for villa-modern-1 and villa-gable-2-001").
The house is Villa 3's mirrored (drive and door on the other side) but its pool stands beside it (right), so the kids' corner,
the fire pit, the gazebo and the kitchen garden are in the back yard. Same kit and generators as east_villa3_lot.py.

    blender -b --factory-startup "<East Side>/Villas/villa-modern-1.blend" --python east_villa4_lot.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the yard.

The lot in the villa's space (m): front fence y -12.58, left (-10.4, -12) -> (-17, 34.9), right (18.6, -12) -> (20.8, 37), back
(-17, 34.9) -> (20.8, 37). House x +-5.1, y +-6.1, front door (-0.9, -6.1); driveway x -0.1..4.9 (gates x 1.1..3.7); the house's
own front path x -1.6..-0.2, shrub bed x -4.7..-2 (y -8.4..-6.6), back patio y 6.1..9.1, terrace deck + pergola x +-3.5 (y 6.1..10.3),
pool x 7.8..13.8, y -5..6. Sliding doors on the left (x -5, y -5.2..4) and the back (x +-3.1).
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "villa-modern-1"
kit.YARD = kit.VILLA + " Yard"
import villa4_garden as garden     # noqa: E402
from villa2_lot_kit import gen, hedge_line, path, place, plant     # noqa: E402
from villa4_garden import LOT, XR, YF     # noqa: E402

SLAB = dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03)
PATIO, STEP_TOP = 0.04, 0.17
DECK = 0.18
DECK_POOL = kit.GROUND + 0.05
PERGOLA = (-7.0, 22.0)
PERGOLA_DECK = 0.3
SIDE = -7.0                      # the left side path's middle line (x)
MID = 0.0                        # the back garden's middle line (x)


def paths():
    z = "Paths"
    walk = dict(width=1.1, slab=0.5, gap=0.06, **SLAB)
    # off the front path, round the left side of the house, straight on to the gazebo
    path(z, [(-1.7, -10.4), (SIDE + 0.59, -10.4)], **walk)
    path(z, [(SIDE, -10.95), (SIDE, 19.0)], **walk)
    path(z, [(SIDE + 0.61, -1.0), (-5.35, -1.0)], width=1.5, slab=0.45, gap=0.05, **SLAB)      # landing at the living room's doors
    path(z, [(SIDE + 0.61, 15.5), (MID - 0.61, 15.5)], **walk)                                  # side path -> the middle line
    # the pool side: patio -> along the pool's back -> the deck on its right
    path(z, [(5.35, 7.5), (15.7, 7.5)], **walk)
    path(z, [(15.7, -5.0), (15.7, 6.85)], width=2.8, slab=1.0, gap=0.02, **dict(SLAB, rise=0.05))
    # the back garden: the middle line up from the terrace, branches to the kids, the fire pit and the kitchen garden
    path(z, [(MID, 11.4), (MID, 24.9)], **walk)
    path(z, [(MID + 0.61, 12.6), (12.9, 12.6)], width=0.8, slab=0.5, gap=0.06, **SLAB)
    path(z, [(MID + 0.61, 21.0), (6.25, 21.0)], width=1.1, slab=0.5, gap=0.05, **SLAB)
    path(z, [(MID, 26.95), (MID, 27.6)], width=1.1, slab=0.5, gap=0.06, **SLAB)
    path(z, [(MID + 0.61, 27.0), (8.6, 27.0)], **walk)                                          # -> the greenhouse
    path(z, [(-0.6, 27.3), (-4.0, 27.0), (-7.5, 27.4), (-10.5, 27.9)], width=0.9, slab=0.45, gap=0.09, **SLAB)    # -> the arbor
    # gazebo: the side path ends at its steps
    path(z, [(-7.0, 19.0), (-7.0, PERGOLA[1] - 2.83)], width=1.6, slab=0.5, gap=0.06, **SLAB)


def entrance():
    z = "Entrance"
    for x in (-1.62, -0.18):                                     # flanking the door, on its step
        gen(z, "planter", x, -6.6, h=STEP_TOP, shape="TAPER", size=0.32, height=0.55, material="STEEL",
            plant="STANDARD", top="GRAVEL", plant_size=0.8, seed=2)
    low = dict(width=0.5, height=0.7, cards=0.5, top=2.0)         # low clipped hedges inside the street fence
    hedge_line(z, (7.9, YF + 0.93), (13.0, YF + 0.93), seed=3, **low)
    hedge_line(z, (13.5, YF + 0.93), (18.0, YF + 0.93), seed=4, **low)
    hedge_line(z, (-9.6, YF + 0.93), (-8.0, YF + 0.93), seed=5, **low)


def bins():
    z = "Carport"
    path(z, [(6.4, -11.0), (6.4, -8.9)], width=1.0, slab=1.08, gap=0.02, **SLAB)
    top = kit.GROUND + SLAB["rise"]
    place(z, "BINS", "wheelie_bin_green", 6.4, -10.4, -90, top)
    place(z, "BINS", "wheelie_bin_black", 6.4, -9.5, -90, top)
    hedge_line(z, (7.6, -11.2), (7.6, -8.2), width=0.5, height=1.25, cards=0.5, top=2.0, seed=7)
    place(z, "GARDEN", "garden_hose", -5.55, 6.2, -90)           # by the house, beside the side path


def terrace():
    z = "Terrace"
    x, y = 0.0, 8.2                                              # the dining set on the deck under the pergola
    gen(z, "table", x, y, 0, DECK, kind="DINING", shape="RECT", length=2.2, width=1.0)
    place(z, "YARD", "bench_modern", x, y + 0.67, 0, DECK)
    place(z, "YARD", "bench_modern", x, y - 0.67, 180, DECK)
    place(z, "YARD", "armchair_modern", x - 1.65, y, 90, DECK)
    place(z, "YARD", "armchair_modern", x + 1.65, y, -90, DECK)
    place(z, "YARD", "outdoor_kitchen_modern", 4.3, 7.1, 180, PATIO)
    gen(z, "planter", -4.3, 8.4, 0, PATIO, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS", seed=5)
    gen(z, "planter", 4.5, 8.7, 0, PATIO, shape="TROUGH", length=1.2, width=0.4, height=0.45, material="OAK",
        plant="FLOWERS", top="GRAVEL", seed=4)
    for yy in (-3.8, 3.0):                                       # by the living room's sliding doors
        gen(z, "planter", -5.85, yy, 0, shape="TAPER", size=0.34, height=0.6, material="STEEL", plant="CONE", top="GRAVEL", seed=7)
    place(z, "YARD", "sofa_modern_3", -10.0, 2.4, 90, kit.GROUND)  # a lounge on the left lawn
    gen(z, "table", -8.9, 2.4, 90, kit.GROUND, kind="COFFEE", coffee_length=1.0, coffee_width=0.7)


def pool():
    z = "Pool"
    for pair in (-2.9, 2.4):                                     # the deck on the pool's right
        for dy in (-0.85, 0.85):
            place(z, "YARD", "chaise_longue_modern", 15.8, pair + dy, -90, DECK_POOL)
        gen(z, "table", 15.9, pair, 0, DECK_POOL, kind="COFFEE", coffee_length=0.7, coffee_width=0.7)
    for yy in (-4.2, 0.0, 5.6):
        gen(z, "planter", 16.95, yy, 0, DECK_POOL, shape="CUBE", size=0.5, height=0.5, material="SLATE", plant="FLOWERS",
            top="GRAVEL", seed=int(yy + 9))
    tall = dict(width=0.7, height=1.75, cards=0.45, top=2.0)     # privacy along the right fence (1 m in), and the left one
    hedge_line(z, (XR(-4.0) - 1.0, -4.0), (XR(7.0) - 1.0, 7.0), seed=11, **tall)
    hedge_line(z, (LOT.xL(1.0) + 1.0, 1.0), (LOT.xL(19.0) + 1.0, 19.0), seed=12, **tall)


def pergola():
    z = "Pergola"
    x, y = PERGOLA
    h = kit.GROUND + PERGOLA_DECK
    gen(z, "pergola", x, y, sides=4, diameter=5.65, top="ROOF", roof="METAL", pitch=26.0, platform=True,
        platform_h=PERGOLA_DECK, steps=1, stairs="FRONT")
    place(z, "YARD", "sofa_modern_3", x, y + 1.15, 0, h)
    place(z, "YARD", "armchair_modern", x - 1.35, y - 0.25, 80, h)
    place(z, "YARD", "armchair_modern", x + 1.35, y - 0.25, -80, h)
    gen(z, "table", x, y - 0.15, 0, h, kind="COFFEE", coffee_length=1.1, coffee_width=0.7)
    for sx in (-1, 1):
        gen(z, "planter", x + sx * 1.6, y + 1.5, 0, h, shape="TAPER", size=0.36, height=0.55, material="SLATE",
            plant="FERN", seed=9 + sx)
        for i in range(4):
            plant(z, "FERN", x + sx * 2.75, y - 1.4 + i * 0.95, 20 + i + 5 * sx, fern_diameter=0.7, fern_height=0.38)


def fire_pit():
    z = "Fire Pit"
    gen(z, "firepit", 9.0, 21.0, width=5.4, depth=5.4, paving="STONE", layout="L", side_len=3.8, stone="SLATE", chairs=2, seed=2)
    place(z, "YARD", "woodshed_new", 16.4, 20.0, -90)


def kitchen_garden():
    z = "Kitchen Garden"
    gen(z, "greenhouse", 12.4, 29.4, gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", 4.6, 30.0, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=3, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", 9.3, 28.6, 25)
    place(z, "GARDEN", "watering_can", 9.4, 31.0, -40)
    place(z, "GARDEN", "wooden_crate", 9.5, 32.0, 8)
    place(z, "GARDEN", "wooden_crate", 9.55, 32.02, -6, kit.GROUND + 0.302)
    place(z, "GARDEN", "garden_hose", 16.6, 28.0, 90)


def kids():
    z = "Kids"
    place(z, "GARDEN", "kids_house", 14.6, 13.6, -90)
    place(z, "PLAYGROUND", "new_sandbox", 11.0, 16.2, 0)
    place(z, "YARD", "bench_modern", 8.2, 16.2, 90)
    place(z, "PLAYGROUND", "new_spring_rider", 9.8, 14.2, 0)
    place(z, "GARDEN", "dog_house", -3.4, -11.55, 90)            # by the fence door
    tall = dict(width=0.6, height=1.5, cards=0.45, top=2.0)
    hedge_line(z, (XR(11.0) - 1.0, 11.0), (XR(21.0) - 1.0, 21.0), seed=17, **tall)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open villa-modern-1.blend first")
    bpy.context.scene.roomgen_lod.auto = False
    kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (paths, entrance, bins, terrace, pool, pergola, fire_pit, kitchen_garden, kids, garden.build):
        print(fn.__name__)
        fn()
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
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
