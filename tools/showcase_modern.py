"""Generate every modern outdoor thing the add-on makes, in rows from the 3D cursor (user, 2026-11-29: "generate all
the modern outdoor things we have, ignore the fences, houses and villas"). Run it in an open Blender: Scripting
workspace > Text > Open this file > Run Script (Alt+P). It reloads the installed add-on first, so a Blender that was
open while the add-on was updated uses the new code.

  row 1 (y = 0)    Props > New, every piece in a row (lamps, pergolas, garden & yard, yard furniture, bins, gravel)
  row 2 (y = -12)  the swimming pool, four pergolas (hexagon on a platform, square with slats on a platform,
                   pentagon, a 6 m octagon with a metal roof) and tables (coffee, dining for 8, round for 6)
  row 3 (y = -26)  fire pit lounges: L, U and straight
  row 4 (y = -52)  modern bridges: a two-way S-curve and a one-way straight one (deck 5 m up, piers to the cursor's
                   height)

Everything is relative to the 3D cursor, along +X. LODs are built if "Build LODs on Generate" is on.
Headless test:  blender -b --python tools/showcase_modern.py -- --save <file.blend>
"""
import sys
import time

import addon_utils
import bpy
from mathutils import Vector

MOD = "cs_environment_elements"


def reload_addon():
    """Re-import the installed add-on from disk (a Blender left open keeps the code it started with)."""
    addon_utils.disable(MOD, default_set=False)
    for k in [k for k in sys.modules if k == MOD or k.startswith(MOD + ".")]:
        del sys.modules[k]
    addon_utils.enable(MOD, default_set=True)


def at(origin, x, y, z=0.0):
    bpy.context.scene.cursor.location = origin + Vector((x, y, z))


def run(label, fn):
    t = time.time()
    try:
        fn()
        print(f"  {label}: done in {time.time() - t:.1f}s")
        return True
    except Exception as e:                      # one failure must not stop the rest
        print(f"  {label}: FAILED ({e})")
        return False


def catalog_row(o):
    st = bpy.context.scene.cs_props
    st.style = "NEW"
    st.gap = 0.8
    st.rotation = 0.0
    at(o, 0, 0)
    bpy.ops.cs_env.add_asset(section="PROPS", every=True)


def generators_row(o):
    g = bpy.context.scene.cs_pool
    g.sides, g.diameter, g.wall_height = 8, 4.88, 1.22
    at(o, 3, -12)
    bpy.ops.pool_gen.generate()
    p = bpy.context.scene.cs_pergola
    for x, kw in ((12, dict(sides=6, diameter=4.2, top="ROOF", roof="RED", platform=True, platform_h=0.6, steps=3,
                            stairs="AUTO")),
                  (21, dict(sides=4, diameter=5.091, top="SLATS", platform=True, platform_h=0.6, steps=3,
                            stairs="AUTO")),
                  (29, dict(sides=5, diameter=4.2, top="ROOF", roof="BLACK_SHINGLE", platform=False)),
                  (38, dict(sides=8, diameter=6.0, top="ROOF", roof="METAL", platform=False, pitch=25.0))):
        for k, v in kw.items():
            setattr(p, k, v)
        at(o, x, -12)
        bpy.ops.pergola_gen.generate()
    t = bpy.context.scene.cs_table                     # tables: coffee, dining for 8, round for 6
    for x, kw in ((46, dict(kind="COFFEE", coffee_length=1.1, coffee_width=0.7)),
                  (50, dict(kind="DINING", shape="RECT", length=2.2, width=1.0)),
                  (55, dict(kind="DINING", shape="ROUND", diameter=1.3))):
        for k, v in kw.items():
            setattr(t, k, v)
        at(o, x, -12)
        bpy.ops.table_gen.generate()


def lounge_row(o):
    f = bpy.context.scene.cs_firepit
    for x, layout, chairs in ((4, "L", 2), (12, "U", 3), (20, "STRAIGHT", 4)):
        f.layout, f.chairs, f.patio, f.pit = layout, chairs, True, True
        at(o, x, -26)
        bpy.ops.firepit_gen.generate()


def bridge_row(o):
    sc = bpy.context.scene
    g = sc.house_gen.bridge

    def curve(name, pts):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for b, p in zip(sp.bezier_points, pts):
            b.co = o + Vector(p)
            b.handle_left_type = b.handle_right_type = "AUTO"
        ob = bpy.data.objects.new(name, cu)
        sc.collection.objects.link(ob)
        return ob

    g.ground, g.drop = "DEPTH", 5.0                 # piers down to the cursor's height
    for name, pts, kw in (("Showcase Bridge Two-Way", [(0, -52, 5), (14, -50, 5), (28, -54, 5), (42, -52, 5)],
                           dict(style="MODERN", lanes="TWO_WAY", sidewalks="BOTH", centre_line="DASHED")),
                          ("Showcase Bridge One-Way", [(0, -74, 5), (21, -74, 5), (42, -74, 5)],
                           dict(style="MODERN", lanes="ONE_WAY", sidewalks="RIGHT"))):
        for k, v in kw.items():
            setattr(g, k, v)
        ob = curve(name, pts)
        g.curve = ob
        for s in bpy.context.selected_objects:
            s.select_set(False)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.bridge_gen.generate()
    g.ground = "SCENE"


def main():
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    reload_addon()
    sc = bpy.context.scene
    origin = sc.cursor.location.copy()
    print("Modern outdoor showcase from", tuple(round(v, 2) for v in origin))
    results = [run("Props > New, every piece", lambda: catalog_row(origin)),
               run("Pool + pergolas + tables", lambda: generators_row(origin)),
               run("Fire pit lounges", lambda: lounge_row(origin)),
               run("Modern bridges", lambda: bridge_row(origin))]
    sc.cursor.location = origin
    print(f"Showcase finished: {sum(results)} of {len(results)} rows built")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--save" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index("--save") + 1])


main()
