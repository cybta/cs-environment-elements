"""Makes the valley's river bridge file (2026-12-03, user: "build a bridge in the game to merge the Eastern to the
Western side of the river banks" with the add-on's modern two-way bridge):

    blender -b --factory-startup --python make_river_bridge.py -- <terrain patch .obj> [--force]

-> ref/3D Models/houses/valey/Bridge/river-bridge.blend:
  Bridges/bridge-modern-1     the add-on's MODERN bridge (Bridges section of the panel), with LOD1-3
  river-bridge-path           the curve it follows (Bezier, world coordinates = the game's, Blender axes)
  Context (game, not for export)/terrain-context   the LIVE Terrain3D ground round the crossing (1 m grid), so
                              the piers stand on the riverbed the user dug (Ground = Scene). Made by the game's
                              tmp_test/probe_bridge_west.gd -- <out.obj> (Godot axes; the OBJ importer turns them).

The path runs from the old neighbourhood's dirt road on the west bank top (Godot (-212, ground, 41.2): the road comes
down east-south-east, 0.39 m of z per m of x) to the east side's main road where it is flat (Godot (-92.0, 42.992,
17.209), on road-curve-main between its points 5 and 6, "East Side Road and env.blend"), leaving each end along its
road. The road's stepped bank ramp west of there (from x -104.8) was cut off by bridge_road_ends.py (user, 2026-12-03:
"remove the broken stairs and let the bridge finish where I am standing"). Vertically it starts on the west ground and
ends level on the flat road (control heights rise monotonically: no dip). 7 m of road (2 x 3.0 m lanes + 0.5 m shoulders) and the kerb at 0.10 m like the east road it joins;
1.8 m sidewalks both sides, dashed centre line, a pier every <= 25 m, lamps every <= 25 m.

After this: python export_valley.py bridge (-> data/models/valley/bridge/), then in the game
tools/terrain/valley_bridge_banks.gd -- apply (the banks lowered under the deck). Once the file exists this script
refuses to overwrite it (the user may have moved the path's points: Rebuild Selected in the panel); --force remakes it.

Note: KERB_H (bridge_modern's constant, 0.18) is set to 0.10 for this build only; the panel's Rebuild Selected would
build 0.18 kerbs (an 8 cm step onto the east road's sidewalks).
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.buildings import bridge, bridge_modern, lod   # noqa: E402

VALLEY = os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey")
OUT = os.path.join(VALLEY, "Bridge", "river-bridge.blend")
CONTEXT = "Context (game, not for export)"

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OBJ = next((a for a in args if a.lower().endswith(".obj")), None)
if os.path.exists(OUT) and "--force" not in args:
    print("REFUSED %s exists (rebuild it in the panel, or pass --force)" % OUT)
    sys.exit(0)
if OBJ is None or not os.path.exists(OBJ):
    print("ERROR give the terrain patch .obj (tmp_test/probe_bridge_west.gd -- <out.obj>)")
    sys.exit(1)

# Godot (x, y, z) -> Blender (x, -z, y)
WEST_XZ = (-212.0, 41.2)                     # Godot x, z on the west road at the bank top
WEST_DIR = Vector((0.932, 0.363, 0.0))       # the west road's heading (Blender axes), level
EAST = Vector((-92.0, -17.209, 42.992))      # on road-curve-main, flat (Blender), where the road raster is cut
EAST_DIR = Vector((2.361, 0.153, 0.0))       # its heading (points 5 -> 6)
EAST_GRADE = 0.0                             # the road is level there
WEST_HANDLE, EAST_HANDLE = 30.0, 25.0        # handle lengths (m, level)

ctx = bpy.context
scene = ctx.scene
for ob in list(bpy.data.objects):                     # the factory cube, camera, light
    bpy.data.objects.remove(ob, do_unlink=True)

# ---------------------------------------------------------------- the ground (context, not exported)
coll = bpy.data.collections.new(CONTEXT)
scene.collection.children.link(coll)
bpy.ops.wm.obj_import(filepath=OBJ, forward_axis="NEGATIVE_Z", up_axis="Y")
terrain = ctx.selected_objects[0]
terrain.name = terrain.data.name = "terrain-context"
for c in list(terrain.users_collection):
    c.objects.unlink(terrain)
coll.objects.link(terrain)
ctx.view_layer.update()


def ground_z(x, y):
    hit, loc, *_ = scene.ray_cast(ctx.evaluated_depsgraph_get(), Vector((x, y, 300.0)), Vector((0, 0, -1)))
    if not hit:
        raise SystemExit("ERROR no terrain under (%.1f, %.1f): the patch does not cover the bridge" % (x, y))
    return loc.z


# ---------------------------------------------------------------- the path
west = Vector((WEST_XZ[0], -WEST_XZ[1], 0.0))
west.z = ground_z(west.x, west.y)
cu = bpy.data.curves.new("river-bridge-path", "CURVE")
cu.dimensions = "3D"
cu.resolution_u = 24
sp = cu.splines.new("BEZIER")
sp.bezier_points.add(1)
a, b = sp.bezier_points
a.co = west
a.handle_right = west + WEST_DIR.normalized() * WEST_HANDLE
a.handle_left = west - WEST_DIR.normalized() * WEST_HANDLE
b.co = EAST
back = EAST_DIR.normalized() * EAST_HANDLE
b.handle_left = EAST - back - Vector((0, 0, EAST_GRADE * EAST_HANDLE))
b.handle_right = EAST + back + Vector((0, 0, EAST_GRADE * EAST_HANDLE))
for p in (a, b):
    p.handle_left_type = p.handle_right_type = "ALIGNED"
path_ob = bpy.data.objects.new("river-bridge-path", cu)
scene.collection.objects.link(path_ob)
path_ob.show_in_front = True

# ---------------------------------------------------------------- the bridge
g = scene.house_gen.bridge
g.style = "MODERN"
g.curve = path_ob
g.ground = "SCENE"
g.drop = 8.0
g.lanes = "TWO_WAY"
g.lane_width = 3.0
g.sidewalks = "BOTH"
g.sidewalk_width = 1.8
g.centre_line = "DASHED"
g.deck_depth = 1.4
g.span = 25.0
g.lamps = True
g.lamp_spacing = 25.0
g.seed = 1
bridge_modern.KERB_H = 0.10
root, info = bridge.build(ctx, g, path_ob, name="bridge-modern-1")
root["lod_preview"] = 0
lod.build(root)
print("BRIDGE %s: %s; west end on the ground at %.2f m" % (root.name, info, west.z))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED %s" % OUT)
