"""East house 7's yard, things standing in each other (user, 2026-12-03, from in-game pictures):

    blender -b --factory-startup "<East Side>/houses/east-house-7.blend" --python east_house7_declutter.py

1. The dog house stood through the front fence, in hedge-1, with a cypress (shrub-10) and a garden lamp (lamp-new-garden-4) inside
   it: moved 0.3 m off the fence (DOG), the two cypresses round it (shrub-9, shrub-10) and that lamp removed, hedge-1 rebuilt shorter
   (its own generator, nature/hedge.build) so it ends before the dog house.
2. The kitchen garden's gravel ran into bed-right-back: squeezed to end at GRAVEL_END.
3. Every flower-bed plant (an island of a flowers-bed-*'s mesh, at every LOD) standing under something solid (the dog house, the bins,
   the gazebo's deck, the greenhouse, hedges, shrubs, paths...) removed: a ray down at the plant's centre and round it.
Backup once: East Side/backups/east-house-7_before_declutter_2026-12-03.blend.
"""
import json
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
if not hasattr(bpy.types.Scene, "cs_hedge"):
    pkg.register()

DOG = (-3.17, -9.10)
REMOVE = ["shrub-9", "shrub-10", "lamp-new-garden-4"]
HEDGE, HEDGE_END = "hedge-1", -3.95        # hedge-1's east end (x), 0.2 m short of the dog house
GRAVEL, GRAVEL_X0, GRAVEL_END = "gravel-kitchen-garden", 9.0, 18.3
NOT_SOLID = ("flowers-bed-", "bed-", "tree-", "rock-")    # beds, their plants; trees / rocks are placed in Godot (not shipped)


def remove(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return
    for c in list(o.children_recursive) + [o]:
        bpy.data.objects.remove(c, do_unlink=True)
    print("   removed", name)


def shorten_hedge():
    from cs_environment_elements.nature import hedge
    from cs_environment_elements.props import generated as gen
    root = bpy.data.objects[HEDGE]
    g = bpy.context.scene.cs_hedge
    gen.load(root, hedge.KEY, g, hedge.KEYS)
    ax = root.matrix_world.to_3x3() @ Vector((1, 0, 0))
    if abs(ax.x) < 0.99:
        raise RuntimeError("hedge-1 does not run along X")
    east = root.matrix_world.translation.x + abs(ax.x) * g.length / 2
    cut = east - HEDGE_END
    old = g.length
    g.length = old - cut
    root.location.x -= cut / 2 * (1 if ax.x > 0 else 1)
    hedge.build(bpy.context, g, root=root)
    print("   %s %.2f -> %.2f m (east end %.2f -> %.2f)" % (HEDGE, old, g.length, east, HEDGE_END))


def squeeze_gravel():
    o = bpy.data.objects[GRAVEL]
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    x1 = max((M @ v.co).x for v in o.data.vertices)
    k = (GRAVEL_END - GRAVEL_X0) / (x1 - GRAVEL_X0)
    for v in o.data.vertices:
        w = M @ v.co
        w.x = GRAVEL_X0 + (w.x - GRAVEL_X0) * k
        v.co = Mi @ w
    print("   %s x end %.2f -> %.2f" % (GRAVEL, x1, GRAVEL_END))


def solid(o):
    top = o
    while top.parent:
        top = top.parent
    return (o.type == "MESH" and o.visible_get() and not top.name.startswith(NOT_SOLID)
            and not o.name.endswith(("_LOD1", "_LOD2", "_LOD3")))


def clear_plants():
    scene = bpy.context.scene
    hidden = []
    for o in scene.objects:
        if o.visible_get() and not solid(o):
            o.hide_viewport = True
            hidden.append(o)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def under(p):
        hit, loc, _n, _i, ob, _m = scene.ray_cast(dg, Vector((p.x, p.y, 20.0)), Vector((0, 0, -1)))
        return ob.name if hit and loc.z > 0.03 else None

    total = 0
    beds = [o for o in scene.objects if o.parent is None and o.name.startswith("flowers-bed-")]
    for bed in beds:
        for me_ob in [c for c in bed.children_recursive if c.type == "MESH"]:
            bm = bmesh.new()
            bm.from_mesh(me_ob.data)
            bm.verts.ensure_lookup_table()
            M = me_ob.matrix_world
            seen, dead, why = set(), [], {}
            for v in bm.verts:
                if v.index in seen:
                    continue
                isl, stack = [], [v]
                seen.add(v.index)
                while stack:
                    a = stack.pop()
                    isl.append(a)
                    for e in a.link_edges:
                        b = e.other_vert(a)
                        if b.index not in seen:
                            seen.add(b.index)
                            stack.append(b)
                pts = [M @ a.co for a in isl]
                c = sum(pts, Vector()) / len(pts)
                r = max((Vector((p.x - c.x, p.y - c.y))).length for p in pts)
                for d in [Vector((0, 0))] + [Vector((dx, dy)) * r * 0.6 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]:
                    n = under(Vector((c.x + d.x, c.y + d.y)))
                    if n:
                        dead += isl
                        why[n] = why.get(n, 0) + 1
                        break
            if dead:
                bmesh.ops.delete(bm, geom=list(set(dead)), context="VERTS")
                bm.to_mesh(me_ob.data)
                if me_ob.get("lod", 0) == 0:
                    total += sum(why.values())
                    print("   %s: %d plants removed, under %s" % (me_ob.name, sum(why.values()), json.dumps(why)))
            bm.free()
    for o in hidden:
        o.hide_viewport = False
    print("   plants removed at LOD0: %d" % total)


def main():
    src = bpy.data.filepath
    folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
    backup = os.path.join(folder, "east-house-7_before_declutter_2026-12-03.blend")
    if not os.path.exists(backup):
        shutil.copy2(src, backup)
    for n in REMOVE:
        remove(n)
    dog = bpy.data.objects["dog-house-new-1"]
    print("   dog house (%.2f, %.2f) -> (%.2f, %.2f)" % (dog.location.x, dog.location.y, *DOG))
    dog.location.x, dog.location.y = DOG
    shorten_hedge()
    squeeze_gravel()
    clear_plants()
    bpy.ops.wm.save_mainfile()
    print("SAVED", src)


if __name__ == "__main__":     # east_house17_declutter.py imports clear_plants / remove
    main()
