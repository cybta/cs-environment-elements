"""Furnishes Villa 5's lot (villa-mediterranean-2; user, 2026-12-02: "less exotic, more green trees focused than flowers",
references Desktop/ref/villas yards). Trees, hedges, clipped shrubs and cypresses (villa5_garden.py), limestone slab paths, a gravel
parking pad, the pool's decks, a gazebo, an orchard, a kitchen garden and a kids' corner. Same kit as the other lots.

    blender -b --factory-startup "<East Side>/Villas/villa-mediterranean-2.blend" --python east_villa5_lot.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the yard.

The lot in the villa's space (m): front fence y -22.65 (pedestrian door x -2.9, drive gate x 6.2..8.2), left (-15.2, -22.4) ->
(-20, 26.3), right (14.2, -21) -> (22.8, 25.4), back (-20, 26.3) -> (22.8, 25.4). House x +-11, y +-11 (front door (0, -10.7), its own
front path x +-0.9 to y -16.7), back patio y 10.8..13.8, pool x +-5.5, y 14.3..20.3.
"""
import math
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

kit.VILLA = "villa-mediterranean-2"
kit.YARD = kit.VILLA + " Yard"
import villa5_garden as garden     # noqa: E402
from villa2_lot_kit import gen, hedge_line, path, place, plant     # noqa: E402

SLAB = dict(style="SLABS", irregular=0.0, slab_mat="LIMESTONE", rise=0.03)
DECK_POOL = kit.GROUND + 0.05
PERGOLA = (-12.6, 20.6)
PERGOLA_DECK = 0.3


def paths():
    z = "Paths"
    P = garden.PATHS
    path(z, P["entrance"], width=1.8, slab=0.6, gap=0.06, **SLAB)                    # the door in the fence -> the house's front path
    path(z, P["left"], width=1.1, slab=0.5, gap=0.06, **SLAB)                        # down the left lawn to the pool
    path(z, P["right"], width=1.1, slab=0.5, gap=0.06, **SLAB)                       # up the right side: play, kitchen garden, orchard
    for x in (-7.5, 7.5):                                                            # the pool's decks
        path(z, [(x, 14.5), (x, 20.1)], width=2.4, slab=1.0, gap=0.02, **dict(SLAB, rise=0.05))
    path(z, [(-8.75, 20.6), (-9.75, 20.6)], width=1.4, slab=0.5, gap=0.06, **SLAB)  # deck -> the gazebo steps
    path(z, [(10.9, 12.3), (11.45, 12.3)], width=1.1, slab=0.5, gap=0.06, **SLAB)  # patio -> the right path


def pool():
    z = "Pool"
    for x, rot in ((-7.4, 90), (7.4, -90)):
        for dy in (-0.9, 0.9):
            place(z, "YARD", "chaise_longue_modern", x, 17.3 + dy, rot, DECK_POOL)
        gen(z, "table", x * 1.02, 17.3, 0, DECK_POOL, kind="COFFEE", coffee_length=0.7, coffee_width=0.7)
    for x in (-8.9, 8.9):
        for y in (14.8, 19.8):
            gen(z, "planter", x, y, 0, DECK_POOL, shape="CUBE", size=0.5, height=0.5, material="SLATE", plant="BALL", top="GRAVEL",
                seed=int(abs(x) + y))


def gazebo():
    """The pergola (stairs toward the pool, +X) with a sofa, armchairs and a table; offsets are turned 90 degrees."""
    z = "Pergola"
    x, y = PERGOLA
    h = kit.GROUND + PERGOLA_DECK
    gen(z, "pergola", x, y, 90, sides=4, diameter=5.65, top="ROOF", roof="RED", pitch=26.0, platform=True,
        platform_h=PERGOLA_DECK, steps=1, stairs="FRONT")

    def at(dx, dy):
        return x - dy, y + dx
    sx, sy = at(0, 1.15)
    place(z, "YARD", "sofa_modern_3", sx, sy, 90, h)
    for dx, rot in ((-1.35, 170), (1.35, 10)):
        ax, ay = at(dx, -0.25)
        place(z, "YARD", "armchair_modern", ax, ay, rot, h)
    tx, ty = at(0, -0.15)
    gen(z, "table", tx, ty, 90, h, kind="COFFEE", coffee_length=1.1, coffee_width=0.7)


def entrance():
    z = "Entrance"
    place(z, "GARDEN", "dog_house", 4.0, -20.8, 90)                       # by the drive gate
    place(z, "BINS", "wheelie_bin_green", 11.6, -21.0, 90, kit.GROUND)
    place(z, "BINS", "wheelie_bin_black", 11.6, -20.1, 90, kit.GROUND)


def orchard_and_kitchen():
    z = "Kitchen Garden"
    gen(z, "greenhouse", 16.4, 5.5, gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", 16.0, 11.4, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=3, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", 13.9, 9.4, 25)
    place(z, "GARDEN", "watering_can", 13.8, 13.1, -40)
    place(z, "GARDEN", "wooden_crate", 19.3, 9.2, 8)
    place(z, "GARDEN", "garden_hose", 14.1, 6.0, 90)


def kids():
    z = "Kids"
    place(z, "PLAYGROUND", "new_sandbox", 14.3, -4.0, 0)
    place(z, "GARDEN", "kids_house", 15.7, -0.4, -90)
    place(z, "PLAYGROUND", "new_spring_rider", 14.0, -7.3, 0)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open villa-mediterranean-2.blend first")
    bpy.context.scene.roomgen_lod.auto = False
    kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (paths, entrance, pool, gazebo, orchard_and_kitchen, kids, garden.build):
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
