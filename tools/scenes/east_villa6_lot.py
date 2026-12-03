"""Furnishes Villa 6's lot (villa-gable-2-001; user, 2026-12-02: "let's do the same for villa-modern-1 and villa-gable-2-001,
furnish the lots"). The house is Villa 2's (east_villa2_lot.py), the lot is narrower on the right (fence x 9.3 -> 12.2) and 1.5 m
less wide on the left, so the left side, the back and the front are Villa 2's, the right side is re-planned: the kids' corner
moves to the left lawn beside the pool, the fire pit and the kitchen garden are smaller and further left.

    blender -b --factory-startup "<East Side>/Villas/villa-gable-2-001.blend" --python east_villa6_lot.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the yard.

The lot in the villa's space (m): front fence y = -12.2 + 0.02 x, left fence (-20, -11.7) -> (-25.4, 35.2), right fence
(9.3, -11.8) -> (12.2, 32.6), back fence (-25.4, 35.2) -> (12.2, 32.6). House x +-5, y +-6; carport + driveway x -10.5..-5.1;
pool x -12.6..-6.6, y 2.7..13.7; door (0, -6).
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "villa-gable-2-001"
kit.YARD = kit.VILLA + " Yard"
import villa6_garden as garden     # noqa: E402
from villa2_lot_kit import gen, hedge_line, path, place, plant     # noqa: E402
from villa6_garden import LOT     # noqa: E402

SLAB = dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03)
LOGGIA, PATIO, STEP_TOP = 0.18, 0.04, 0.17
DECK_POOL = kit.GROUND + 0.05
PERGOLA = (-9.6, 20.6)
PERGOLA_DECK = 0.3


def paths():
    z = "Paths"
    walk = dict(width=1.1, slab=0.5, gap=0.06, **SLAB)
    # round the right side of the house: front path -> side door -> back patio
    path(z, [(0.75, -10.0), (5.86, -10.0)], **walk)
    path(z, [(6.45, -10.55), (6.45, 8.1)], **walk)
    path(z, [(5.86, 7.55), (5.01, 7.55)], width=1.1, slab=0.4, gap=0.05, **SLAB)
    path(z, [(5.45, 2.35), (5.45, 4.5)], width=0.8, slab=1.05, gap=0.04, **SLAB)       # a landing at the side door
    path(z, [(-5.02, 7.5), (-6.58, 7.5)], width=2.8, slab=0.75, gap=0.03, **SLAB)      # patio -> pool
    path(z, [(-5.75, 1.14), (-5.75, 6.0)], width=1.0, slab=0.5, gap=0.06, **SLAB)      # carport -> patio
    path(z, [(-9.6, 13.75), (-9.6, 17.75)], width=1.6, slab=0.5, gap=0.06, **SLAB)     # pool -> pergola
    # the back garden: one line up from the patio, a cross path to the pergola, a short one to the fire pit
    path(z, [(2.6, 9.05), (2.6, 25.4)], **walk)
    path(z, [(1.99, 15.5), (-8.74, 15.5)], **walk)
    path(z, [(3.21, 17.6), (4.15, 17.6)], width=1.1, slab=0.5, gap=0.05, **SLAB)
    path(z, [(3.21, 26.9), (6.9, 26.9)], width=1.1, slab=0.5, gap=0.06, **SLAB)        # -> the greenhouse
    # through the rose arch, then winding through the orchard to the arbor (garden.arches)
    path(z, [(1.99, 24.85), (-2.75, 24.85)], **walk)
    path(z, [(-2.2, 25.46), (-2.2, 27.8)], width=1.1, slab=0.5, gap=0.06, **SLAB)
    path(z, [(-2.85, 27.25), (-6.5, 27.2), (-10.0, 26.8), (-13.2, 26.6), (-16.6, 27.2), (-19.7, 27.7)], width=0.9, slab=0.45, gap=0.09, **SLAB)
    path(z, [(-16.55, 8.8), (-17.5, 8.8)], width=0.8, slab=0.5, gap=0.06, **SLAB)         # pool deck -> the kids' house


def entrance():
    z = "Entrance"
    for x in (-0.72, 0.72):
        gen(z, "planter", x, -6.2, h=STEP_TOP, shape="TAPER", size=0.32, height=0.55, material="STEEL",
            plant="STANDARD", top="GRAVEL", plant_size=0.8, seed=2)
    low = dict(width=0.5, height=0.7, cards=0.5, top=2.0)           # low clipped hedges inside the street fence
    hedge_line(z, (1.9, LOT.yF(1.9) + 0.5), (8.6, LOT.yF(8.6) + 0.5), seed=3, **low)
    hedge_line(z, (-4.4, -11.5), (-1.7, -11.6), seed=5, **low)
    hedge_line(z, (-19.2, LOT.yF(-19.2) + 0.6), (-13.2, LOT.yF(-13.2) + 0.6), seed=6, **low)


def bins():
    z = "Carport"
    path(z, [(-11.75, -10.95), (-11.75, -8.75)], width=1.0, slab=1.08, gap=0.02, **SLAB)
    top = kit.GROUND + SLAB["rise"]
    place(z, "BINS", "wheelie_bin_green", -11.75, -10.3, 90, top)
    place(z, "BINS", "wheelie_bin_black", -11.75, -9.45, 90, top)
    hedge_line(z, (-12.7, -11.2), (-12.7, -8.2), width=0.5, height=1.25, cards=0.5, top=2.0, seed=7)
    place(z, "GARDEN", "garden_hose", 5.42, -0.6, 90)             # by the house, beside the side path

def terrace():
    z = "Terrace"
    # under the bedroom: the lounge, its sofa against the living room's wall
    place(z, "YARD", "sofa_modern_3", 0.04, 4.55, -90, LOGGIA)
    gen(z, "table", -1.2, 4.6, 90, LOGGIA, kind="COFFEE", coffee_length=1.0, coffee_width=0.7)
    place(z, "YARD", "armchair_modern", -2.5, 4.2, 78, LOGGIA)
    place(z, "YARD", "armchair_modern", -2.5, 5.15, 98, LOGGIA)
    # on the patio: a table for eight, benches along it, an armchair at each end
    gen(z, "table", -2.2, 7.55, 0, PATIO, kind="DINING", shape="RECT", length=2.2, width=1.0)
    place(z, "YARD", "bench_modern", -2.2, 8.22, 0, PATIO)
    place(z, "YARD", "bench_modern", -2.2, 6.88, 180, PATIO)
    place(z, "YARD", "armchair_modern", -3.85, 7.55, 90, PATIO)
    place(z, "YARD", "armchair_modern", -0.55, 7.55, -90, PATIO)
    place(z, "YARD", "outdoor_kitchen_modern", 2.75, 6.5, 180, PATIO)
    gen(z, "planter", 4.2, 8.65, 0, PATIO, shape="TROUGH", length=1.2, width=0.4, height=0.45, material="OAK",
        plant="FLOWERS", top="GRAVEL", seed=4)
    gen(z, "planter", -4.62, 8.6, 0, PATIO, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS",
        seed=5)
    gen(z, "planter", -4.45, 3.65, 0, LOGGIA, shape="CUBE", size=0.4, height=0.5, material="STEEL", plant="FERN",
        seed=6)
    for y in (2.05, 4.82):                     # either side of the living room's sliding doors
        gen(z, "planter", 5.35, y, 0, shape="TAPER", size=0.34, height=0.6, material="STEEL", plant="CONE",
            top="GRAVEL", seed=7)

def pool():
    z = "Pool"
    path(z, [(-14.3, 2.67), (-14.3, 13.63)], width=3.3, slab=1.075, gap=0.02, **dict(SLAB, rise=0.05))
    for pair in (5.0, 11.2):
        for dy in (-0.85, 0.85):
            place(z, "YARD", "chaise_longue_modern", -14.35, pair + dy, 90, DECK_POOL)
        gen(z, "table", -14.5, pair, 0, DECK_POOL, kind="COFFEE", coffee_length=0.7, coffee_width=0.7)
    for y in (3.1, 8.1, 13.2):
        gen(z, "planter", -15.6, y, 0, DECK_POOL, shape="CUBE", size=0.5, height=0.5, material="SLATE", plant="FLOWERS",
            top="GRAVEL", seed=int(y))
    # privacy along the left fence (parallel to it, 1 m in)
    tall = dict(width=0.7, height=1.75, cards=0.45, top=2.0)
    hedge_line(z, (LOT.xL(-1.0) + 1.0, -1.0), (LOT.xL(15.2) + 1.0, 15.2), seed=11, **tall)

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
    gen(z, "firepit", 6.7, 17.6, width=5.4, depth=5.4, paving="STONE", layout="L", side_len=3.8, stone="SLATE",
        chairs=2, seed=2)
    place(z, "YARD", "woodshed_new", 9.8, 11.0, -90)


def kitchen_garden():
    z = "Kitchen Garden"
    gen(z, "greenhouse", 9.0, 27.0, gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", 3.9, 29.8, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=3, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", 7.9, 30.9, 25)
    place(z, "GARDEN", "watering_can", 7.6, 29.3, -40)
    place(z, "GARDEN", "wooden_crate", 7.5, 31.9, 8)
    place(z, "GARDEN", "wooden_crate", 7.55, 31.92, -6, kit.GROUND + 0.302)
    place(z, "GARDEN", "garden_hose", 10.6, 31.0, 90)


def kids():
    """The kids' corner on the left lawn between the pool deck and the fence."""
    z = "Kids"
    place(z, "GARDEN", "kids_house", -19.6, 8.8, 90)
    place(z, "PLAYGROUND", "new_sandbox", -19.3, 3.4, 0)
    place(z, "YARD", "bench_modern", -16.9, 3.4, -90)
    place(z, "PLAYGROUND", "new_spring_rider", -19.2, 6.3, 0)
    place(z, "GARDEN", "dog_house", -15.8, -6.4, 90)               # under the maple, bottom left


def lights():
    z = "Lights"
    for x, y, r in ((7.25, -9.0, -90), (7.25, -5.2, -90), (7.25, 0.7, -90), (7.25, 6.4, -90),       # the side path
                    (3.45, 11.5, -90), (6.2, 14.65, 180), (3.45, 19.8, -90), (6.2, 24.0, 180),
                    (-8.5, 14.6, -90), (-10.7, 14.6, 90), (-8.5, 17.4, -90), (-10.7, 17.4, 90),     # pool -> pergola
                    (-3.2, 14.65, 180), (-16.2, 5.6, 90), (-16.2, 10.6, 90)):
        place(z, "YARD", "garden_light", x, y, r)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open villa-gable-2-001.blend first")
    bpy.context.scene.roomgen_lod.auto = False
    kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (paths, entrance, bins, terrace, pool, pergola, fire_pit, kitchen_garden, kids, lights, garden.build):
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
