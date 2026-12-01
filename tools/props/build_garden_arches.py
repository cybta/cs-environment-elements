"""Garden arches (user, 2026-12-01: Villa 2's garden after their picture): Props > New > Garden & Yard. Oak of the villas
(C_villa_cladding, one board a member), climbers on cards of the flower shrubs' sheet (Nature_FlowerShrubs).

  RoseArch        empty: RoseArchFrame, RoseArchGate (its origin on the hinge, opens about local Z). Passage along Y
  WisteriaArbor   2.6 x 1.5 m, 2.35 m high, room for a bench, open to -Y
  RoseTrellis     1.5 m wide, 2 m high, a climbing rose; front to -Y

    blender -b --factory-startup --python build_garden_arches.py -> props/assets/garden/garden_arches.blend
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp   # noqa: E402
from cs_environment_elements.nature import flower_plants as fp, flowers, flower_shrubs   # noqa: E402,F401
from cs_environment_elements.props.pergola_build import oak_slat   # noqa: E402

V = lambda *a: Vector(a)
WOOD, LEAF = 0, 1


def bar(P, a, b, w, t, side=None):
    """An oak member from a to b, w wide along `side`, t thick."""
    d = b - a
    s = side or (V(1, 0, 0) if abs(d.normalized().x) < .9 else V(0, 1, 0))
    s = (s - d * (s.dot(d) / d.length_squared)).normalized()
    oak_slat(P, P.rng, (a + b) / 2, d.normalized(), s, d.length, w, t, WOOD)


def card(P, cell, c, x, y):
    """A picture cell on a quad round c, half sizes x and y (y = the picture's up)."""
    pts = [c - x - y, c + x - y, c + x + y, c - x + y]
    b = len(P.verts)
    P.verts += [tuple(p) for p in pts]
    P.faces.append([b, b + 1, b + 2, b + 3])
    P.uvs.append([fp.uv(cell, u, v) for u, v in ((.01, .01), (.99, .01), (.99, .99), (.01, .99))])
    P.mats.append(LEAF)


def save(P, name, parent=None, origin=V(0, 0, 0)):
    P.verts = [tuple(Vector(v) - origin) for v in P.verts]
    me = P.mesh(name)
    me.materials.append(pp.nm.ensure("C_villa_cladding"))
    me.materials.append(flowers.material(shrubs=True))
    used = sorted({p.material_index for p in me.polygons})
    if used == [WOOD]:
        me.materials.pop(index=1)
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.parent = origin, parent
    bpy.context.scene.collection.objects.link(ob)
    print(name, "tris", sum(len(p.vertices) - 2 for p in me.polygons))
    return ob


def rose_arch():
    P, r = pp.parts(3), random.Random(5)
    w, d, zs, R = .75, .30, 1.65, .75
    n = 6
    arc = [V(-w, 0, 0), V(-w, 0, zs)] + [V(-R * math.cos(math.pi * i / n), 0, zs + R * .82 * math.sin(math.pi * i / n)) for i in range(1, n)] + \
          [V(w, 0, zs), V(w, 0, 0)]
    for sy in (-1, 1):
        o = V(0, sy * d, 0)
        for a, b in zip(arc, arc[1:]):
            bar(P, a + o, b + o, .075, .075, V(0, 1, 0))
    for sx in (-1, 1):
        for z in (.35, .8, 1.25):
            bar(P, V(sx * w, -d, z), V(sx * w, d, z), .05, .03)
    for p in arc[2:-2]:
        bar(P, p + V(0, -d - .08, .04), p + V(0, d + .08, .04), .05, .03)
    for sx in (-1, 1):                                             # the climber: up the sides, then over
        for z in (.6, 1.4):
            for sg in (-1, 1):
                card(P, "vine_rose", V(sx * (w + .06), sg * .06, z + r.uniform(-.06, .06)), V(sg * .14, .42, 0), V(sx * .05, 0, .52))
        for sy in (-1, 1):
            card(P, "vine_rose", V(sx * w, sy * (d + .05), 1.15), V(.24, 0, 0), V(0, 0, .75))
    for k in range(1, 2 * n):
        a = math.pi * k / (2 * n)
        c = V(-R * math.cos(a), 0, zs + R * .82 * math.sin(a))
        t, up = V(math.sin(a), 0, .82 * math.cos(a)).normalized(), V(-math.cos(a), 0, math.sin(a))
        card(P, "vine_rose", c + up * .09, V(0, .52, 0), t * .30)
        if k % 2:
            for sy in (-1, 1):
                card(P, "vine_rose", c + V(0, sy * (d + .06), 0), t * .30, up * .36 + V(0, sy * .12, 0))
    root = bpy.data.objects.new("RoseArch", None)
    root.empty_display_size = .3
    bpy.context.scene.collection.objects.link(root)
    save(P, "RoseArchFrame", root)
    G = pp.parts(4)
    x0, x1 = -w + .06, w - .06
    for z in (.22, .82):
        bar(G, V(x0, 0, z), V(x1, 0, z), .03, .07, V(0, 1, 0))
    for k in range(9):
        x = x0 + .04 + (x1 - x0 - .08) * k / 8
        top = .95 + .10 * math.sin(math.pi * k / 8)
        bar(G, V(x, -.025, .1), V(x, -.025, top), .075, .022, V(1, 0, 0))
    save(G, "RoseArchGate", root, V(x0, 0, 0))


def arbor():
    P, r = pp.parts(5), random.Random(8)
    w, d, z = 1.2, .65, 2.1
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar(P, V(sx * w, sy * d, 0), V(sx * w, sy * d, z), .1, .1)
    for sy in (-1, 1):
        bar(P, V(-w - .25, sy * d, z + .07), V(w + .25, sy * d, z + .07), .05, .14, V(0, 1, 0))
    for k in range(9):
        x = -w - .1 + (2 * w + .2) * k / 8
        bar(P, V(x, -d - .28, z + .18), V(x, d + .28, z + .18), .04, .09, V(1, 0, 0))
    for sx in (-1, 1):                                             # a lattice at each end
        for k in range(4):
            bar(P, V(sx * w, -d, .5 + k * .42), V(sx * w, d, .5 + k * .42), .03, .04)
        bar(P, V(sx * w, 0, .3), V(sx * w, 0, z), .04, .03)
        card(P, "vine", V(sx * (w + .04), .25, 1.0), V(0, .45, 0), V(0, 0, .8))
        card(P, "vine", V(sx * (w + .05), -.25, 1.6), V(0, .45, 0), V(0, 0, .6))
    for i in range(4):
        for j in range(3):
            card(P, "vine", V(-1.05 + .7 * i, -.6 + .6 * j, z + .27 + r.uniform(0, .06)), V(.48, 0, r.uniform(-.06, .06)), V(0, .46, r.uniform(-.06, .06)))
    for sy in (-1, 1):
        for k in range(12):
            x = -w - .15 + (2 * w + .3) * k / 11
            L = r.uniform(.22, .34)
            card(P, "wisteria", V(x, sy * (d + .22 + r.uniform(-.06, .05)), z + .24 - L), V(L * .42, r.uniform(-.06, .06), 0), V(0, 0, L))
    for k in range(10):
        L = r.uniform(.16, .26)
        a = r.uniform(0, math.pi)
        card(P, "wisteria", V(r.uniform(-w, w), r.uniform(-d * .7, d * .7), z + .16 - L), V(math.cos(a), math.sin(a), 0) * (L * .42), V(0, 0, L))
    save(P, "WisteriaArbor")


def trellis():
    P = pp.parts(6)
    for x in (-.72, .72):
        bar(P, V(x, 0, 0), V(x, 0, 2.0), .07, .07)
    for k in range(6):
        bar(P, V(-.72, 0, .35 + k * .31), V(.72, 0, .35 + k * .31), .025, .035, V(0, 1, 0))
    for k in range(3):
        bar(P, V(-.36 + .36 * k, -.02, .3), V(-.36 + .36 * k, -.02, 1.95), .03, .02, V(1, 0, 0))
    for x, y, z, sx, sz in ((-.35, -.06, .65, .46, .68), (.32, -.08, .75, .46, .72), (-.28, -.1, 1.45, .5, .6), (.36, -.06, 1.55, .46, .58), (0, .06, 1.1, .6, .9)):
        card(P, "vine_rose", V(x, y, z), V(sx, .06, 0), V(0, -.05, sz))
    for x, z in ((-.5, 1.0), (.5, 1.1), (0, 1.75), (0, .7)):
        card(P, "vine_rose", V(x, -.08, z), V(.12, .24, 0), V(0, 0, .45))
    save(P, "RoseTrellis")


rose_arch()
arbor()
trellis()
pp.save(os.path.join(pp.ASSETS, "garden", "garden_arches.blend"))
print("GARDEN ARCHES DONE")
