"""A guide painted on the ground of a West Side cottage file: where the lot's fence runs (user, 2026-12-06: "paint a path
on the houses .blend files where the fences goes so I can arrange the props based on it"). The fence itself is in the
road file; the cottage file only has the house and its yard, so this shows the lot round them.

  orange   the fence line (out/west_lot_<nn>.json's outline, as the yard planner and the overlap check use it)
  green    the gates and doors in it
  pale     each leaf's swing (they open into the lot): keep it free

Ribbons on the probed ground (+3 cm), drawn in front of everything, not selectable (click the props through them), not
rendered, in the collection "<cottage> Fence Guide": not in "<cottage> Yard", so it isn't in the road file's yard
instance or the game. Hide it with its eye, or delete the collection, when it's done its job. A rerun replaces it.

    blender -b --factory-startup "<West Side>/houses/<cottage>.blend" --python west/fence_guide.py -- <n>
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
from yard_plan import Plan       # noqa: E402

LIFT = 0.03
STEP = 0.25
COLOURS = {"Fence": (1.0, 0.38, 0.03), "Gate": (0.1, 0.85, 0.2), "Swing": (0.65, 1.0, 0.65)}


def _mat(kind):
    name = "Guide_" + kind
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    c = COLOURS[kind]
    m.diffuse_color = c + (1.0,)                        # the solid view's colour
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = c + (1.0,)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def _sample(a, b):
    n = max(1, math.ceil(math.dist(a, b) / STEP))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def _ribbon(runs, width, verts, faces):
    """Flat strips along polylines (each a list of (x, y)), on the ground."""
    for pts in runs:
        k0 = len(verts)
        for i, (x, y) in enumerate(pts):
            (ax, ay), (bx, by) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            L = math.hypot(bx - ax, by - ay) or 1.0
            px, py = -(by - ay) / L * width / 2, (bx - ax) / L * width / 2
            z = ck.ground(x, y) + LIFT
            verts += [(x - px, y - py, z), (x + px, y + py, z)]
        faces += [(k0 + 2 * i, k0 + 2 * i + 2, k0 + 2 * i + 3, k0 + 2 * i + 1) for i in range(len(pts) - 1)]


def _object(name, coll, kind, runs, width):
    verts, faces = [], []
    _ribbon(runs, width, verts, faces)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(_mat(kind))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.hide_render, ob.hide_select, ob.show_in_front = True, True, True
    return ob


def _cut(a, b, gaps):
    """The edge a-b without the stretches the openings take."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ex, ey)
    cuts = []
    for p, q in gaps:
        tp, tq = (((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L, ((q[0] - a[0]) * ex + (q[1] - a[1]) * ey) / L)
        off = max(abs((p[0] - a[0]) * ey - (p[1] - a[1]) * ex) / L, abs((q[0] - a[0]) * ey - (q[1] - a[1]) * ex) / L)
        if off < 0.6 and max(tp, tq) > 0 and min(tp, tq) < L:
            cuts.append((max(0.0, min(tp, tq)), min(L, max(tp, tq))))
    runs, t = [], 0.0
    for lo, hi in sorted(cuts) + [(L, L)]:
        if lo > t + 0.05:
            runs.append(_sample((a[0] + ex * t / L, a[1] + ey * t / L), (a[0] + ex * lo / L, a[1] + ey * lo / L)))
        t = max(t, hi)
    return runs


def main():
    n = int(sys.argv[sys.argv.index("--") + 1])
    ck.setup(n)
    plan = Plan(ck.LOT, ck.kit.VILLA)
    name = ck.kit.VILLA + " Fence Guide"
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me and not me.users:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    poly = plan.poly
    gaps = [(o.a, o.b) for o in plan.openings]
    fence = [r for k in range(len(poly)) for r in _cut(poly[k - 1], poly[k], gaps)]
    _object(ck.kit.VILLA + "_FenceGuide", coll, "Fence", fence, 0.15)
    _object(ck.kit.VILLA + "_GateGuide", coll, "Gate", [_sample(o.a, o.b) for o in plan.openings], 0.3)
    swings = []
    for o in plan.openings:
        for hx, hy, w in o.leaves:                      # a quarter circle from the shut leaf to the inside
            ux, uy = o.mid[0] - hx, o.mid[1] - hy
            L = math.hypot(ux, uy) or 1.0
            a0, a1 = math.atan2(uy / L, ux / L), math.atan2(o.n[1], o.n[0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            arc = [(hx + w * math.cos(a0 + da * i / 16), hy + w * math.sin(a0 + da * i / 16)) for i in range(17)]
            swings += [arc, [(hx, hy), arc[-1]]]
    _object(ck.kit.VILLA + "_SwingGuide", coll, "Swing", swings, 0.06)
    print("GUIDE C%d %s: %d fence runs, %d openings" % (n, ck.kit.VILLA, len(fence), len(plan.openings)))
    bpy.ops.wm.save_mainfile()


main()
