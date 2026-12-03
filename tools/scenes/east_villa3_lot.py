"""Furnishes Villa 3's lot (villa-modern-2; user, 2026-12-02: "furnish Villa 3 same as we did in Villa 2"). Same kit and
generators as east_villa2_lot.py, the yard goes into the villa's own file under "villa-modern-2 Yard" (a collection per
zone), the place the valley exporter takes yard props from.

    blender -b --factory-startup "<East Side>/Villas/villa-modern-2.blend" --python east_villa3_lot.py -- [out.blend]

Saves to out.blend, or over the file it opened (a backup made once, in East Side/backups). A rerun replaces the yard
(hand edits in it are lost) and leaves the villa alone.

The lot in the villa's space (m): street fence y -12.85, right fence x 19.45, left fence from (-13.9, -12.9) to
(-21.4, 31.0), back fence from (-21.4, 31.0) to (19.5, 34.6). House x +-5.2, y +-7 (front -Y): front door (0.8, -6.9),
carport / driveway x -5..0 to the street, the house's own: front path x 0.1..1.5, shrub bed x 1.85..4.8 (y -9.3..-7.5),
back patio y 7..10, terrace deck + pergola x +-3.5 (y 7..11), pool x -5.2..4.8, y 13.7..18.7. Sliding doors on the right
side (x 5.1, living room y -3.5..0 and dining y 2.3..5.5), on the left (x -5.1, y 3.6..5.5) and the back (x +-3.1).
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "villa-modern-2"
kit.YARD = kit.VILLA + " Yard"
import villa3_garden as garden     # noqa: E402
from villa2_lot_kit import gen, hedge_line, path, place, plant     # noqa: E402
from villa3_garden import xL, yB, XR, YF     # noqa: E402

SLAB = dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03)
PATIO, STEP_TOP = 0.04, 0.17
DECK = 0.18                      # the house's terrace deck
DECK_POOL = kit.GROUND + 0.05
PERGOLA = (-7.5, 24.0)
PERGOLA_DECK = 0.3
SIDE = 7.0                       # the side path's middle line (x)


def paths():
    z = "Paths"
    walk = dict(width=1.1, slab=0.5, gap=0.06, **SLAB)
    # off the front path, round the right side of the house, and on to the arch at the back
    path(z, [(1.7, -10.4), (6.41, -10.4)], **walk)
    path(z, [(SIDE, -10.95), (SIDE, 24.9)], **walk)
    for y in (-1.6, 4.4):                                         # landings at the living / dining sliding doors
        path(z, [(6.39, y), (5.35, y)], width=1.5, slab=0.45, gap=0.05, **SLAB)
    path(z, [(7.61, -1.0), (9.6, -1.0)], width=0.8, slab=0.5, gap=0.06, **SLAB)            # -> the kids' house
    path(z, [(6.39, 16.2), (5.45, 16.2)], width=1.1, slab=0.4, gap=0.05, **SLAB)           # side path -> pool edge
    path(z, [(7.61, 21.0), (8.65, 21.0)], width=1.1, slab=0.5, gap=0.05, **SLAB)           # -> the fire pit
    # through the rose arch to the kitchen garden
    path(z, [(SIDE, 26.95), (SIDE, 28.4)], width=1.1, slab=0.5, gap=0.06, **SLAB)
    path(z, [(7.61, 28.4), (10.0, 28.4)], width=1.1, slab=0.5, gap=0.06, **SLAB)
    # pool -> pergola
    path(z, [(PERGOLA[0], 19.45), (PERGOLA[0], PERGOLA[1] - 2.83)], width=1.6, slab=0.5, gap=0.06, **SLAB)
    # round the left side of the house to the back
    path(z, [(-6.7, -4.0), (-6.7, 8.6)], width=1.1, slab=0.5, gap=0.06, **SLAB)
    path(z, [(-6.7, 9.15), (-8.1, 9.15)], width=1.1, slab=0.5, gap=0.06, **SLAB)


def entrance():
    z = "Entrance"
    for x in (0.12, 1.48):                                        # flanking the door, on its step
        gen(z, "planter", x, -7.4, h=STEP_TOP, shape="TAPER", size=0.32, height=0.55, material="STEEL",
            plant="STANDARD", top="GRAVEL", plant_size=0.8, seed=2)
    low = dict(width=0.5, height=0.7, cards=0.5, top=2.0)         # low clipped hedges inside the street fence
    hedge_line(z, (7.9, YF + 0.95), (13.0, YF + 0.95), seed=3, **low)
    hedge_line(z, (13.5, YF + 0.95), (18.5, YF + 0.95), seed=4, **low)
    hedge_line(z, (-13.0, YF + 0.95), (-8.0, YF + 0.95), seed=5, **low)
    hedge_line(z, (-8.5, -11.9), (-5.6, -11.9), seed=6, **low)


def bins():
    z = "Carport"
    path(z, [(-6.5, -11.0), (-6.5, -8.9)], width=1.0, slab=1.08, gap=0.02, **SLAB)
    top = kit.GROUND + SLAB["rise"]
    place(z, "BINS", "wheelie_bin_green", -6.5, -10.4, 90, top)
    place(z, "BINS", "wheelie_bin_black", -6.5, -9.5, 90, top)
    hedge_line(z, (-7.6, -11.2), (-7.6, -8.2), width=0.5, height=1.25, cards=0.5, top=2.0, seed=7)
    place(z, "GARDEN", "garden_hose", 5.55, 6.2, 90)             # by the house, beside the side path


def terrace():
    z = "Terrace"
    # on the house's terrace deck under the pergola: a table for eight, benches along it, an armchair at each end
    x, y = 0.0, 9.0
    gen(z, "table", x, y, 0, DECK, kind="DINING", shape="RECT", length=2.2, width=1.0)
    place(z, "YARD", "bench_modern", x, y + 0.67, 0, DECK)
    place(z, "YARD", "bench_modern", x, y - 0.67, 180, DECK)
    place(z, "YARD", "armchair_modern", x - 1.65, y, 90, DECK)
    place(z, "YARD", "armchair_modern", x + 1.65, y, -90, DECK)
    place(z, "YARD", "outdoor_kitchen_modern", 4.3, 8.0, 180, PATIO)
    gen(z, "planter", -4.3, 9.4, 0, PATIO, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS", seed=5)
    gen(z, "planter", 4.5, 9.7, 0, PATIO, shape="TROUGH", length=1.2, width=0.4, height=0.45, material="OAK",
        plant="FLOWERS", top="GRAVEL", seed=4)
    for yy in (-0.2, 2.8):                                       # either side of the right-hand sliding doors
        gen(z, "planter", 5.85, yy + 0.8, 0, shape="TAPER", size=0.34, height=0.6, material="STEEL", plant="CONE",
            top="GRAVEL", seed=7)
    # a lounge on the right-hand lawn by the living room
    place(z, "YARD", "sofa_modern_3", 9.6, 2.4, -90, kit.GROUND)
    gen(z, "table", 8.6, 2.4, 90, kit.GROUND, kind="COFFEE", coffee_length=1.0, coffee_width=0.7)


def pool():
    z = "Pool"
    path(z, [(-7.5, 13.25), (-7.5, 19.15)], width=3.0, slab=1.0, gap=0.02, **dict(SLAB, rise=0.05))
    for pair in (14.8, 17.7):
        for dy in (-0.85, 0.85):
            place(z, "YARD", "chaise_longue_modern", -7.4, pair + dy, 90, DECK_POOL)
        gen(z, "table", -7.6, pair, 0, DECK_POOL, kind="COFFEE", coffee_length=0.7, coffee_width=0.7)
    for yy in (13.9, 16.25, 18.9):
        gen(z, "planter", -8.75, yy, 0, DECK_POOL, shape="CUBE", size=0.5, height=0.5, material="SLATE", plant="FLOWERS",
            top="GRAVEL", seed=int(yy))
    # privacy along the left fence (parallel to it, 1 m in)
    tall = dict(width=0.7, height=1.75, cards=0.45, top=2.0)
    hedge_line(z, (xL(1.0) + 1.0, 1.0), (xL(19.0) + 1.0, 19.0), seed=11, **tall)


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
    gen(z, "firepit", 11.6, 21.0, width=5.4, depth=5.4, paving="STONE", layout="L", side_len=3.8, stone="SLATE",
        chairs=2, seed=2)
    place(z, "YARD", "woodshed_new", 17.7, 17.8, -90)


def kitchen_garden():
    z = "Kitchen Garden"
    gen(z, "greenhouse", 14.2, 29.0, gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", 2.6, 28.6, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=3, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", 10.3, 27.0, 25)
    place(z, "GARDEN", "watering_can", 10.4, 30.0, -40)
    place(z, "GARDEN", "wooden_crate", 10.6, 31.0, 8)
    place(z, "GARDEN", "wooden_crate", 10.65, 31.02, -6, kit.GROUND + 0.302)
    place(z, "GARDEN", "garden_hose", 17.4, 27.0, 90)


def kids():
    z = "Kids"
    place(z, "GARDEN", "kids_house", 12.2, -1.0, -90)
    place(z, "PLAYGROUND", "new_sandbox", 12.0, -6.2, 0)
    place(z, "YARD", "bench_modern", 8.9, -6.2, 90)
    place(z, "GARDEN", "dog_house", 3.4, -11.9, -90)            # by the fence door
    place(z, "PLAYGROUND", "new_spring_rider", 9.8, -3.6, 0)
    tall = dict(width=0.6, height=1.5, cards=0.45, top=2.0)
    hedge_line(z, (XR - 1.0, -9.0), (XR - 1.0, 7.0), seed=17, **tall)


def lights():
    z = "Lights"
    for x, y, r in ((7.85, -9.4, -90), (7.85, -5.2, -90), (7.85, 1.2, -90), (7.85, 6.2, -90), (7.85, 11.5, -90),       # the side path
                    (7.85, 14.5, -90), (7.85, 18.4, -90), (7.85, 24.0, -90),
                    (-6.1, 20.3, 90), (-8.9, 20.3, -90), (-9.9, 13.2, 90), (-9.9, 19.4, 90),                          # pool -> pergola
                    (-7.9, -3.0, 90), (-7.9, 3.0, 90), (-7.9, 8.0, 90),                                                # left side path
                    (-2.8, -9.4, 90), (3.2, -10.9, 0), (0.2, -13.2, 0)):                                               # front
        place(z, "YARD", "garden_light", x, y, r)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open villa-modern-2.blend first")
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
