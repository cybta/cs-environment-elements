"""cottage-timber-4: old worn-wood kitchen units (user, 2026-12-08: "add some old wood weared cabinets to the
kitchen").

Kitchen inner walls (ray cast): front wall y -3.035 (units from x 1.58 east, clear of the door casing; window
x 1.84..2.84, casing from z 1.67, so the sink sits under it), east wall x 3.185 (window y -2.48..-1.35, same
height), the nook's north wall y 0.075. The dirty fridge and the gas stove stand on the west side and stay.
  Run A, against the front wall (fronts face +Y): drawers 45 | Belfast sink 60 | drawer + door 55.5 (to the corner).
  Run B, against the east wall (fronts face -X): doors 60 | drawers 60, a wall cupboard over the gap beyond.
  The nook: a tall larder cupboard.
  West wall (x -0.175, fronts face +X): a drawer-over-doors unit in the 70 cm gap between the dirty fridge and the
  gas stove (user: "add a cabinet here too between the fridge and the oven"), 88 cm high, level with the stove top.
The sink unit is a cabinet plus a child "<name>_basin" (the ceramic sink, plug and taps), dirtied alone by
sink_dirt.py through appliance_dirt.make_dirty (user: "the sink should be dirty same for the faucets"); its
pictures are interior/assets/old/textures/kitchen_sink_belfast_dirt_{col,rough,metal}.jpg (the catalog's dirty sink
uses the same ones).
Pieces come from tools/furniture/old/kitchen_pieces.py; everything is tagged RUN and goes into "Furniture"; a rerun
removes them first.

    exec in Blender:  import cottage_timber_4_kitchen as ck; ck.furnish()
"""
import math
import os
import sys

_OLD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "furniture", "old"))
if _OLD not in sys.path:
    sys.path.insert(0, _OLD)

import bpy

import appliance_dirt  # noqa: E402
import kitchen_pieces as kp  # noqa: E402
import room_kit as kit  # noqa: E402
import sink_dirt  # noqa: E402

RUN = "ct4-kitchen-2026-12-08"
GF = 0.75
COLL = "Furniture"
FRONT, EAST = -3.035, 3.185
DEPTH = 0.6
WEST = -0.175
SINK_TEX = "kitchen_sink_belfast"


def _clear():
    meshes = {o.data for o in bpy.data.objects if o.get(kit.TAG) == RUN and o.type == "MESH"}
    for o in [o for o in bpy.data.objects if o.get(kit.TAG) == RUN]:
        bpy.data.objects.remove(o, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)


def _put(me, base, x, y, z, rot_deg):
    from cs_environment_elements.core import naming
    return kit.obj(me, naming.next_name(base), bpy.data.collections[COLL], (x, y, z), math.radians(rot_deg), RUN)


def dirty_sink(ob, width=0.6):
    """Give the sink unit `ob` the split meshes (cabinet + a "<name>_basin" child) and bake the basin's dirt."""
    cab, basin = kp.sink_unit(width, split=True)
    old = ob.data
    ob.data = cab
    if old.users == 0:
        bpy.data.meshes.remove(old)
    for c in [c for c in ob.children if c.name.endswith("_basin")]:
        bpy.data.objects.remove(c, do_unlink=True)
    bo = kit.obj(basin, ob.name + "_basin", bpy.data.collections[COLL], tag=RUN, parent=ob)
    appliance_dirt.make_dirty(bo.name, None, net=sink_dirt.net(kp.sink_dims(width)), tex_name=SINK_TEX)
    return bo


def west_unit():
    """The unit between the fridge (y -1.975..-1.235) and the stove (y -0.532..0.068)."""
    return _put(kp.base_unit(0.66, height=0.88, fronts="drawer_door", seed=27), "kitchen-old-cupboard",
                WEST + DEPTH / 2, -0.8835, GF, 90)


def furnish():
    _clear()
    ya = FRONT + DEPTH / 2                                   # run A: backs on the front wall, fronts to +Y
    _put(kp.base_unit(0.45, fronts="drawers"), "kitchen-old-drawers", 1.805, ya, GF, 180)
    sink = _put(kp.sink_unit(0.6), "kitchen-old-sink", 2.33, ya, GF, 180)
    _put(kp.base_unit(0.555, fronts="drawer_door", seed=24), "kitchen-old-cupboard", 2.9075, ya, GF, 180)
    xb = EAST - DEPTH / 2                                    # run B: backs on the east wall, fronts to -X
    _put(kp.base_unit(0.6, fronts="doors", seed=25), "kitchen-old-cupboard", xb, -2.105, GF, -90)
    _put(kp.base_unit(0.6, fronts="drawers", seed=26), "kitchen-old-drawers", xb, -1.505, GF, -90)
    _put(kp.wall_cupboard(0.5), "kitchen-old-wall-cupboard", EAST, -1.0, 2.2, -90)
    _put(kp.pantry(0.75), "kitchen-old-pantry", EAST - 0.275, -0.32, GF, -90)
    west_unit()
    dirty_sink(sink)
    print("kitchen furnished:", sorted(o.name for o in bpy.data.objects if o.get(kit.TAG) == RUN))
