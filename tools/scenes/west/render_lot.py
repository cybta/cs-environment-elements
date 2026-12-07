"""Renders one furnished West Side lot inside the road scene (the cottage files load fresh, so a saved yard shows):
out/west_lot_<nn>_<view>.png. Views are set in the cottage's space (front, the road, to -Y).

    blender -b "<West Side>/West Side Road and env.blend" --python west/render_lot.py -- <lot number> [name:x,y,z:x,y,z:lens ...]
(the extra views: camera and target in the cottage's space, lens in mm; bare view names: render only those)
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
n = int(sys.argv[sys.argv.index("--") + 1])
lot = json.load(open(os.path.join(OUT, "west_lot_%02d.json" % n)))
M = Matrix(lot["matrix"])
VIEWS = [("aerial", (2, -30, 24), (0, 1, 0), 28), ("road", (-7, -17, 2.6), (-1, -4, 1.2), 28),
         ("back", (-11, 3, 4.5), (2, 10, 0.8), 26), ("side", (12, -9, 3.2), (4, 3, 0.9), 28)]
ARGS = sys.argv[sys.argv.index("--") + 2:]
VIEWS += [(name, tuple(map(float, at.split(","))), tuple(map(float, look.split(","))), float(lens))     # extra close-ups:
          for name, at, look, lens in (v.split(":") for v in ARGS if ":" in v)]          # name:x,y,z:x,y,z:lens
ONLY = [v for v in ARGS if ":" not in v]          # bare names: render only those (Blender can run out of memory after
if ONLY:                                          # two views of a lot with trees: one process per view)
    VIEWS = [v for v in VIEWS if v[0] in ONLY]
sc = bpy.context.scene
cam = bpy.data.objects.new("LotCam", bpy.data.cameras.new("LotCam"))
sc.collection.objects.link(cam)
sc.camera = cam
tgt = bpy.data.objects.new("LotTarget", None)
sc.collection.objects.link(tgt)
c = cam.constraints.new("TRACK_TO")
c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
cam.data.clip_end = 1000
if not any(o.type == "LIGHT" and o.data.type == "SUN" for o in sc.objects):
    sun = bpy.data.objects.new("LotSun", bpy.data.lights.new("LotSun", "SUN"))
    sun.data.energy, sun.data.angle = 4.0, 0.1
    sun.rotation_euler = (math.radians(45), 0, math.radians(-35))
    sc.collection.objects.link(sun)
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.resolution_percentage = 100
for name, at, look, lens in VIEWS:
    cam.location, tgt.location, cam.data.lens = M @ Vector(at), M @ Vector(look), lens
    sc.render.filepath = os.path.join(OUT, "west_lot_%02d_%s.png" % (n, name))
    bpy.ops.render.render(write_still=True)
