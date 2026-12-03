"""Furnishes east-house-8 / east-house-9's lot (user, 2026-12-02: "can you do east-house-8 and east-house-9"), after east-house-7
(east_house7_lot.py): Intex pool, a slatted square pergola and a hexagon gazebo, slab paths, flowers, trees, kitchen garden (greenhouse +
raised beds), fire pit, wood store. The lots are narrow (about 24 m), so the back yard is a row behind a promenade (east_house_cfg.py).

    blender -b --factory-startup "<East Side>/houses/east-house-8.blend" --python east_house_lot.py -- 8 [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the yard.
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
N = int(argv[0])
kit.VILLA = "east-house-%d" % N
kit.YARD = kit.VILLA + " Yard"
import east_house_entrance as ent     # noqa: E402
import east_house_garden as garden     # noqa: E402
from east_house_cfg import HOUSES     # noqa: E402
import east_house_auto     # noqa: E402
from villa2_lot_kit import gen, path, place     # noqa: E402

C = HOUSES[N] if N in HOUSES else east_house_auto.make(N)
SLAB = dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03)
G, DECK = kit.GROUND, 0.18
SEGS = []                          # every straight path (for the lights)


def run(z, a, b, **kw):
    """A straight path a -> b. Pieces inside the entrance's car platform / landing are cut away, so a path stops at the platform's edge and goes
    on at the other side (user: the paths must not collide with the car platform)."""
    hw = kw.get("width", 1.1) / 2
    cuts = [r for r in ent.rects(N, bool(C.get("rot180"))) if r[0] in ("Drive", "Landing")]
    horiz = abs(a[1] - b[1]) < 1e-6
    a, b = (a, b) if (a[0] <= b[0] if horiz else a[1] <= b[1]) else (b, a)      # low end first
    pieces = [(a, b)]
    for _n, x0, y0, x1, y1 in cuts:
        nxt = []
        for p, q in pieces:
            lo, hi = (min(p[0], q[0]), max(p[0], q[0])) if horiz else (min(p[1], q[1]), max(p[1], q[1]))
            axis_c = p[1] if horiz else p[0]
            c0, c1 = (x0, x1) if horiz else (y0, y1)           # the block along the path
            o0, o1 = (y0, y1) if horiz else (x0, x1)           # across it
            if not (o0 - hw + .02 < axis_c < o1 + hw - .02) or hi <= c0 or lo >= c1:
                nxt.append((p, q))
                continue
            pad = .25
            if lo < c0 - pad:
                nxt.append((p, (c0 - pad, p[1])) if horiz else (p, (p[0], c0 - pad)))
            if hi > c1 + pad:
                nxt.append(((c1 + pad, p[1]), q) if horiz else ((p[0], c1 + pad), q))
        pieces = nxt
    for p, q in pieces:
        if abs(p[0] - q[0]) + abs(p[1] - q[1]) < 0.8:
            continue
        SEGS.append((p, q))
        path("Paths", [p, q], **kw)


def paths():
    z = "Paths"
    walk = dict(width=1.1, slab=0.5, gap=0.06, **SLAB)
    sy, xd, xf, SIDE = C["sy"], C["xd"], C["xf"], C["side"]
    s = 1 if SIDE > 0 else -1                                       # the side path's side of the house
    PY = sy + 3.1                                                    # the promenade across the back
    run(z, ((max(xf, xd) + .8) if s > 0 else (min(xf, xd) - .8), -sy - 1.7), (SIDE - s * .6, -sy - 1.7), **walk)   # spur to the side path
    run(z, (SIDE, -sy - 2.25), (SIDE, C["side_end"]), **walk)                                          # down the side of the house
    run(z, (SIDE - s * .6, PY), (C["prom_x1"], PY), **walk)                                            # the promenade across the back
    if C.get("path_to") and C["path_to"][0] * s > SIDE * s + .6:
        run(z, (SIDE + s * .6, PY), (C["path_to"][0], PY), **walk)
    gz = C["gazebo"]
    run(z, (gz[0], PY + .55), (gz[0], gz[1] - 2.9), **walk)                                            # to the gazebo's steps
    fx, fy = C["fire"]
    run(z, (fx, PY + .55), (fx, fy - 2.1), **walk)
    sq = C["square"]
    if C.get("sq_branch", True):
        run(z, (sq[0], PY + .55), (sq[0], sq[1] - 2.5), **walk)
    if C["conn"] is not None:                                                                         # down to the kitchen garden
        run(z, (C["conn"], PY + .55), (C["conn"], C["beds"][1] + .2), **walk)
    for a, b in C.get("extra_paths", ()):
        run(z, a, b, **walk)


def front():
    z = "Entrance"
    xd, sy = C["xd"], C["sy"]
    for x in (xd - .8, xd + .8):                                    # flanking the front door
        gen(z, "planter", x, -sy + .4, h=0.2, shape="TAPER", size=0.32, height=0.55, material="STEEL", plant="STANDARD",
            top="GRAVEL", plant_size=0.8, seed=2)
    bx, by = C.get("bins") or (garden.lot_of(C).xR(-10.0) - 1.4, -9.5)
    place("Carport", "BINS", "wheelie_bin_green", bx, by, 90, G)
    place("Carport", "BINS", "wheelie_bin_black", bx, by + .9, 90, G)
    hx = (C["sx"] + 0.4) * (1 if C["deck"][0] > 0 else -1)
    place("Carport", "GARDEN", "garden_hose", hx, sy - 1.0, 90)
    dx, dy, dr = C.get("dog") or (C["xf"] - 2.6, -C["sy"] - 3.0, 90)
    place("Kids", "GARDEN", "dog_house", dx, dy, dr)                # by the fence door, facing the walk


def terrace():
    z = "Terrace"
    t0, t1 = C["deck"]
    xm = (t0 + t1) / 2
    h = DECK + .04
    gen(z, "table", xm, 0.0, 90, h, kind="DINING", shape="RECT", length=2.0, width=1.0)
    place(z, "YARD", "armchair_modern", xm, -1.3, 0, h)
    place(z, "YARD", "armchair_modern", xm, 1.3, 180, h)
    for y in (-2.4, 2.4):
        gen(z, "planter", (t1 - .4) if t0 > 0 else (t0 + .4), y, 0, h, shape="CUBE", size=0.45, height=0.45, material="SLATE", plant="FLOWERS", seed=5)


def back():
    x, y = C["pool"]
    gen("Pool", "pool", x, y, 0, G, sides=8, diameter=4.88, wall_height=1.22)
    for dx in (-3.2, 3.2):
        gen("Pool", "planter", x + dx, y - 2.6, 0, G, shape="TAPER", size=0.4, height=0.6, material="SLATE", plant="CONE", top="GRAVEL", seed=9)
    sx, sz = C["square"]
    gen("Pool", "pergola", sx, sz, sides=4, diameter=5.09, top="SLATS", clear=2.5)
    for dx in (-.95, .95):
        place("Pool", "YARD", "chaise_longue_modern", sx + dx, sz + .4, 0, G + .03)
    gen("Pool", "table", sx, sz + .4, 0, G + .03, kind="COFFEE", coffee_length=.7, coffee_width=.7)
    gx, gy = C["gazebo"]
    gen("Gazebo", "pergola", gx, gy, sides=6, diameter=4.2, top="ROOF", roof="METAL", pitch=30.0, platform=True, platform_h=0.3, steps=1, stairs="FRONT")
    h = G + 0.3
    place("Gazebo", "YARD", "sofa_modern_3", gx, gy + 1.1, 0, h)
    place("Gazebo", "YARD", "armchair_modern", gx - 1.25, gy - .2, 80, h)
    place("Gazebo", "YARD", "armchair_modern", gx + 1.25, gy - .2, -80, h)
    gen("Gazebo", "table", gx, gy - .1, 0, h, kind="COFFEE", coffee_length=1.1, coffee_width=.7)
    fx, fy = C["fire"]
    gen("Fire Pit", "firepit", fx, fy, width=4.2, depth=4.2, paving="STONE", layout="L", side_len=3.0, stone="SLATE", chairs=2, seed=2)
    place("Fire Pit", "YARD", "woodshed_new", C["shed"][0], C["shed"][1], 180)
    z = "Kitchen Garden"
    ex, ey, er = C["green"]
    bx, by = C["beds"]
    gen(z, "greenhouse", ex, ey, er, gh_width=3.0, gh_length=4.2, gh_solar_side="LEFT", seed=3)
    gen(z, "beds", bx, by, bed_length=2.4, bed_width=1.2, bed_height=0.3, bed_rows=2, bed_cols=2, crop="MIXED", seed=5)
    place(z, "GARDEN", "wheelbarrow", bx + 3.3, by - 1.2, 25)
    place(z, "GARDEN", "watering_can", bx + 3.4, by + 0.2, -40)
    place(z, "GARDEN", "wooden_crate", bx - 3.3, by + 1.2, 8)


def main():
    src = bpy.data.filepath
    out = argv[1] if len(argv) > 1 else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open %s.blend first" % kit.VILLA)
    bpy.context.scene.roomgen_lod.auto = False
    kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (paths, front, terrace, back):
        print(fn.__name__)
        fn()
    print("garden")
    garden.build(C, SEGS)
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    if C.get("rot180"):                                            # built in a frame turned half way round: turn the yard back
        from mathutils import Matrix
        R = Matrix.Rotation(3.141592653589793, 4, "Z")
        for o in bpy.data.collections[kit.YARD].all_objects:
            if o.parent is None:
                o.matrix_world = R @ o.matrix_world
        bpy.context.view_layer.update()
    print("entrance")
    ent.build(N, kit)                                              # in house space, after the turn (house 10)
    print("OVERLAPS", N, ent.check(N, kit) or "none")
    if over:
        folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, kit.VILLA + "_before_yard_2026-12-02.blend")
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
    tris, n = 0, 0
    for o in bpy.data.collections[kit.YARD].all_objects:
        if o.type == "MESH" and not o.hide_viewport and not o.name.startswith("tree-"):
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            n += 1
    print("YARD saved to %s: %d meshes, %s triangles (without trees)" % (out, n, format(tris, ",")))


main()
