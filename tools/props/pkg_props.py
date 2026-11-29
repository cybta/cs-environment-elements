"""Shared by the prop scripts that build with the add-on's own geometry and scene materials (street lamps,
pergolas), unlike the older prop scripts (bentwood_lib / playground_lib meshes, their own materials).

  parts(seed)                    an empty fence_geom.Parts (boxes, prisms, tubes) with its smooth-face list
  to_object(P, name, mat_names)  the parts as one mesh object; slots = the scene materials (C_*) by name, built by
                                 core/neighborhood_materials, so a placed prop shares them with the houses / bridge
  save(path)                     save the .blend with relative texture paths
  render(shots, ...)             Cycles previews on a grey ground into render/ beside these scripts

Import it from a script in this folder run by Blender (blender -b --factory-startup --python <script>).
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
PKG = os.path.join(REPO, "cs_environment_elements")
ASSETS = os.path.join(PKG, "props", "assets")
if sys.path[0] != REPO:
    sys.path.insert(0, REPO)            # this repo's package, before any installed copy of the add-on

from cs_environment_elements.buildings import bridge_geom as bg   # noqa: E402
from cs_environment_elements.buildings import fence_geom as fg    # noqa: E402
from cs_environment_elements.core import neighborhood_materials as nm   # noqa: E402


def parts(seed=1):
    P = fg.Parts(random.Random(seed))
    P.smooth = []
    return P


def to_object(P, name, mat_names):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    ob = bg.to_object(P, name, [nm.ensure(n) for n in mat_names], bpy.context.scene.collection, None, P.smooth)
    del ob["roomgen_bridge_part"]
    me = ob.data
    used = sorted({p.material_index for p in me.polygons})
    print(name, "tris", sum(len(p.vertices) - 2 for p in me.polygons), "slots used", used,
          "dims", tuple(round(v, 3) for v in ob.dimensions))
    return ob


def save(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    print("saved", path)


def render(shots, ground=(-12, -10, 12, 10), samples=32, size=(1600, 900)):
    """shots: [(file name, camera location, look-at, lens)]. Leaves no preview objects behind if called after save."""
    sc = bpy.context.scene
    x0, y0, x1, y1 = ground
    g = bpy.data.meshes.new("PreviewGround")
    g.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
    go = bpy.data.objects.new("PreviewGround", g)
    sc.collection.objects.link(go)
    gm = bpy.data.materials.new("PreviewGrey")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.2, 0.2, 1)
    g.materials.append(gm)
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(5)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    cam = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    tgt = bpy.data.objects.new("CamTarget", None)
    sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
    for fname, at, look, lens in shots:
        cam.location, tgt.location, cam.data.lens = at, look, lens
        sc.render.filepath = os.path.join(HERE, "render", fname)
        bpy.ops.render.render(write_still=True)
